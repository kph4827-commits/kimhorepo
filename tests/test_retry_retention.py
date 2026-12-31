import json,tempfile,unittest,os
from pathlib import Path
from video_engine.checkpoint_movie import retry_checkpointed_movie
class RetryRetentionTests(unittest.TestCase):
    def test_actual_render(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);logs=root/"logs";logs.mkdir();run="a"*32
            old=logs/f"render-attempt-{run}.json";old.write_text(json.dumps({"schema_version":1,"run_id":run,"status":"completed","attempts":[]}));os.utime(old,(1,1))
            opts=dict(input_fingerprint="a",renderer_version="1",width=16,height=16,fps=4,duration=.5,max_raw_bytes=10000,retry_if=lambda e:False,attempt_log_dir=logs,retention_keep=1,retention_min_age_seconds=0)
            result=retry_checkpointed_movie(lambda i,t:bytes([20,40,60,255])*256,root/"v.mp4",root/"cache.db",**opts)
            self.assertEqual(result.frames,2);self.assertEqual(result.retention_diagnostics["candidate_count"],1)
            self.assertTrue(old.exists());self.assertEqual(len(list(logs.iterdir())),2)
            print("RETRY_RETENTION",result.retention_diagnostics)
    def test_invalid_without_dir(self):
        with self.assertRaises(ValueError):retry_checkpointed_movie(None,"x","y",retry_if=lambda e:False,retention_keep=1)
