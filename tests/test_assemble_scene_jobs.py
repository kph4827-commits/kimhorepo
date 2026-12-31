import tempfile,unittest,shutil,subprocess
from pathlib import Path
from video_engine.render_job_cache import assemble_cached_scene_jobs,materialize_render_job
@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
class AssembleSceneJobsTests(unittest.TestCase):
    def test_actual_copy_and_fail_closed(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);jobs=[dict(start_frame=i*3,end_frame_exclusive=(i+1)*3,frames=3,fps=24,scene_id="s") for i in range(2)]
            def render(out):
                subprocess.run(["ffmpeg","-nostdin","-v","error","-f","lavfi","-i","color=c=blue:s=64x64:r=24","-frames:v","3","-c:v","libx264","-threads","1","-pix_fmt","yuv420p",str(out)],check=True,timeout=15)
                return {"status":"pass"}
            e=materialize_render_job(p/"cache","v",{"frames":3},render)
            output=p/"joined.mp4"
            r=assemble_cached_scene_jobs([e,e],jobs,output)
            self.assertEqual((r["mode"],r["frames"],r["fps"]),("stream_copy",6,24));self.assertTrue(output.exists())
            with self.assertRaises(FileExistsError):assemble_cached_scene_jobs([e,e],jobs,output)
            with self.assertRaisesRegex(ValueError,"input byte budget"):assemble_cached_scene_jobs([e,e],jobs,p/"too_small.mp4",max_input_bytes=e["manifest"]["artifact"]["bytes"]-1)
            Path(e["path"]).write_bytes(b"corrupt")
            with self.assertRaisesRegex(ValueError,"Invalid assembly source|fingerprint"):assemble_cached_scene_jobs([e,e],jobs,p/"corrupt.mp4")
            self.assertFalse((p/"corrupt.mp4").exists())
