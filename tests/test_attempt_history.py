import tempfile,unittest,json,os
from pathlib import Path
from unittest.mock import patch
from video_engine.checkpoint_movie import retry_checkpointed_movie,CheckpointMovieResult,RenderCancelled
from video_engine.attempt_history import summarize_attempt_history,write_attempt_history_report
from video_engine.attempt_history_cli import main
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
    def test_window_and_atomic_export(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"logs";root.mkdir();dest=Path(d)/"report.json"
            for i,(st,mtime) in enumerate([("completed",100),("encoder_failure",150),("completed",200)]):
                rid=str(i)*32;p=root/f"render-attempt-{rid}.json"
                rows=[{"attempt":j,"status":name,"elapsed_seconds":1,"backoff_seconds":0} for j,name in enumerate(("encoder_failure",st),1)]
                p.write_text(json.dumps({"schema_version":1,"run_id":rid,"status":st,"attempts":rows}));os.utime(p,(mtime,mtime))
            r=write_attempt_history_report(root,dest,since_epoch=100,until_epoch=200)
            self.assertEqual((r["recovered_runs"],r["retried_terminal_runs"],r["recovery_rate"]),(1,2,.5))
            self.assertEqual(r["mtime_window"]["outside_entries"],1)
            bucketed=summarize_attempt_history(root,bucket_seconds=120)
            self.assertEqual([b["start_epoch"] for b in bucketed["mtime_buckets"]],[0,120])
            self.assertEqual([b["recovery_rate"] for b in bucketed["mtime_buckets"]],[1.,.5])
            self.assertEqual(sum(sum(b["runs"].values()) for b in bucketed["mtime_buckets"]),3)
            self.assertEqual(main([str(root),str(dest),"--since-epoch","250","--bucket-seconds","120"]),3)
            self.assertEqual(main([str(root),str(dest),"--since-epoch","100","--until-epoch","200"]),0)
            self.assertEqual(json.loads(dest.read_text()),r)
            prior=dest.read_bytes()
            self.assertEqual(main([str(root),str(dest),"--bucket-seconds","10"]),2)
            self.assertEqual(dest.read_bytes(),prior)
            self.assertIsNone(summarize_attempt_history(root,since_epoch=250)["recovery_rate"])
            prior=dest.read_bytes()
            with self.assertRaises(ValueError):write_attempt_history_report(root,dest,since_epoch=200,until_epoch=100)
            self.assertEqual(dest.read_bytes(),prior)
            with self.assertRaises(ValueError):write_attempt_history_report(root,root/"r.json")
