import unittest
from video_engine.arm_ik3d import motion_speed_report,pack_motion_contract
class PeakMotionFrames(unittest.TestCase):
    def test_peak_indices(self):
        c=dict(schema_version=1,fps=24,poses=[dict(shoulder=[x,0,0],elbow=[1,0,0],hand=[y,0,0],clamped=False) for x,y in ((0,0),(0,1),(1,3),(1,3))])
        kw=dict(max_elbow_speed=0,max_shoulder_speed=24,max_acceleration=1200,include_peak_frames=True)
        r=motion_speed_report(c,**kw)
        self.assertEqual(r,motion_speed_report(pack_motion_contract(c),**kw))
        h=r["hands"]["primary"]
        self.assertEqual((h["peak_speed_frame"],h["peak_shoulder_speed_frame"],h["peak_elbow_speed_frame"],h["peak_acceleration_frame"]),(2,2,None,3))
        self.assertNotIn("peak_speed_frame",motion_speed_report(c)["hands"]["primary"])
