import unittest
from unittest.mock import patch
from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
from video_engine import story_scene_contract as m
class DirectExpandTests(unittest.TestCase):
    def test_one_call_and_isolation(self):
        c=m.build_frame_scene_contract(["A"],[Scene(Shot("s",1),("A",))])
        jobs=m.scene_render_jobs(c,max_frames_per_job=8)
        packed=m.pack_scene_render_plan(jobs,indexed=True)
        with patch.object(m,"unpack_scene_render_plan",wraps=m.unpack_scene_render_plan) as call:
            out=call(packed);self.assertEqual(call.call_count,1)
        self.assertEqual(out,jobs)
        out[0]["character_ids"].append("x")
        self.assertNotIn("x",out[1]["character_ids"])
