import unittest
from video_engine.storyboard import Shot,ShotTimeline
from video_engine.story_continuity import Scene
from video_engine.story_scene_contract import build_frame_scene_contract
class TimelineFrameIteration(unittest.TestCase):
    def test_matches_scene_contract_rounding(self):
        shots=[Shot("a",.07),Shot("b",.09),Shot("c",.08)]
        timeline=ShotTimeline(shots)
        contract=build_frame_scene_contract(["A"],[Scene(s,("A",)) for s in shots])
        self.assertEqual([(a,b) for _,a,b in timeline.frame_ranges()],[(s["start_frame"],s["end_frame_exclusive"]) for s in contract["scenes"]])
        frames=list(timeline.iter_frames(max_frames=contract["frame_count"]))
        self.assertEqual([i for _,i,_ in frames],list(range(contract["frame_count"])))
        self.assertEqual(frames[-1][2],1)
        with self.assertRaises(ValueError):next(timeline.iter_frames(max_frames=1))
