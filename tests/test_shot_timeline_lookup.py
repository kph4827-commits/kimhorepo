import unittest
from video_engine.storyboard import Shot,ShotTimeline,shot_at
from video_engine.story_continuity import Scene
from video_engine.story_scene_contract import build_frame_scene_contract
class TimelineLookup(unittest.TestCase):
    def test_binary_lookup_matches_linear_boundaries(self):
        shots=[Shot("a",.5),Shot("b",1.5,camera="duel_tracking"),Shot("c",1)]
        index=ShotTimeline(iter(shots))
        for i in range(97):
            t=i/32
            self.assertEqual(index.at(t),shot_at(shots,t))
        self.assertEqual(index.duration,3)
        with self.assertRaises(ValueError):index.at(float("nan"))
        self.assertEqual(build_frame_scene_contract(["A","B"],[Scene(shots[1],("A","B"))])["scenes"][0]["camera"],"duel_tracking")
