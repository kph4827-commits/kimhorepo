import unittest
from video_engine.story_scene_contract import recommend_orbit_frames
class OrbitFrameRecommendation(unittest.TestCase):
    def test_conservative_bounds(self):
        self.assertEqual(recommend_orbit_frames(-90,20,easing="smooth"),8)
        self.assertEqual(recommend_orbit_frames(90,20),6)
        for degrees,limit in ((180,20),(45,3),(1,180)):
            n=recommend_orbit_frames(degrees,limit,easing="smooth")
            self.assertLessEqual(1.5*degrees/(n-1),limit)
    def test_invalid(self):
        for deg,step in ((0,20),(90,0),(90,1e-20),(90,float("nan"))):
            with self.assertRaises(ValueError):recommend_orbit_frames(deg,step)
