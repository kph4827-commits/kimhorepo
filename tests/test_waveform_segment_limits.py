import unittest,tempfile,wave,struct,shutil
from pathlib import Path
from video_engine.decoded_quality import compare_audio_waveform
@unittest.skipUnless(shutil.which("ffmpeg"),"FFmpeg required")
class SegmentLimits(unittest.TestCase):
    def test_distinct_thresholds_and_empty_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/"a.wav",Path(d)/"b.wav"
            for f,v in ((a,[1000]*10),(b,[1000]*5+[500]*5)):
                with wave.open(str(f),"wb") as w:
                    w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000);w.writeframes(struct.pack("<10h",*v))
            kw=dict(sample_rate=8000,total_samples=10,segment_windows=[(0,5),(5,10)],max_segment_rms_error=100)
            r=compare_audio_waveform(a,b,**kw,segment_limits=[{},{"max_rms_error":500}])
            self.assertTrue(r["passed"]);self.assertEqual(r["metric_scan_sample_frames"],10)
            self.assertFalse(compare_audio_waveform(a,b,**kw)["passed"])
            with self.assertRaises(ValueError):compare_audio_waveform(a,b,**{**kw,"segment_windows":[]})
            with self.assertRaises(ValueError):compare_audio_waveform(a,b,**kw,segment_limits=[{},{"min_similarity":2}])
