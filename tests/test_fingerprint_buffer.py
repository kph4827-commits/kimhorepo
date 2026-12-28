import hashlib,tempfile,unittest
from pathlib import Path
from video_engine.stage_artifact import fingerprint_stage_artifact
class FingerprintBuffer(unittest.TestCase):
    def test_partial_final_block_and_small_files(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"data"
            for data in (b"x",b"a"*(2*1024*1024)+b"tail"):
                p.write_bytes(data);r=fingerprint_stage_artifact(p)
                self.assertEqual((r["bytes"],r["sha256"]),(len(data),hashlib.sha256(data).hexdigest()))
                with self.assertRaises(ValueError):fingerprint_stage_artifact(p,max_bytes=max(0,len(data)-1))
