import math,unittest
from video_engine.arm_ik3d import sample_arm_motion
class ArmMotionTests(unittest.TestCase):
    def test_trajectory(self):
        poses=sample_arm_motion((0,0,0),[(1,0,0),(1,1,0),(0,1,1)],(0,0,1),steps_per_segment=8)
        self.assertEqual(len(poses),17)
        for i,target in [(0,(1,0,0)),(8,(1,1,0)),(16,(0,1,1))]:
            self.assertLess(math.dist(poses[i].hand,target),1e-8)
        for p in poses:
            self.assertAlmostEqual(math.dist(p.shoulder,p.elbow),1)
            self.assertAlmostEqual(math.dist(p.elbow,p.hand),1)
        self.assertLess(math.dist(poses[0].hand,poses[1].hand),math.dist(poses[3].hand,poses[4].hand))
    def test_invalid_and_clamp(self):
        with self.assertRaises(ValueError):sample_arm_motion((0,0,0),[(1,0,0)],(0,0,1))
        p=sample_arm_motion((0,0,0),[(1,0,0),(8,0,0)],(0,0,1),steps_per_segment=2)
        self.assertTrue(p[-1].clamped)
        self.assertAlmostEqual(math.dist(p[-1].hand,p[-1].shoulder),2)
