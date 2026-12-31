import ctypes
import unittest

import test_story_gpu_motion as fixtures
import test_story_gpu_motion_native as native_fixtures
from video_engine.story_gpu_motion import iter_motion_gpu_buffers,iter_motion_gpu_commands
from video_engine.story_gpu_motion_batch import iter_motion_gpu_batch_buffers


class StoryMotionBatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Reuse the independently compiled, temporary C fixture.
        native_fixtures.NativeMotionTests.setUpClass()
        cls.addClassCleanup(native_fixtures.NativeMotionTests.doClassCleanups)
        cls.native=native_fixtures.NativeMotionTests.native

    def setUp(self):
        self.f=fixtures.StoryGpuMotionTests()
        self.f.setUp()
        f=self.f
        self.compact,self.dispatch=f.compact,f.f.dispatch

    def test_exact_native_batch_splits(self):
        expected=list(iter_motion_gpu_buffers(self.compact,self.dispatch,lanes=8))
        seen=[]
        def submit(rows):
            seen.append(len(rows))
            return self.native.submit_batch(rows)
        result=list(iter_motion_gpu_batch_buffers(self.compact,self.dispatch,lanes=8,
            max_batch_jobs=5,max_batch_bytes=96,submit_batch=submit))
        self.assertEqual(seen,[2,2,2])
        self.assertEqual([r["buffer"] for r in result],[r["buffer"] for r in expected])
        self.assertEqual([r["job_id"] for r in result],[r["job_id"] for r in expected])

    def test_bad_batch_response_has_no_partial_yields(self):
        calls=[]
        def bad(rows):
            calls.append(len(rows))
            buffers=self.native.submit_batch(rows)
            buffers[-1]=b"invalid"
            return buffers
        gen=iter_motion_gpu_batch_buffers(self.compact,self.dispatch,submit_batch=bad,max_batch_jobs=3)
        with self.assertRaisesRegex(ValueError,"Invalid motion batch backend buffer"):
            next(gen)
        self.assertEqual(calls,[3])

    def test_preflight_and_cpu_reference(self):
        def fail(rows):self.fail("backend must not be called")
        with self.assertRaisesRegex(ValueError,"Single motion command"):
            list(iter_motion_gpu_batch_buffers(self.compact,self.dispatch,submit_batch=fail,max_batch_bytes=47))
        self.assertEqual(list(iter_motion_gpu_batch_buffers(self.compact,self.dispatch)),
                         list(iter_motion_gpu_buffers(self.compact,self.dispatch)))

    def test_native_abi_rejects_late_invalid_command_before_any_writes(self):
        offsets=(ctypes.c_uint32*2)(0,100000)
        desc=(ctypes.c_uint32*8)(1,2,4,1,1,2,4,1)
        output=(ctypes.c_uint8*16)(*([0xA5]*16))
        result=self.native._batch_kernel(offsets,2,desc,8,output,16)
        self.assertEqual(result,2)
        self.assertEqual(bytes(output),bytes([0xA5])*16)
        self.assertEqual(self.native._batch_kernel(offsets,1,desc,8,output,16),1)
        self.assertEqual(bytes(output),bytes([0xA5])*16)

    def test_backend_mutating_input_cannot_change_later_commands(self):
        expected=list(iter_motion_gpu_buffers(self.compact,self.dispatch))
        def submit(rows):
            self.compact["scene_motions"].clear()
            self.dispatch["render_plan"]["jobs"].clear()
            return self.native.submit_batch(rows)
        result=list(iter_motion_gpu_batch_buffers(self.compact,self.dispatch,submit_batch=submit,max_batch_jobs=2))
        self.assertEqual([r["buffer"] for r in result],[r["buffer"] for r in expected])

    def test_backend_response_snapshot_between_yields(self):
        results=[]
        def submit(rows):
            out=self.native.submit_batch(rows)
            results.append(out)
            return out
        expected=list(iter_motion_gpu_buffers(self.compact,self.dispatch))
        gen=iter_motion_gpu_batch_buffers(self.compact,self.dispatch,submit_batch=submit,max_batch_jobs=2)
        first=next(gen)
        results[0][1]=b"changed after verification"
        self.assertEqual(first["buffer"],expected[0]["buffer"])
        self.assertEqual(next(gen)["buffer"],expected[1]["buffer"])

    def test_native_wrapper_validation_and_mixed_shapes(self):
        cmd=next(iter_motion_gpu_commands(self.compact,self.dispatch))
        other=dict(cmd,frames=2,active_invocations=2,output_bytes=8)
        other["group_counts"]=[1,1,1]
        self.assertEqual(self.native.submit_batch([cmd,other]),[self.native(cmd),self.native(other)])
        with self.assertRaises(ValueError):
            self.native.submit_batch([cmd,dict(other,output_bytes=9)])
