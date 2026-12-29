import unittest
from video_engine.story_scene_contract import plan_scene_audio_cues
class SceneGainTests(unittest.TestCase):
    def test_scene_gain_and_crossing(self):
        jobs=[dict(start_frame=i*4,end_frame_exclusive=(i+1)*4,frames=4,fps=24,scene_id="a" if i<2 else "b") for i in range(3)]
        events=[dict(id="x",start_frame=1,end_frame_exclusive=5,gain_milli=800),dict(id="y",start_frame=8,end_frame_exclusive=10,gain_milli=1600)]
        cues=plan_scene_audio_cues(iter(jobs),events,scene_gain_milli={"a":500,"b":2000},reject_cross_scene_cues=True)["cues"]
        self.assertEqual([c["gain_milli"] for c in cues],[400,2000])
        with self.assertRaisesRegex(ValueError,"crosses"):plan_scene_audio_cues(jobs,[dict(id="z",start_frame=7,end_frame_exclusive=9)],reject_cross_scene_cues=True)
        with self.assertRaises(ValueError):plan_scene_audio_cues(jobs,events,scene_gain_milli={"unknown":1000})
