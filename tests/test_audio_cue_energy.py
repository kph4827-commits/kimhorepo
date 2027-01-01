import unittest,tempfile,wave,struct,shutil
from pathlib import Path
from video_engine.decoded_quality import inspect_audio_cue_energy
@unittest.skipUnless(shutil.which("ffmpeg"),"FFmpeg required")
class AudioCueEnergyTests(unittest.TestCase):
    def test_exact_overlaps_and_outside(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"x.wav";samples=[0]*80+[1000]*80+[0]*80
            with wave.open(str(p),"wb") as w:
                w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000);w.writeframes(struct.pack("<240h",*samples))
            r=inspect_audio_cue_energy(p,[(80,160),(100,140)],sample_rate=8000,total_samples=240,max_outside_rms=0)
            self.assertTrue(r["passed"]);self.assertEqual(r["outside_samples"],160)
            self.assertEqual(r["energy_scan_samples"],240)
            self.assertEqual([x["rms"] for x in r["cues"]],[1000.,1000.])
            self.assertFalse(inspect_audio_cue_energy(p,[(0,80)],sample_rate=8000,total_samples=240)["passed"])
            with self.assertRaises(ValueError):inspect_audio_cue_energy(p,[(0,241)],sample_rate=8000,total_samples=240)
