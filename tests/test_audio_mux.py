import tempfile,unittest,shutil,subprocess,wave
from pathlib import Path
from video_engine.render_job_cache import mux_verified_scene_audio,materialize_scene_job,inspect_scene_cache
class CameraScaleCacheTests(unittest.TestCase):
    def test_cache_identity(self):
        job=dict(start_frame=0,end_frame_exclusive=2,frames=2,fps=24)
        motion=dict(schema_version=1,fps=24,poses=[{},{}]);calls=[]
        def render(**kw):
            calls.append(kw);kw["output_path"].write_bytes(b"clip");return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d:
            self.assertFalse(materialize_scene_job(d,"v",job,motion,renderer=render)["cache_hit"])
            self.assertTrue(materialize_scene_job(d,"v",job,motion,renderer=render,camera_scale=1)["cache_hit"])
            self.assertFalse(inspect_scene_cache(d,"v",job,motion,camera_scale=1.1)["cache_hit"])
            self.assertFalse(materialize_scene_job(d,"v",job,motion,renderer=render,camera_scale=1.1)["cache_hit"])
            self.assertTrue(inspect_scene_cache(d,"v",job,motion,camera_scale=1.1)["cache_hit"])
            self.assertEqual(calls[1]["camera_scale"],1.1)
            with self.assertRaises(ValueError):inspect_scene_cache(d,"v",job,motion,camera_scale=True)
@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
class AudioMuxTests(unittest.TestCase):
    def test_real_mux_and_fail_closed(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);video=p/"in.mp4";audio=p/"audio.wav";output=p/"out.mp4"
            subprocess.run(["ffmpeg","-nostdin","-v","error","-f","lavfi","-i","color=c=blue:s=64x64:r=24","-frames:v","6","-c:v","libx264","-threads","1","-pix_fmt","yuv420p",str(video)],check=True,timeout=15)
            def wav(n):
                with wave.open(str(audio),"wb") as w:
                    w.setnchannels(1);w.setsampwidth(2);w.setframerate(48000);w.writeframes(b"\0\0"*n)
            wav(11999)
            with self.assertRaisesRegex(ValueError,"sample count"):mux_verified_scene_audio(video,audio,output,frames=6,fps=24)
            self.assertFalse(output.exists())
            wav(12000)
            r=mux_verified_scene_audio(video,audio,output,frames=6,fps=24)
            self.assertEqual((r["mode"],r["frames"],r["audio_samples"]),("video_stream_copy",6,12000))
            self.assertTrue(r["av_alignment"]["passed"])
            with self.assertRaises(FileExistsError):mux_verified_scene_audio(video,audio,output,frames=6,fps=24)
            with self.assertRaisesRegex(ValueError,"input byte budget"):mux_verified_scene_audio(video,audio,p/"small.mp4",frames=6,fps=24,max_input_bytes=1)
