import unittest,tempfile,wave,struct,shutil
from pathlib import Path
from video_engine.decoded_quality import compare_audio_waveform
@unittest.skipUnless(shutil.which("ffmpeg"),"FFmpeg required")
class WaveformSegmentTests(unittest.TestCase):
    def test_segment_gate_and_disjoint_scan(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);a=p/"a.wav";b=p/"b.wav"
            for f,v in ((a,[1000]*100),(b,[1000]*80+[-1000]*20)):
                with wave.open(str(f),"wb") as w:
                    w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000);w.writeframes(struct.pack("<100h",*v))
            opts=dict(sample_rate=8000,total_samples=100,min_similarity=.5)
            r=compare_audio_waveform(a,b,segment_windows=[(0,80),(80,100)],min_segment_similarity=.5,**opts)
            self.assertFalse(r["passed"]);self.assertAlmostEqual(r["similarity"],.6)
            self.assertEqual([x["passed"] for x in r["segments"]],[True,False]);self.assertEqual(r["metric_scan_sample_frames"],100)
            with self.assertRaises(ValueError):compare_audio_waveform(a,b,segment_windows=[(0,80),(79,100)],**opts)
