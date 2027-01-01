import unittest,tempfile,wave,struct,shutil
from pathlib import Path
from video_engine.decoded_quality import inspect_audio_cue_energy
@unittest.skipUnless(shutil.which("ffmpeg"),"FFmpeg required")
class AudioCueLimitTests(unittest.TestCase):
    def test_bounds_and_peak(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"x.wav"
            with wave.open(str(p),"wb") as w:
                w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000);w.writeframes(struct.pack("<240h",*([0]*80+[-1000]*80+[0]*80)))
            opts=dict(sample_rate=8000,total_samples=240)
            r=inspect_audio_cue_energy(p,[(80,160)],cue_rms_limits=[(900,1100)],max_peak_abs=1000,**opts)
            self.assertTrue(r["passed"]);self.assertEqual(r["peak_abs"],1000)
            self.assertFalse(inspect_audio_cue_energy(p,[(80,160)],cue_rms_limits=[(None,999)],**opts)["passed"])
            self.assertFalse(inspect_audio_cue_energy(p,[(80,160)],max_peak_abs=999,**opts)["passed"])
            with self.assertRaises(ValueError):inspect_audio_cue_energy(p,[(80,160)],cue_rms_limits=[],**opts)
