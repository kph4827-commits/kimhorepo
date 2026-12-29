import unittest
from video_engine.arm_ik3d import motion_hand_speed_peaks,pack_motion_contract
class MotionPeaksTests(unittest.TestCase):
    def test_packed_equal_and_plateau(self):
        c=dict(schema_version=1,fps=24,poses=[dict(shoulder=[0,0,0],elbow=[0,0,0],hand=[x,0,0],clamped=False) for x in (0,1,2,2,2,4,4)])
        expected=[dict(frame=1,speed=24.),dict(frame=5,speed=48.)]
        for contract in (c,pack_motion_contract(c)):
            self.assertEqual(motion_hand_speed_peaks(contract)["peaks"],expected)
            self.assertEqual(motion_hand_speed_peaks(contract,max_events=1)["peaks"],expected[:1])
            self.assertEqual(motion_hand_speed_peaks(contract,min_gap_frames=5)["peaks"],expected[:1])
        packed=pack_motion_contract(c);packed["pose_rows"][-1][0]=float("nan")
        with self.assertRaises(ValueError):motion_hand_speed_peaks(packed,max_events=1)
    def test_validation(self):
        c=dict(schema_version=1,fps=24,poses=[dict(shoulder=[0,0,0],elbow=[0,0,0],hand=[0,0,0],clamped=False)]*2)
        self.assertEqual(motion_hand_speed_peaks(c)["peaks"],[])
        for k in (dict(min_speed=0),dict(min_gap_frames=True),dict(max_events=0)):
            with self.assertRaises(ValueError):motion_hand_speed_peaks(c,**k)
