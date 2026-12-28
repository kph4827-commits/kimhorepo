import tempfile,unittest,json
from pathlib import Path
from unittest.mock import patch
from video_engine.checkpoint_movie import retry_checkpointed_movie,CheckpointMovieResult,RenderCancelled
from video_engine.attempt_history import summarize_attempt_history
class AttemptHistoryTests(unittest.TestCase):
    def test_aggregate(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);opts=dict(retry_if=lambda _:False,attempt_log_dir=root,retention_keep=1)
            with patch("video_engine.checkpoint_movie.make_checkpointed_movie",return_value=CheckpointMovieResult(2,0,2,2048)):
                retry_checkpointed_movie(None,root/"out",root/"cache",**opts)
            with patch("video_engine.checkpoint_movie.make_checkpointed_movie",side_effect=RenderCancelled("private path")):
                with self.assertRaises(RenderCancelled):retry_checkpointed_movie(None,root/"out",root/"cache",**opts)
            run="a"*32;(root/f"render-attempt-{run}.json").write_text(json.dumps({"schema_version":1,"run_id":run,"status":"running","attempts":[]}))
            (root/"foreign").write_text("secret");(root/f"render-attempt-{'b'*32}.json").symlink_to(root/"foreign")
            r=summarize_attempt_history(root);self.assertEqual((r["runs"]["completed"],r["runs"]["cancelled"],r["runs"]["running"]),(1,1,1))
            self.assertEqual(r["retention_diagnostics"]["available"],2);self.assertEqual(r["ignored_entries"],2)
            self.assertEqual(len(list(root.iterdir())),5)
            self.assertNotIn("secret",json.dumps(r))
            with self.assertRaises(ValueError):summarize_attempt_history(root,max_entries=1)
            print("RETRY_HISTORY",r)
