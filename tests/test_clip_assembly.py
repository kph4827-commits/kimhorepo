import shutil,subprocess,tempfile,unittest
from pathlib import Path
from video_engine.clip_assembly import assemble_verified_clips
from video_engine.stage_artifact import fingerprint_stage_artifact
@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg unavailable")
class AssemblyTests(unittest.TestCase):
    def test_assemble_two_verified_clips(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"clip.mp4";out=Path(d)/"out.mp4"
            subprocess.run(["ffmpeg","-nostdin","-v","error","-f","lavfi","-i","color=blue:s=32x32:r=24","-frames:v","3","-c:v","libx264","-pix_fmt","yuv420p",str(p)],check=True,timeout=20)
            m=fingerprint_stage_artifact(p)
            r=assemble_verified_clips([(p,m,3),(p,m,3)],out,fps=24,width=32,height=32)
            self.assertEqual(r["frames"],6);self.assertEqual(r["artifact"],fingerprint_stage_artifact(out))
            with self.assertRaises(ValueError):assemble_verified_clips([(p,m,4)],Path(d)/"bad.mp4",fps=24,width=32,height=32)
