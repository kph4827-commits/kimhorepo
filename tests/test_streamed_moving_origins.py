import unittest
from video_engine.arm_ik3d import moving_shoulder_contract
class StreamOriginTests(unittest.TestCase):
    def test_endpoints_and_length(self):
        c=moving_shoulder_contract([(0,(0,0,0),(1,0,0)),(8,(1,0,0),(1,0,0)),(15,(1,1,0),(1,0,0))],(0,0,1))
        self.assertEqual(len(c["poses"]),16)
        for i,origin in [(0,[0,0,0]),(8,[1,0,0]),(15,[1,1,0])]:self.assertEqual(c["poses"][i]["shoulder"],origin)
