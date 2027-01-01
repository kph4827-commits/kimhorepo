import hashlib,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from video_engine import quality_batch_refresh as mod
class RefreshRaceTests(unittest.TestCase):
    def test_changed_source_aborts_publish(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);src=root/"a.json";src.write_text("{}")
            manifest=root/"manifest.json";out=root/"new.json"
            manifest.write_text(json.dumps({"schema_version":1,"cases":[{"name":"a","baseline":"a.json","current":"missing.json","source_pins":{"baseline":hashlib.sha256(src.read_bytes()).hexdigest(),"current":None}}]}))
            orig=mod._report_bytes;calls=[]
            def changing(p):
                calls.append(p)
                if len(calls)==2:src.write_text('{"change":true}')
                return orig(p)
            with patch.object(mod,"_report_bytes",side_effect=changing):
                with self.assertRaisesRegex(ValueError,"Source changed during refresh"):mod.refresh_quality_manifest(manifest,refresh_to=out)
            self.assertFalse(out.exists());self.assertEqual(len(calls),2)
