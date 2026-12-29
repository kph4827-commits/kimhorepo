import unittest
from video_engine.story_scene_contract import plan_scene_audio_cues
class CueSourceSliceTests(unittest.TestCase):
    def test_metadata_and_bounds(self):
        job=dict(start_frame=0,end_frame_exclusive=8,frames=8,fps=24,scene_id="s")
        e=dict(id="a",source_id="s",start_frame=1,end_frame_exclusive=3,source_start_sample=2000,pan_milli=-500)
        cue=plan_scene_audio_cues([job],[e])["cues"][0]
        self.assertEqual((cue["source_start_sample"],cue["pan_milli"],cue["samples"]),(2000,-500,4000))
        for change in (dict(source_start_sample=-1),dict(pan_milli=1001),dict(source_start_sample=1536000)):
            with self.assertRaises(ValueError):plan_scene_audio_cues([job],[dict(e,**change)])
