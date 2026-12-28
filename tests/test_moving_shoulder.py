import math,unittest
from video_engine.arm_ik3d import moving_shoulder_contract
class MovingShoulderTests(unittest.TestCase):
    def test_world_translation(self):
        keys=[(0,(0,0,0),(1,0,0)),(5,(1,0,1),(1,0,0))]
        r=moving_shoulder_contract(keys,(0,0,1))
        self.assertEqual(len(r["poses"]),6)
        self.assertEqual(r["poses"][-1]["shoulder"],[1,0,1])
        self.assertEqual(r["poses"][-1]["hand"],[2,0,1])
        for p in r["poses"]:
            self.assertAlmostEqual(math.dist(p["shoulder"],p["elbow"]),1)
            self.assertAlmostEqual(math.dist(p["hand"],p["elbow"]),1)
    def test_invalid_start(self):
        with self.assertRaises(ValueError):moving_shoulder_contract([(1,(0,0,0),(1,0,0)),(3,(0,0,0),(1,0,0))],(0,0,1))
