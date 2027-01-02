import ctypes
from pathlib import Path
import random
import shutil
import subprocess
import tempfile
import unittest
from video_engine.kimho_gpu_core import OPS,NativeU32Core,execute_u32

class CoreTests(unittest.TestCase):
    def test_wrap_masks_and_shift_count(self):
        M=0xffffffff
        self.assertEqual(execute_u32("add",[M,5,9],[1,7,4],mask=[1,0,1],prior=[42,23,4]),(0,23,13))
        self.assertEqual(execute_u32("sub",[0],[1]),(M,))
        self.assertEqual(execute_u32("mul",[M],[M]),(1,))
        self.assertEqual(execute_u32("shl",[3,1],[32,31]),(3,1<<31))
        self.assertEqual(execute_u32("shr",[M],[63]),(1,))
        self.assertEqual(execute_u32("ult",[0,M],[1,0]),(1,0))

    def test_invalid_fields(self):
        for args in (("bad",[1],[2],{}),("add",[],[],{}),("add",[True],[2],{}),
                     ("mul",[1],[-1],{}),("and",[1],[2],{"mask":[2]}),
                     ("xor",[1],[2],{"prior":[0,1]}),("eq",[0]*257,[0]*257,{})):
            with self.subTest(args=args[0]),self.assertRaises(ValueError):
                execute_u32(*args[:3],**args[3])

    @unittest.skipUnless(shutil.which("cc"),"C compiler required")
    def test_native_parity_and_invalid_mask_no_write(self):
        src=Path(__file__).resolve().parents[1]/"video_engine/native/kimho_u32_core.c"
        with tempfile.TemporaryDirectory() as d:
            lib=Path(d)/"core.so"
            subprocess.run(["cc","-std=c99","-O2","-Wall","-Wextra","-Werror","-shared","-fPIC",str(src),"-o",str(lib)],check=True)
            native=NativeU32Core(lib);rng=random.Random(139);lanes=0;cases=0
            for op in OPS:
                for n in (1,3,8,31,32,63,64,127,128,255,256):
                    a=[rng.getrandbits(32) for _ in range(n)]
                    b=[rng.getrandbits(32) for _ in range(n)]
                    mask=[rng.randrange(2) for _ in range(n)]
                    prior=[rng.getrandbits(32) for _ in range(n)]
                    self.assertEqual(native(op,a,b,mask=mask,prior=prior),execute_u32(op,a,b,mask=mask,prior=prior))
                    lanes+=n;cases+=1
            a=(ctypes.c_uint32*2)(1,2);b=(ctypes.c_uint32*2)(3,4)
            mask=(ctypes.c_uint8*2)(1,2);dst=(ctypes.c_uint32*2)(99,99)
            self.assertEqual(native._fn(0,2,a,b,mask,dst),1)
            self.assertEqual(tuple(dst),(99,99))
            print("Native ALU parity:",cases,"cases;",lanes,"lanes;",len(OPS),"opcodes")
