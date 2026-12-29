import unittest,tempfile,wave,struct,shutil,math
from pathlib import Path
from video_engine.decoded_quality import inspect_audio_cue_energy
@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
class StereoCueEnergyTests(unittest.TestCase):
    def test_channel_rms_and_native_stereo(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"stereo.wav";m=Path(d)/"mono.wav"
            for f,ch,pcm in ((p,2,[0,0]*80+[1000,2000]*80+[0,0]*80),(m,1,[1000]*240)):
                with wave.open(str(f),"wb") as w:
                    w.setnchannels(ch);w.setsampwidth(2);w.setframerate(8000);w.writeframes(struct.pack("<"+"h"*len(pcm),*pcm))
            r=inspect_audio_cue_energy(p,[(80,160)],sample_rate=8000,total_samples=240,channels=2,max_peak_abs=2000,max_outside_rms=0)
            self.assertTrue(r["passed"]);self.assertEqual(r["cues"][0]["channel_rms"],[1000.,2000.]);self.assertAlmostEqual(r["cues"][0]["rms"],math.sqrt(2500000));self.assertEqual(r["outside_channel_rms"],[0.,0.])
            with self.assertRaisesRegex(ValueError,"native stereo"):inspect_audio_cue_energy(m,[(0,80)],sample_rate=8000,total_samples=240,channels=2)
