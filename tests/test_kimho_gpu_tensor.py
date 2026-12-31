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
