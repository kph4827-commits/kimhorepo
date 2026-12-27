import unittest,tempfile,json
from pathlib import Path
from unittest.mock import patch
from video_engine.checkpoint_movie import retry_checkpointed_movie,CheckpointMovieResult
class AttemptLogRunTests(unittest.TestCase):
    def test_unique_runs(self):
        with tempfile.TemporaryDirectory() as d,patch("video_engine.checkpoint_movie.make_checkpointed_movie",return_value=CheckpointMovieResult(4,4,0,256)):
            root=Path(d);opts=dict(retry_if=lambda _:True,attempt_log_dir=root)
            a=retry_checkpointed_movie(None,root/"out",root/"cache",**opts);b=retry_checkpointed_movie(None,root/"out",root/"cache",**opts)
            self.assertNotEqual(a.attempt_run_id,b.attempt_run_id)
            for r in (a,b):
                log=root/("render-attempt-"+r.attempt_run_id+".json");self.assertEqual(json.loads(log.read_text())["run_id"],r.attempt_run_id)
    def test_final_log_failure(self):
        with tempfile.TemporaryDirectory() as d,patch("video_engine.checkpoint_movie.make_checkpointed_movie",return_value=CheckpointMovieResult(4,4,0,256)),patch("video_engine.checkpoint_movie.os.replace",side_effect=[None,OSError("disk")]):
            r=retry_checkpointed_movie(None,Path(d)/"out",Path(d)/"cache",retry_if=lambda _:True,attempt_log_dir=d)
            self.assertFalse(r.attempt_log_written);self.assertEqual(r.frames,4)
    def test_db_sidecar_alias(self):
        with self.assertRaises(ValueError):retry_checkpointed_movie(None,"out","cache",retry_if=lambda _:True,attempt_log="cache-wal")
