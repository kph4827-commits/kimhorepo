import tempfile,unittest,wave,struct,json
from pathlib import Path
from video_engine.render_job_cache import materialize_scene_audio_mix
class ProvenanceTests(unittest.TestCase):
    def test_strict_and_legacy(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);src=p/"source.wav";root=p/"cache"
            with wave.open(str(src),"wb") as w:
                w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000);w.writeframes(struct.pack("<4h",100,200,300,400))
            plan=dict(sample_rate=8000,total_samples=4,cues=[dict(id="a",start_sample=0,end_sample_exclusive=4,samples=4)])
            first=materialize_scene_audio_mix(root,"v",plan,{"a":src},require_provenance=True)
            self.assertTrue(materialize_scene_audio_mix(root,"v",plan,{"a":src},cache_only=True,require_provenance=True)["cache_hit"])
            mp=first["path"].parent/"manifest.json";m=json.loads(mp.read_text())
            self.assertEqual(m["provenance"]["stage"],"audio_mix")
            m["provenance"]["plan_digest"]="wrong";mp.write_text(json.dumps(m))
            with self.assertRaisesRegex(ValueError,"provenance mismatch"):materialize_scene_audio_mix(root,"v",plan,{"a":src})
            m.pop("provenance");mp.write_text(json.dumps(m))
            self.assertTrue(materialize_scene_audio_mix(root,"v",plan,{"a":src})["cache_hit"])
            with self.assertRaisesRegex(ValueError,"provenance missing"):materialize_scene_audio_mix(root,"v",plan,{"a":src},require_provenance=True)
