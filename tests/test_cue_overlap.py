import unittest
from video_engine.story_scene_contract import plan_scene_audio_cues
class CueOverlapTests(unittest.TestCase):
    def test_overlap_and_touching_intervals(self):
        jobs=[dict(start_frame=0,end_frame_exclusive=8,frames=8,fps=24,scene_id="s")]
        events=[dict(id="a",start_frame=0,end_frame_exclusive=4),dict(id="b",start_frame=2,end_frame_exclusive=6),dict(id="c",start_frame=6,end_frame_exclusive=8)]
        r=plan_scene_audio_cues(jobs,events,include_mix_stats=True,max_overlap=2)
        self.assertEqual(r["mix_stats"],dict(max_overlap=2,covered_samples=16000,overlap_samples=4000,input_samples=20000))
        with self.assertRaisesRegex(ValueError,"overlap"):plan_scene_audio_cues(jobs,events,max_overlap=1)
        self.assertNotIn("mix_stats",plan_scene_audio_cues(jobs,events))
