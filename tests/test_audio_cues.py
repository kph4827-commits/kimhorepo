import unittest
from video_engine.story_scene_contract import plan_scene_audio_cues
class AudioCueTests(unittest.TestCase):
    def setUp(self):
        self.jobs=[dict(start_frame=i*4,end_frame_exclusive=(i+1)*4,frames=4,fps=29,scene_id="a") for i in range(2)]
        self.events=[dict(id="b",start_frame=4,end_frame_exclusive=8),dict(id="a",start_frame=0,end_frame_exclusive=4)]
    def test_exact_boundary_samples(self):
        r=plan_scene_audio_cues(self.jobs,self.events,sample_rate=44100)
        a,b=r["cues"]
        self.assertEqual(a["end_sample_exclusive"],b["start_sample"])
        self.assertEqual(a["samples"]+b["samples"],r["total_samples"])
        self.assertEqual(r["total_samples"],(8*44100+14)//29)
        self.assertEqual([c["id"] for c in r["cues"]],["a","b"])
    def test_fail_closed(self):
        for events in ([self.events[0]]*2,[dict(id="a",start_frame=0,end_frame_exclusive=9)]):
            with self.assertRaises(ValueError):plan_scene_audio_cues(self.jobs,events)
        with self.assertRaises(ValueError):plan_scene_audio_cues(self.jobs,self.events,max_events=1)
