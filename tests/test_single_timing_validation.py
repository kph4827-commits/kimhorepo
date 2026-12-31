import unittest
from unittest.mock import patch
from video_engine import story_continuity as c
from video_engine.story_scene_contract import build_frame_scene_contract
from video_engine.storyboard import Shot
class SingleTimingValidation(unittest.TestCase):
    def test_one_validation_per_scene(self):
        scenes=[c.Scene(Shot(str(i),1),("A",),dialogue=(c.Dialogue("A","hi",.25,.75),)) for i in range(4)]
        with patch.object(c,"dialogue_timing",wraps=c.dialogue_timing) as timing:
            result=build_frame_scene_contract(["A"],scenes)
        self.assertEqual(timing.call_count,4)
        self.assertEqual(result["scenes"][3]["dialogue"][0]["start_frame"],78)
        self.assertEqual(c.compile_story(["A"],scenes).duration,4)
