import tempfile,unittest,wave,struct
from pathlib import Path
from video_engine.render_job_cache import mix_pcm_scene_cues,materialize_scene_job,inspect_scene_cache
class StereoSliceTests(unittest.TestCase):
    def test_slice_pan_cache_equivalence(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);src=p/"source.wav"
            with wave.open(str(src),"wb") as w:
                w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000);w.writeframes(struct.pack("<6h",1,2,3,4,5,6))
            cues=[dict(id="a",source_id="s",start_sample=0,end_sample_exclusive=4,samples=4,source_start_sample=0,pan_milli=-1000),dict(id="b",source_id="s",start_sample=2,end_sample_exclusive=6,samples=4,source_start_sample=2,pan_milli=1000)]
            plan=dict(sample_rate=8000,total_samples=6,cues=cues)
            for block in (1,3):
                for cap in (0,12):
                    out=p/f"out{block}_{cap}.wav";r=mix_pcm_scene_cues(plan,{"s":src},out,channels=2,block_samples=block,max_cached_pcm_bytes=cap)
                    self.assertEqual(r["read_source_samples"],6 if cap else 8)
                    with wave.open(str(out),"rb") as w:
                        self.assertEqual(w.getnchannels(),2)
                        self.assertEqual(struct.unpack("<12h",w.readframes(6)),(1,0,2,0,3,3,4,4,0,5,0,6))
            with self.assertRaises(ValueError):mix_pcm_scene_cues(plan,{"s":src},p/"mono.wav")
            cues[1]["source_start_sample"]=3
            with self.assertRaises(ValueError):mix_pcm_scene_cues(plan,{"s":src},p/"bad.wav",channels=2)
    def test_native_stereo_balance(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);src=p/"source.wav"
            with wave.open(str(src),"wb") as w:
                w.setnchannels(2);w.setsampwidth(2);w.setframerate(8000);w.writeframes(struct.pack("<4h",1000,-2000,-1000,2000))
            c=dict(id="a",start_sample=0,end_sample_exclusive=2,samples=2,pan_milli=500)
            plan=dict(sample_rate=8000,total_samples=2,cues=[c]);out=p/"out.wav"
            mix_pcm_scene_cues(plan,{"a":src},out,channels=2,block_samples=1)
            with wave.open(str(out),"rb") as w:self.assertEqual(struct.unpack("<4h",w.readframes(2)),(500,-2000,-500,2000))
    def test_exposure_cache_key(self):
        job=dict(start_frame=0,end_frame_exclusive=2,frames=2,fps=24);motion=dict(schema_version=1,fps=24,poses=[{},{}])
        def render(**kw):kw["output_path"].write_bytes(b"x");return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d:
            materialize_scene_job(d,"v",job,motion,renderer=render)
            self.assertTrue(inspect_scene_cache(d,"v",job,motion,exposure_ev=0)["cache_hit"])
            self.assertFalse(inspect_scene_cache(d,"v",job,motion,exposure_ev=.3)["cache_hit"])
            materialize_scene_job(d,"v",job,motion,renderer=render,exposure_ev=.3)
            self.assertTrue(inspect_scene_cache(d,"v",job,motion,exposure_ev=.3)["cache_hit"])
