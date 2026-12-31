import struct
import unittest
import numpy as np
from video_engine.kimho_gpu_tensor import matmul_i8,reference_tile,TensorTile

class TensorTests(unittest.TestCase):
    def test_numpy_int32_parity_and_tile_shapes(self):
        rng=np.random.default_rng(144)
        for m,k,n in ((1,1,1),(3,7,5),(9,16,17),(33,31,15),(64,96,64)):
            a=rng.integers(-128,128,(m,k),dtype=np.int8);b=rng.integers(-128,128,(k,n),dtype=np.int8)
            expected=(a.astype(np.int32)@b.astype(np.int32)).astype("<i4").tobytes()
            for tr,tc in ((1,1),(7,8),(16,32)):
                r=matmul_i8(a.tobytes(),b.tobytes(),m=m,k=k,n=n,tile_rows=tr,tile_columns=tc)
                self.assertEqual(r.buffer,expected)
                self.assertEqual(r.max_rhs_tile_bytes,k*min(n,tc))
        print("RHS staging bound: 6144 -> 768 bytes for 96x64 RHS, column tile 8")
    def test_extreme_signed_values_and_no_overflow(self):
        r=matmul_i8(bytes([128])*1024,bytes([128])*1024,m=1,k=1024,n=1)
        self.assertEqual(struct.unpack("<i",r.buffer),(16777216,))
        self.assertEqual(struct.unpack("<i",matmul_i8(bytes([128])*1024,bytes([127])*1024,m=1,k=1024,n=1).buffer),(-16646144,))
    def test_external_tile_atomic_verification(self):
        seen=[]
        def submit(tile):
            seen.append((tile.row,tile.column,tile.rows,tile.columns))
            return reference_tile(tile)
        a=bytes(range(15));b=bytes(range(20))
        r=matmul_i8(a,b,m=3,k=5,n=4,tile_rows=2,tile_columns=3,submit_tile=submit)
        self.assertEqual(seen,[(0,0,2,3),(2,0,1,3),(0,3,2,1),(2,3,1,1)])
        self.assertEqual(r.tile_calls,4)
        with self.assertRaisesRegex(ValueError,"mismatch"):
            matmul_i8(a,b,m=3,k=5,n=4,submit_tile=lambda tile:b"bad")
    def test_preflight_and_tile_validation(self):
        for extra in ({"m":True},{"k":2},{"tile_rows":0},{"max_macs":59}):
            with self.assertRaises(ValueError):matmul_i8(bytes(15),bytes(20),**{**dict(m=3,k=5,n=4),**extra})
        with self.assertRaises(ValueError):reference_tile(TensorTile(0,0,1,1,2,b"x",b"zz"))

    def test_fused_quantization_matches_independent_reference(self):
        from video_engine.kimho_gpu_tensor import matmul_i8_requantized
        rng=np.random.default_rng(155)
        for m,k,n in ((1,1,1),(3,5,7),(33,17,19),(64,96,64)):
            a=rng.integers(-128,128,(m,k),dtype=np.int8);b=rng.integers(-128,128,(k,n),dtype=np.int8)
            bias=rng.integers(-30000,30000,n,dtype=np.int32).tolist()
            acc=a.astype(np.int64)@b.astype(np.int64)+bias
            for shift in (0,1,7,15,31):
                expected=np.clip(np.sign(acc)*((np.abs(acc)+(1<<(shift-1) if shift else 0))>>shift),-128,127).astype(np.int8)
                r=matmul_i8_requantized(a.tobytes(),b.tobytes(),m=m,k=k,n=n,shift=shift,bias=bias,tile_rows=7,tile_columns=8,submit_tile=reference_tile)
                self.assertEqual(r.buffer,expected.tobytes())
                self.assertEqual(len(r.buffer),m*n)
        print('Fused int8 inference: 20 NumPy reference cases; 64x64 output 16384 -> 4096 bytes')

    def test_quantization_rounding_saturation_and_reject_before_submit(self):
        from video_engine.kimho_gpu_tensor import matmul_i8_requantized
        args=dict(m=1,k=1,n=6,shift=1,bias=[1,-1,3,-3,1000,-1000])
        r=matmul_i8_requantized(b'\0',bytes(6),**args)
        self.assertEqual(struct.unpack('6b',r.buffer),(1,-1,2,-2,127,-128))
        calls=[]
        def submit(tile):calls.append(tile);return b'bad'
        for kw in ({'shift':32},{'bias':[True]*6},{'bias':[2**31]*6}):
            with self.assertRaises(ValueError):matmul_i8_requantized(b'\0',bytes(6),**(args|kw),submit_tile=submit)
        self.assertEqual(calls,[])
        with self.assertRaisesRegex(ValueError,'mismatch'):matmul_i8_requantized(b'\0',bytes(6),**args,submit_tile=submit)

    def test_zero_tile_skip_exact_and_requantized_bias(self):
        from video_engine.kimho_gpu_tensor import matmul_i8_requantized
        a=np.zeros((32,16),dtype=np.int8);b=np.zeros((16,32),dtype=np.int8)
        rng=np.random.default_rng(156)
        a[:8]=rng.integers(-128,128,(8,16),dtype=np.int8);b[:,:8]=rng.integers(-128,128,(16,8),dtype=np.int8)
        counts=[]
        def submit(tile):counts.append((tile.row,tile.column));return reference_tile(tile)
        kwargs=dict(m=32,k=16,n=32,tile_rows=8,tile_columns=8)
        dense=matmul_i8(a.tobytes(),b.tobytes(),**kwargs)
        sparse=matmul_i8(a.tobytes(),b.tobytes(),**kwargs,submit_tile=submit,skip_zero_tiles=True)
        self.assertEqual(sparse.buffer,dense.buffer)
        self.assertEqual(sparse.buffer,(a.astype(np.int32)@b.astype(np.int32)).astype("<i4").tobytes())
        self.assertEqual(counts,[(0,0)])
        self.assertEqual((dense.tile_calls,sparse.tile_calls,sparse.skipped_tiles),(16,1,15))
        bias=[-9+i for i in range(32)]
        base=matmul_i8_requantized(a.tobytes(),b.tobytes(),**kwargs,shift=2,bias=bias)
        quant=matmul_i8_requantized(a.tobytes(),b.tobytes(),**kwargs,shift=2,bias=bias,skip_zero_tiles=True)
        self.assertEqual(quant.buffer,base.buffer)
        self.assertEqual(quant.skipped_tiles,15)
        print("Proven-zero tiles: 16 -> 1 executed; 15 skipped, exact INT32 and bias-adjusted INT8")

    def test_zero_skip_keeps_budget_and_backend_validation(self):
        kwargs=dict(m=2,k=2,n=2,tile_rows=1,tile_columns=1)
        def trap(tile):raise AssertionError("zero tile submitted")
        r=matmul_i8(bytes(4),bytes(4),**kwargs,submit_tile=trap,skip_zero_tiles=True)
        self.assertEqual((r.buffer,r.tile_calls,r.skipped_tiles),(bytes(16),0,4))
        with self.assertRaises(ValueError):matmul_i8(bytes(4),bytes(4),**kwargs,skip_zero_tiles=True,max_macs=7)
        with self.assertRaises(ValueError):matmul_i8(bytes(4),bytes(4),**kwargs,skip_zero_tiles=1)
        with self.assertRaisesRegex(ValueError,"mismatch"):
            matmul_i8(b"\x01\x00\x00\x00",b"\x01\x00\x00\x00",**kwargs,submit_tile=lambda t:bytes(4),skip_zero_tiles=True)

    def test_native_int8_tile_exact_signed_values_and_no_write_on_invalid(self):
        from video_engine.kimho_gpu_tensor import NativeI8TileBackend,matmul_i8_requantized
        from pathlib import Path
        import ctypes,subprocess,tempfile,shutil
        if not shutil.which("cc"):self.skipTest("C compiler required")
        src=Path(__file__).resolve().parents[1]/"video_engine/native/kimho_i8_tile.c"
        with tempfile.TemporaryDirectory() as d:
            library=Path(d)/"tile.so"
            subprocess.run(["cc","-std=c99","-O2","-Wall","-Wextra","-Werror","-shared","-fPIC",str(src),"-o",str(library)],check=True)
            native=NativeI8TileBackend(library);rng=np.random.default_rng(157);cases=0
            for rows,cols,k in ((1,1,1),(1,1,1024),(3,7,11),(32,32,64),(16,7,1024)):
                aa=rng.integers(-128,128,(rows,k),dtype=np.int8);bb=rng.integers(-128,128,(cols,k),dtype=np.int8)
                tile=TensorTile(0,0,rows,cols,k,aa.tobytes(),bb.tobytes())
                self.assertEqual(native(tile),reference_tile(tile))
                self.assertEqual(native(tile),(aa.astype(np.int32)@bb.astype(np.int32).T).astype("<i4").tobytes());cases+=1
            extreme=TensorTile(0,0,1,1,1024,bytes([128])*1024,bytes([127])*1024)
            self.assertEqual(struct.unpack("<i",native(extreme)),(-16646144,))
            out=(ctypes.c_uint8*4)(7,7,7,7)
            self.assertEqual(native._fn(1,1,2,b"\x00",1,b"\x01\x02",2,out,4),1)
            self.assertEqual(bytes(out),bytes([7])*4)
            a=bytes(range(15));b=bytes(range(20))
            kw=dict(m=3,k=5,n=4,tile_rows=2,tile_columns=3,shift=4)
            self.assertEqual(matmul_i8_requantized(a,b,**kw,submit_tile=native).buffer,matmul_i8_requantized(a,b,**kw).buffer)
            print("Native signed INT8 C99 tile parity:",cases,"random shapes plus extreme signed and verified pipeline")

    def test_tile_coordinate_bounds_and_zero_scan_parity(self):
        for row,col in ((256,0),(0,256),(255,255),(-1,0),(10**100,0)):
            with self.assertRaises(ValueError):reference_tile(TensorTile(row,col,2,2,1,b"ab",b"cd"))
        self.assertEqual(len(reference_tile(TensorTile(254,254,2,2,1,b"ab",b"cd"))),16)
        a=bytes(128*32);b=bytes(32*32)
        kw=dict(m=128,k=32,n=32,tile_rows=32,tile_columns=8)
        self.assertEqual(matmul_i8(a,b,**kw).buffer,matmul_i8(a,b,**kw,skip_zero_tiles=True).buffer)

class ZeroQuantizedTileTests(unittest.TestCase):
    def test_sparse_bias_rounding_reused_for_every_zero_row(self):
        from video_engine.kimho_gpu_tensor import matmul_i8_requantized
        m,k,n=9,5,7
        bias=(-257,-3,-1,0,1,3,256)
        args=dict(m=m,k=k,n=n,shift=1,bias=bias,tile_rows=4,tile_columns=3)
        dense=matmul_i8_requantized(bytes(m*k),bytes([127])*(k*n),**args)
        sparse=matmul_i8_requantized(bytes(m*k),bytes([127])*(k*n),**args,skip_zero_tiles=True)
        self.assertEqual(sparse.buffer,dense.buffer)
        self.assertEqual(struct.unpack("7b",sparse.buffer[:n]),(-128,-2,-1,0,1,2,127))
        self.assertEqual(sparse.buffer,sparse.buffer[:n]*m)
        self.assertEqual((sparse.tile_calls,sparse.skipped_tiles),(0,9))

