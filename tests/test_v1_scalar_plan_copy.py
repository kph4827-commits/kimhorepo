import unittest
from video_engine.story_scene_contract import pack_scene_render_plan,unpack_scene_render_plan
class V1ScalarPlan(unittest.TestCase):
    def test_roundtrip_and_mutable_isolation(self):
        jobs=[dict(id="j",scene_id="s",fps=24,camera="wide",character_ids=["a"],dialogue_windows=[{"cue_id":"a"}],frames=4)]
        plan=pack_scene_render_plan(jobs)
        expanded=unpack_scene_render_plan(plan)
        self.assertEqual(expanded,jobs)
        expanded[0]["dialogue_windows"][0]["cue_id"]="modified"
        expanded[0]["character_ids"].append("b")
        self.assertEqual(unpack_scene_render_plan(plan),jobs)
