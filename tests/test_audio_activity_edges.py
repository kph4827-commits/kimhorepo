import tempfile,unittest,wave,struct,shutil
from pathlib import Path
from video_engine.decoded_quality import inspect_audio_cue_energy
@unittest.skipUnless(shutil.which("ffmpeg"),"FFmpeg required")
class AudioActivityTests(unittest.TestCase):
    def test_union_and_edge_error(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"x.wav";pcm=[0]*100+[1000]*100+[0]*100
            with wave.open(str(p),"wb") as w:
                w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000);w.writeframes(struct.pack("<300h",*pcm))
            args=dict(sample_rate=8000,total_samples=300,activity_threshold=500,edge_search_samples=20)
            r=inspect_audio_cue_energy(p,[(95,160),(150,205)],edge_tolerance_samples=5,**args)
            self.assertTrue(r["passed"]);e=r["activity_edges"]["union_windows"][0]
            self.assertEqual((e["onset_error_samples"],e["offset_error_samples"]),(5,-5))
            self.assertFalse(inspect_audio_cue_energy(p,[(95,205)],edge_tolerance_samples=4,**args)["passed"])
            self.assertFalse(inspect_audio_cue_energy(p,[(10,30)],edge_tolerance_samples=4,**args)["passed"])
            with self.assertRaises(ValueError):inspect_audio_cue_energy(p,[(95,205)],edge_tolerance_samples=21,**args)
    def test_disjoint_search_does_not_double_scan(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"x.wav";pcm=[0]*30+[2000]*20+[0]*10+[2000]*20+[0]*20
            with wave.open(str(p),"wb") as w:
                w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000);w.writeframes(struct.pack("<100h",*pcm))
            r=inspect_audio_cue_energy(p,[(30,50),(60,80)],sample_rate=8000,total_samples=100,activity_threshold=1000,edge_tolerance_samples=0,edge_search_samples=30)
            self.assertTrue(r["passed"])
            report=r["activity_edges"];self.assertLessEqual(report["scanned_sample_frames"],100)
            self.assertEqual([(x["onset_error_samples"],x["offset_error_samples"]) for x in report["union_windows"]],[(0,0),(0,0)])
