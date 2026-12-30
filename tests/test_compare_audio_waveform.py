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


    def test_same_resolved_input_decoded_once(self):
        import subprocess
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/"a.wav",Path(d)/"b.wav"
            for path in (a,b):
                with wave.open(str(path),"wb") as w:
                    w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000);w.writeframes(struct.pack("<10h",*range(10)))
            kw=dict(sample_rate=8000,total_samples=10,segment_windows=[(0,5),(5,10)],include_peak_location=True)
            with patch("video_engine.decoded_quality.subprocess.check_output",wraps=subprocess.check_output) as decode:
                same=compare_audio_waveform(a,a,**kw)
                self.assertEqual(decode.call_count,1)
            with patch("video_engine.decoded_quality.subprocess.check_output",wraps=subprocess.check_output) as decode:
                distinct=compare_audio_waveform(a,b,**kw)
                self.assertEqual(decode.call_count,2)
            self.assertEqual((same["decoded_pcm_bytes"],distinct["decoded_pcm_bytes"]),(20,40))
            self.assertEqual(same["segments"],distinct["segments"])
            self.assertEqual(same["similarity"],distinct["similarity"])
