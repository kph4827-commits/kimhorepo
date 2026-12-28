import unittest
from video_engine.arm_ik3d import motion_speed_report,pack_motion_contract
class BoneVariation(unittest.TestCase):
    def test_rig_variation(self):
        c=dict(schema_version=1,fps=24,poses=[dict(shoulder=[0,0,0],elbow=[x,0,0],hand=[x+1,0,0],clamped=False) for x in (1,1,1.5)])
        r=motion_speed_report(c,max_bone_variation=.49)
        self.assertEqual(r,motion_speed_report(pack_motion_contract(c),max_bone_variation=.49))
        self.assertEqual(r["hands"]["primary"]["max_bone_variation"],.5)
        self.assertFalse(r["passed"]);self.assertTrue(motion_speed_report(c,max_bone_variation=.5)["passed"])
        with self.assertRaises(ValueError):motion_speed_report(c,max_bone_variation=True)
