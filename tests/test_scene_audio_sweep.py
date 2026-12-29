import unittest
from video_engine.story_scene_contract import scene_audio_windows
class AudioSweep(unittest.TestCase):
    def test_cross_scene_and_expired_cues(self):
        jobs=[dict(start_frame=i*4,end_frame_exclusive=(i+1)*4,frames=4,fps=24,scene_id=str(i)) for i in range(4)]
        rate=24000;total=16000
        cues=[dict(id=id,start_sample=a,end_sample_exclusive=b,samples=b-a,source_start_sample=10) for id,a,b in [("long",1000,13000),("early",1000,2000),("late",12000,14000),("middle",5000,6000)]]
        r=scene_audio_windows(iter(jobs),dict(fps=24,frames=16,sample_rate=rate,total_samples=total,cues=cues))
        self.assertEqual([[c["id"] for c in s["cues"]] for s in r["scenes"]],[["early","long"],["long","middle"],["long"],["long","late"]])
        self.assertEqual(r["scenes"][3]["cues"][0]["source_start_sample"],11010)
        self.assertEqual(r["scenes"][3]["cues"][0]["end_sample_exclusive"],13000)
