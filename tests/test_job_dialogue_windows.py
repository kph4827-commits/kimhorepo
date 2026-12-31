import unittest
from video_engine.story_continuity import Scene,Dialogue
from video_engine.storyboard import Shot
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs
class JobDialogueTests(unittest.TestCase):
    def test_cross_job_dialogue(self):
        c=build_frame_scene_contract(["A"],[Scene(Shot("s",1),("A",),dialogue=(Dialogue("A","hello",.25,.75),))])
        jobs=scene_render_jobs(c,max_frames_per_job=12)
        a,b=[j["dialogue_windows"][0] for j in jobs]
        self.assertEqual((a["start_frame"],a["end_frame_exclusive"]),(6,12))
        self.assertEqual((b["start_frame"],b["end_frame_exclusive"]),(0,6))
        self.assertTrue(a["continues_after"]);self.assertTrue(b["continues_before"])
        self.assertEqual(a["cue_id"],b["cue_id"])
    def test_unknown_cue_not_duplicated(self):
        c=build_frame_scene_contract(["A"],[Scene(Shot("s",1),("A",),dialogue=(Dialogue("A","hello"),))])
        a,b=scene_render_jobs(c,max_frames_per_job=12)
        self.assertEqual(len(a["pending_dialogue_ids"]),1);self.assertEqual(b["pending_dialogue_ids"],[])
