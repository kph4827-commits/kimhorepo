import unittest
from video_engine.blender_smoke import recommend_motion_preview_samples
class MotionSampleTests(unittest.TestCase):
    def test_exact_reuse_and_minimum(self):
        a=dict(shoulder=[0,0,0],elbow=[.5,0,0],hand=[1.,0,0],clamped=False)
        b=dict(shoulder=[0,0,0],elbow=[.5,0,0],hand=[.5,.5,0],clamped=False)
        m=dict(schema_version=1,fps=24,poses=[a,b,a,b])
        opts=dict(frames=4,fps=24,motion=m,resolution=(64,64),target_samples=4,min_samples=2,reuse_static_frames=True,reuse_repeated_frames=True)
        r=recommend_motion_preview_samples(**opts,max_rendered_pixel_samples=16384)
        self.assertEqual((r["samples"],r["planned_rendered_frames"],r["planned_pixel_samples"]),(2,2,16384))
        with self.assertRaisesRegex(ValueError,"Minimum render samples"):recommend_motion_preview_samples(**opts,max_rendered_pixel_samples=16383)
