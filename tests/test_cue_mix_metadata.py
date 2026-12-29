import unittest
from video_engine.story_scene_contract import plan_scene_audio_cues
class CueMixMetadataTests(unittest.TestCase):
    def test_fade_boundaries_nondivisible_rate(self):
        job=dict(start_frame=0,end_frame_exclusive=8,frames=8,fps=29,scene_id="s")
        e=dict(id="a",source_id="s",start_frame=1,end_frame_exclusive=5,gain_milli=500,fade_in_frames=1,fade_out_frames=2)
        r=plan_scene_audio_cues([job],[e],sample_rate=44100)["cues"][0]
        self.assertEqual((r["source_id"],r["gain_milli"]),("s",500))
        sample=lambda f:(f*44100+14)//29
        self.assertEqual(r["fade_in_samples"],sample(2)-sample(1))
        self.assertEqual(r["fade_out_samples"],sample(5)-sample(3))
        for change in (dict(gain_milli=True),dict(fade_out_frames=4),dict(source_id="")):
            with self.assertRaises(ValueError):plan_scene_audio_cues([job],[dict(e,**change)])
