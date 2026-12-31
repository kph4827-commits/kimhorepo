import unittest
from video_engine.story_scene_contract import plan_scene_audio_cues,scene_audio_windows
class SceneAudioWindowTests(unittest.TestCase):
    def test_cross_scene_cue_offset(self):
        jobs=[dict(start_frame=i*4,end_frame_exclusive=(i+1)*4,frames=4,fps=24,scene_id="a" if i<2 else "b") for i in range(3)]
        plan=plan_scene_audio_cues(jobs,[dict(id="x",start_frame=7,end_frame_exclusive=10,source_start_sample=50)])
        r=scene_audio_windows(iter(jobs),plan)
        a,b=r["scenes"]
        self.assertEqual((a["start_frame"],a["end_frame_exclusive"],b["start_frame"]),(0,8,8))
        self.assertEqual(a["cues"][0]["source_start_sample"],50)
        self.assertEqual(b["cues"][0]["source_start_sample"],2050)
        self.assertEqual(b["cues"][0]["cue_offset_samples"],2000)
        with self.assertRaises(ValueError):scene_audio_windows(jobs,dict(plan,total_samples=1))
