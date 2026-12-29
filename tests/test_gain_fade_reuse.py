import tempfile,unittest,wave,struct
from pathlib import Path
from video_engine.render_job_cache import mix_pcm_scene_cues,materialize_scene_job,inspect_scene_cache
class GainFadeReuseTests(unittest.TestCase):
    def test_shared_cache_and_fades(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);src=p/"source.wav"
            with wave.open(str(src),"wb") as w:
                w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000);w.writeframes(struct.pack("<4h",1000,-1000,1000,-1000))
            cues=[dict(id="a",source_id="s",start_sample=0,end_sample_exclusive=4,samples=4,gain_milli=500,fade_in_samples=2,fade_out_samples=2),dict(id="b",source_id="s",start_sample=2,end_sample_exclusive=6,samples=4)]
            plan=dict(sample_rate=8000,total_samples=6,cues=cues)
            for block in (1,3,6):
                for cap in (0,8):
                    out=p/f"out{block}_{cap}.wav"
                    r=mix_pcm_scene_cues(plan,{"s":src},out,block_samples=block,max_cached_pcm_bytes=cap)
                    self.assertEqual(r["read_source_samples"],4 if cap else 8)
                    self.assertEqual(r["unique_sources"],1)
                    with wave.open(str(out),"rb") as w:self.assertEqual(struct.unpack("<6h",w.readframes(6)),(0,-250,1250,-1000,1000,-1000))
            cues[0]["gain_milli"]=True
            with self.assertRaises(ValueError):mix_pcm_scene_cues(plan,{"s":src},p/"bad.wav")
            self.assertFalse((p/"bad.wav").exists())
    def test_shift_cache_key(self):
        job=dict(start_frame=0,end_frame_exclusive=2,frames=2,fps=24)
        motion=dict(schema_version=1,fps=24,poses=[{},{}])
        def render(**kw):kw["output_path"].write_bytes(b"x");return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d:
            materialize_scene_job(d,"v",job,motion,renderer=render)
            self.assertTrue(inspect_scene_cache(d,"v",job,motion,camera_shift=(0,0))["cache_hit"])
            self.assertFalse(inspect_scene_cache(d,"v",job,motion,camera_shift=(.05,0))["cache_hit"])
            materialize_scene_job(d,"v",job,motion,renderer=render,camera_shift=(.05,0))
            self.assertTrue(inspect_scene_cache(d,"v",job,motion,camera_shift=[.05,0])["cache_hit"])
