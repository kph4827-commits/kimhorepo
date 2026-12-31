import json,unittest
from video_engine.arm_ik3d import timed_arm_motion_contract,combine_bimanual_motion,pack_motion_contract,unpack_motion_contract
class PackedMotionTests(unittest.TestCase):
    def test_lossless_bimanual(self):
        a=timed_arm_motion_contract((0,0,0),[(0,(1,0,0)),(20,(0,1,0))],(0,0,1))
        motion=combine_bimanual_motion(a,a)
        compact=pack_motion_contract(motion)
        encode=lambda x:json.dumps(x,separators=(",",":"))
        self.assertLess(len(encode(compact)),len(encode(motion)))
        self.assertEqual(unpack_motion_contract(json.loads(encode(compact))),motion)
    def test_invalid_row(self):
        with self.assertRaises(ValueError):unpack_motion_contract({"schema_version":1,"format":"packed_pose_v1","pose_rows":[[],[]]})
