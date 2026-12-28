import shutil,subprocess,tempfile,unittest,wave
from pathlib import Path
import numpy as np
from video_engine.duel_audio_sync import inspect_duel_audio_sync,assess_impact_onsets
class TailTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg unavailable")
    def test_decoded_close_original_impulses(self):
        rate=16000;pcm=np.zeros(rate,dtype="<i2")
        pcm[8000:8320]=5000;pcm[11200:11520]=5000
        contacts=[dict(contact_index=i,event_phase_seconds=t,decoded_pts_seconds=t) for i,t in enumerate((.5,.7))]
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"impulse.wav";movie=Path(d)/"test.mp4"
            with wave.open(str(f),"wb") as w:w.setparams((1,2,rate,0,"NONE","not compressed"));w.writeframes(pcm.tobytes())
            subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","color=c=blue:s=32x32:r=24:d=1","-i",str(f),"-c:v","libx264","-c:a","aac","-shortest",str(movie)],check=True,timeout=30)
            self.assertEqual(inspect_duel_audio_sync(movie,contacts)["status"],"inconclusive")
            r=inspect_duel_audio_sync(movie,contacts,effect_tail_seconds=.025,min_energy_ratio=3)
            self.assertEqual(r["status"],"pass",r)
            print("AUDIO_CLOSE_IMPACTS",[(c["audio_offset_ms"],c["energy_ratio"]) for c in r["contacts"]])
    def test_invalid_tail(self):
        with self.assertRaises(ValueError):assess_impact_onsets([],16000,0,[],effect_tail_seconds=0)
