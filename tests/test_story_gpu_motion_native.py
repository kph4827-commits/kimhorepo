import ctypes
import random
import shutil
import struct
import subprocess
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

import test_story_gpu_motion as fixtures
from video_engine.story_gpu_motion import iter_motion_gpu_buffers, iter_motion_gpu_commands
from video_engine.story_gpu_motion_native import NativeMotionBackend


class NativeMotionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        compiler = shutil.which("cc")
        if compiler is None:
            raise unittest.SkipTest("C compiler not installed")
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        lib = Path(cls.temp.name) / "motion.so"
        source = Path(__file__).resolve().parents[1] / "video_engine/native/story_motion_kernel.c"
        subprocess.run([compiler, "-std=c99", "-O2", "-Wall", "-Wextra", "-Werror",
                        "-shared", "-fPIC", str(source), "-o", str(lib)], check=True, capture_output=True)
        cls.native = NativeMotionBackend(lib)

    def setUp(self):
        self.f = fixtures.StoryGpuMotionTests()
        self.f.setUp()

    def test_end_to_end_all_six_jobs(self):
        f = self.f
        expected = list(iter_motion_gpu_buffers(f.compact,f.f.dispatch,lanes=8))
        actual = list(iter_motion_gpu_buffers(f.compact,f.f.dispatch,lanes=8,submit=self.native))
        self.assertEqual([r["buffer"] for r in expected],[r["buffer"] for r in actual])
        self.assertTrue(all(r["backend"]=="external" for r in actual))

    def test_fixed_seed_workgroups_and_little_endian(self):
        rng = random.Random(146)
        checked = 0
        for lanes in (4,8,16,32,64,128,256):
            for count in (1,3,17,128):
                for frames in (2,7,24):
                    offsets = [rng.randrange(0,100002-frames) for _ in range(count)]
                    active = count*frames
                    cmd = {"schema_version":1,"kernel":"kimho_motion_frame_u32le_v1",
                           "frames":frames,"offsets":offsets,"character_ids":[str(i) for i in range(count)],
                           "workgroup_size":[lanes,1,1],"group_counts":[(active+lanes-1)//lanes,1,1],
                           "active_invocations":active,"output_bytes":active*4}
                    expected = struct.pack("<"+"I"*active,*(o+f for f in range(frames) for o in offsets))
                    self.assertEqual(self.native(cmd),expected)
                    checked += active
        print("Native workgroup grid: 84 cases, %d indices" % checked)

    def test_malformed_wire_commands(self):
        f = self.f
        cmd = next(iter_motion_gpu_commands(f.compact,f.f.dispatch))
        for key,val in [("frames",True),("offsets",[-1]),("offsets",[2**32]),("workgroup_size",[3,1,1]),
                        ("group_counts",[999,1,1]),("active_invocations",0),("output_bytes",999),
                        ("character_ids",["A","B"]),("schema_version",False)]:
            with self.subTest(key=key):
                bad = deepcopy(cmd)
                bad[key] = val
                with self.assertRaises(ValueError):
                    self.native(bad)

    def test_native_abi_rejects_without_writing(self):
        data = (ctypes.c_uint32*2)(0,100000)
        out = (ctypes.c_uint8*24)(*([0xA5]*24))
        self.assertEqual(self.native._kernel(data,2,3,4,2,out,24),2)
        self.assertEqual(bytes(out),bytes([0xA5])*24)
        self.assertEqual(self.native._kernel(data,2,3,4,1,out,24),1)
        self.assertEqual(bytes(out),bytes([0xA5])*24)
