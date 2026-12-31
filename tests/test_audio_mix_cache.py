import tempfile,unittest,wave,struct
from pathlib import Path
from unittest.mock import patch
from video_engine.render_job_cache import materialize_scene_audio_mix,materialize_scene_job,inspect_scene_cache
class AudioMixCacheTests(unittest.TestCase):
    def test_cache_hit_content_change_and_corrupt(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);src=p/"s.wav";root=p/"cache"
            def write(v):
                with wave.open(str(src),"wb") as w:
                    w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000);w.writeframes(struct.pack("<4h",*([v]*4)))
            write(10);plan=dict(sample_rate=8000,total_samples=8,cues=[dict(id="a",start_sample=2,end_sample_exclusive=6,samples=4)])
            with self.assertRaises(FileNotFoundError):materialize_scene_audio_mix(root,"v",plan,{"a":src},cache_only=True)
            first=materialize_scene_audio_mix(root,"v",plan,{"a":src});self.assertFalse(first["cache_hit"])
            with patch("video_engine.render_job_cache.mix_pcm_scene_cues",side_effect=AssertionError("unexpected render")):
                hit=materialize_scene_audio_mix(root,"v",plan,{"a":src},cache_only=True);self.assertTrue(hit["cache_hit"])
            self.assertEqual(hit["path"],first["path"])
            write(20);second=materialize_scene_audio_mix(root,"v",plan,{"a":src});self.assertFalse(second["cache_hit"]);self.assertNotEqual(first["path"],second["path"])
            second["path"].write_bytes(b"bad")
            with self.assertRaisesRegex(ValueError,"Invalid cached audio"):materialize_scene_audio_mix(root,"v",plan,{"a":src})
    def test_source_mutation_rejects_publication(self):
        from video_engine.render_job_cache import mix_pcm_scene_cues
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);src=p/"s.wav";root=p/"cache"
            def write(v):
                with wave.open(str(src),"wb") as w:
                    w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000);w.writeframes(struct.pack("<4h",*([v]*4)))
            write(10);plan=dict(sample_rate=8000,total_samples=4,cues=[dict(id="a",start_sample=0,end_sample_exclusive=4,samples=4)])
            def changed(*args,**kwargs):
                result=mix_pcm_scene_cues(*args,**kwargs);write(20);return result
            with patch("video_engine.render_job_cache.mix_pcm_scene_cues",side_effect=changed):
                with self.assertRaisesRegex(ValueError,"source changed"):materialize_scene_audio_mix(root,"v",plan,{"a":src})
            self.assertEqual(list(root.iterdir()),[])
    def test_light_size_cache_identity(self):
        job=dict(start_frame=0,end_frame_exclusive=2,frames=2,fps=24);motion=dict(schema_version=1,fps=24,poses=[{},{}])
        def render(**kw):kw["output_path"].write_bytes(b"x");return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d:
            materialize_scene_job(d,"v",job,motion,renderer=render)
            self.assertTrue(inspect_scene_cache(d,"v",job,motion,light_size_scale=1)["cache_hit"])
            self.assertFalse(inspect_scene_cache(d,"v",job,motion,light_size_scale=1.2)["cache_hit"])
            materialize_scene_job(d,"v",job,motion,renderer=render,light_size_scale=1.2)
            self.assertTrue(inspect_scene_cache(d,"v",job,motion,light_size_scale=1.2)["cache_hit"])
