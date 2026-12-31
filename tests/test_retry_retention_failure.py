import tempfile,unittest,json
from pathlib import Path
from unittest.mock import patch
from video_engine.checkpoint_movie import retry_checkpointed_movie,CheckpointMovieResult
from video_engine.encode import EncoderFailure
class RetentionFailureTests(unittest.TestCase):
    def test_terminal_note(self):
        with tempfile.TemporaryDirectory() as d,patch("video_engine.checkpoint_movie.make_checkpointed_movie",side_effect=EncoderFailure("original")):
            root=Path(d)
            with self.assertRaisesRegex(EncoderFailure,"original") as ctx:retry_checkpointed_movie(None,root/"out",root/"cache",retry_if=lambda _:False,attempt_log_dir=root,retention_keep=1)
            self.assertIn('"status": "available"',ctx.exception.__notes__[0]);self.assertEqual(len(list(root.glob("render-attempt-*.json"))),1)
            print("TERMINAL_RETENTION",ctx.exception.__notes__)
    def test_scan_failure_preserves_publication(self):
        with tempfile.TemporaryDirectory() as d,patch("video_engine.checkpoint_movie.make_checkpointed_movie",return_value=CheckpointMovieResult(2,0,2,2048)):
            root=Path(d);(root/"foreign").write_text("x")
            r=retry_checkpointed_movie(None,root/"out",root/"cache",retry_if=lambda _:False,attempt_log_dir=root,retention_keep=1,retention_max_entries=1)
            self.assertEqual(r.frames,2);self.assertEqual(r.retention_diagnostics,{"status":"unavailable","dry_run":True})
            self.assertTrue((root/"foreign").exists())
