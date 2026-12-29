import tempfile,unittest,wave,struct,shutil
from pathlib import Path
from video_engine.decoded_quality import compare_audio_waveform
@unittest.skipUnless(shutil.which("ffmpeg"),"FFmpeg required")
class WaveformTests(unittest.TestCase):
    def test_exact_invert_and_bounds(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);a=p/"a.wav";b=p/"b.wav"
            for f,values in ((a,[1000,-1000]*100),(b,[-1000,1000]*100)):
                with wave.open(str(f),"wb") as w:
                    w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000);w.writeframes(struct.pack("<200h",*values))
            opts=dict(sample_rate=8000,total_samples=200)
            r=compare_audio_waveform(a,a,max_rms_error=0,min_similarity=1,**opts)
            self.assertTrue(r["passed"]);self.assertEqual(r["rms_error"],0)
            r=compare_audio_waveform(a,b,min_similarity=0,**opts)
            self.assertFalse(r["passed"]);self.assertEqual(r["similarity"],-1.);self.assertEqual(r["rms_error"],2000)
            with self.assertRaises(ValueError):compare_audio_waveform(a,b,sample_rate=8000,total_samples=201)
