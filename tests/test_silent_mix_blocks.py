import tempfile,unittest,wave,struct
from pathlib import Path
from video_engine.render_job_cache import mix_pcm_scene_cues,materialize_scene_job,inspect_scene_cache
class SilentMixTests(unittest.TestCase):
    def test_skip_identical_and_limit(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);src=p/"source.wav"
            with wave.open(str(src),"wb") as w:
                w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000);w.writeframes(struct.pack("<4h",100,200,-100,-200))
            cue=dict(id="a",start_sample=8,end_sample_exclusive=12,samples=4)
            plan=dict(sample_rate=8000,total_samples=24,cues=[cue])
            a=mix_pcm_scene_cues(plan,{"a":src},p/"a.wav",channels=2,block_samples=4)
            b=mix_pcm_scene_cues(plan,{"a":src},p/"b.wav",channels=2,block_samples=4,skip_silent_blocks=False)
            self.assertEqual((a["silent_blocks"],a["skipped_silent_sample_frames"],a["mixed_blocks"]),(5,20,1))
            self.assertEqual(b["mixed_blocks"],6);self.assertEqual((p/"a.wav").read_bytes(),(p/"b.wav").read_bytes())
            with self.assertRaisesRegex(ValueError,"output byte budget"):mix_pcm_scene_cues(plan,{"a":src},p/"bad.wav",channels=2,max_output_bytes=139)
            self.assertFalse((p/"bad.wav").exists())
    def test_light_cache(self):
        job=dict(start_frame=0,end_frame_exclusive=2,frames=2,fps=24);motion=dict(schema_version=1,fps=24,poses=[{},{}])
        def render(**kw):kw["output_path"].write_bytes(b"x");return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d:
            materialize_scene_job(d,"v",job,motion,renderer=render)
            self.assertTrue(inspect_scene_cache(d,"v",job,motion,light_energy_scale=1)["cache_hit"])
            self.assertFalse(inspect_scene_cache(d,"v",job,motion,light_energy_scale=1.1)["cache_hit"])
            materialize_scene_job(d,"v",job,motion,renderer=render,light_energy_scale=1.1)
            self.assertTrue(inspect_scene_cache(d,"v",job,motion,light_energy_scale=1.1)["cache_hit"])
