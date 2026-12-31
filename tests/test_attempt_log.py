import unittest,tempfile,json
from pathlib import Path
from unittest.mock import patch
from video_engine.checkpoint_movie import retry_checkpointed_movie,CheckpointMovieResult,RenderCancelled
from video_engine.encode import EncoderFailure
class AttemptLogTests(unittest.TestCase):
    def test_terminal_failure_redacted(self):
        with tempfile.TemporaryDirectory() as d,patch("video_engine.checkpoint_movie.make_checkpointed_movie",side_effect=EncoderFailure("private /secret/file")):
            log=Path(d)/"a.json"
            with self.assertRaises(EncoderFailure):retry_checkpointed_movie(None,Path(d)/"out",Path(d)/"cache",retry_if=lambda _:True,max_attempts=2,attempt_log=log)
            r=json.loads(log.read_text());self.assertEqual(r["status"],"encoder_failure");self.assertEqual(len(r["attempts"]),2);self.assertNotIn("secret",log.read_text())
    def test_completed(self):
        with tempfile.TemporaryDirectory() as d,patch("video_engine.checkpoint_movie.make_checkpointed_movie",return_value=CheckpointMovieResult(4,4,0,256)):
            log=Path(d)/"a.json";r=retry_checkpointed_movie(None,Path(d)/"out",Path(d)/"cache",retry_if=lambda _:True,attempt_log=log)
            self.assertTrue(r.attempt_log_written);self.assertEqual(json.loads(log.read_text())["status"],"completed")
    def test_alias(self):
        with self.assertRaises(ValueError):retry_checkpointed_movie(None,"out","cache",retry_if=lambda _:True,attempt_log="out")
