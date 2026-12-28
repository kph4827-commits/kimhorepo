import unittest
from video_engine.story_continuity import Scene,Dialogue
from video_engine.storyboard import Shot
from video_engine.story_scene_contract import build_frame_scene_contract
class FrameContractTests(unittest.TestCase):
    def test_cumulative_rounding(self):
        scenes=[Scene(Shot(str(i),.1),("A",)) for i in range(10)]
        r=build_frame_scene_contract(["A"],scenes,fps=24)
        self.assertEqual(r["frame_count"],24)
        self.assertEqual(sum(s["end_frame_exclusive"]-s["start_frame"] for s in r["scenes"]),24)
        self.assertTrue(all(a["end_frame_exclusive"]==b["start_frame"] for a,b in zip(r["scenes"],r["scenes"][1:])))
    def test_cues(self):
        s=Scene(Shot("s",2),("A",),dialogue=(Dialogue("A","Hi",.5,1),))
        r=build_frame_scene_contract(["A"],[s],fps=30)
        self.assertEqual(r["scenes"][0]["dialogue"][0]["start_frame"],15)
        self.assertEqual(r["scenes"][0]["dialogue"][0]["end_frame_exclusive"],30)
        with self.assertRaises(ValueError):build_frame_scene_contract(["A"],[s],fps=0)
