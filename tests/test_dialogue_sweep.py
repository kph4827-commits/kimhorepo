import unittest
from video_engine.story_continuity import Scene,Dialogue
from video_engine.storyboard import Shot
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs
class SweepTests(unittest.TestCase):
    def test_many_chunks_and_exact_coverage(self):
        lines=tuple(Dialogue("A",str(i),i+.25,i+.75) for i in range(10))
        c=build_frame_scene_contract(["A"],[Scene(Shot("s",10),("A",),dialogue=lines)])
        jobs=scene_render_jobs(c,max_frames_per_job=8)
        windows=[w for j in jobs for w in j["dialogue_windows"]]
        self.assertEqual(sum(w["end_frame_exclusive"]-w["start_frame"] for w in windows),120)
        self.assertEqual(len({w["cue_id"] for w in windows}),10)
