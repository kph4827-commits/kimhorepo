import tempfile,unittest,json,os
from pathlib import Path
from unittest.mock import patch
from video_engine.checkpoint_movie import retry_checkpointed_movie,RenderCancelled,CheckpointMovieResult
from video_engine.work_lease import LeaseLost
class StructuredRetentionTests(unittest.TestCase):
    def test_terminal_categories(self):
        for error,status in [(RenderCancelled("secret"),"cancelled"),(LeaseLost("secret"),"lease_lost")]:
            with tempfile.TemporaryDirectory() as d,patch("video_engine.checkpoint_movie.make_checkpointed_movie",side_effect=error):
                root=Path(d)
                with self.assertRaises(type(error)):retry_checkpointed_movie(None,root/"out",root/"cache",retry_if=lambda _:False,attempt_log_dir=root,retention_keep=1)
                log=next(root.glob("*.json"));row=json.loads(log.read_text())
                self.assertEqual(row["status"],status);self.assertEqual(row["retention_diagnostics"]["status"],"available")
                self.assertNotIn("secret",log.read_text())
                print("STRUCTURED_RETENTION",row["status"],row["retention_diagnostics"]["finalized_logs"])
    def test_completed_and_optional_write_failure(self):
        with tempfile.TemporaryDirectory() as d,patch("video_engine.checkpoint_movie.make_checkpointed_movie",return_value=CheckpointMovieResult(2,0,2,2048)):
            root=Path(d);r=retry_checkpointed_movie(None,root/"out",root/"cache",retry_if=lambda _:False,attempt_log_dir=root,retention_keep=1)
            row=json.loads(next(root.glob("*.json")).read_text());self.assertEqual(row["retention_diagnostics"],r.retention_diagnostics)
            self.assertTrue(r.retention_diagnostics_written)
            real=os.replace
            def replace_failed(src,dest):
                if "retention_diagnostics" in Path(src).read_text():raise OSError("injected")
                return real(src,dest)
            with patch("video_engine.checkpoint_movie.os.replace",side_effect=replace_failed):
                q=retry_checkpointed_movie(None,root/"out",root/"cache",retry_if=lambda _:False,attempt_log_dir=root,retention_keep=1)
            self.assertTrue(q.attempt_log_written);self.assertFalse(q.retention_diagnostics_written)
            self.assertEqual(json.loads((root/("render-attempt-"+q.attempt_run_id+".json")).read_text())["status"],"completed")
