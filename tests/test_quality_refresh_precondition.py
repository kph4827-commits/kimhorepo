import hashlib,json,tempfile,unittest
from pathlib import Path
from video_engine.quality_batch_refresh import refresh_quality_manifest,main
class RefreshPinTests(unittest.TestCase):
    def test_pins_and_precondition(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); f=root/"a.json";f.write_text("{}")
            m=root/"manifest.json";dest=root/"new.json"
            m.write_text(json.dumps({"schema_version":1,"cases":[{"name":"a","baseline":"a.json","current":"b.json","source_pins":{"baseline":"0"*64,"current":None}}]}))
            digest=hashlib.sha256(m.read_bytes()).hexdigest()
            self.assertEqual(main([str(m),"--refresh-to",str(dest),"--expected-manifest-sha256","f"*64]),2)
            self.assertFalse(dest.exists())
            r=refresh_quality_manifest(m,refresh_to=dest,expected_manifest_sha256=digest)
            self.assertEqual(r["cases"][0]["old_pins"]["baseline"],"0"*64)
            self.assertEqual(r["cases"][0]["observed_pins"]["baseline"],hashlib.sha256(f.read_bytes()).hexdigest())
            self.assertEqual(r["refreshed_manifest_sha256"],hashlib.sha256(dest.read_bytes()).hexdigest())
            self.assertEqual(hashlib.sha256(m.read_bytes()).hexdigest(),digest)
