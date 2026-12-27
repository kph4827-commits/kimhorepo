import tempfile,unittest,json,os
from pathlib import Path
from video_engine.attempt_log_retention import plan_attempt_log_retention,cleanup_attempt_logs
@unittest.skipUnless(hasattr(os,"O_NOFOLLOW") and os.unlink in os.supports_dir_fd,"POSIX required")
class AttemptCleanupTests(unittest.TestCase):
    def log(self,root,i,status="completed"):
        run=f"{i:032x}";p=root/f"render-attempt-{run}.json"
        p.write_text(json.dumps({"schema_version":1,"run_id":run,"status":status,"attempts":[]}));return p
    def test_opt_in_and_changed_content(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);a=self.log(root,1);b=self.log(root,2);c=self.log(root,3,"running")
            plan=plan_attempt_log_retention(root,keep=0,min_age_seconds=0)
            accepted=cleanup_attempt_logs(root,plan);self.assertEqual(set(accepted["eligible"]),{a.name,b.name});self.assertEqual(accepted["removed"],[])
            with self.assertRaises(ValueError):cleanup_attempt_logs(root,plan,apply=True)
            b.write_text("{}")
            r=cleanup_attempt_logs(root,plan,apply=True,exclusive_access=True)
            self.assertEqual(r["removed"],[a.name]);self.assertEqual(r["skipped"],[b.name]);self.assertTrue(b.exists() and c.exists())
            print("CLEANUP",r)
    def test_symlink_and_other_directory(self):
        with tempfile.TemporaryDirectory() as d,tempfile.TemporaryDirectory() as other:
            root=Path(d);a=self.log(root,1)
            plan=plan_attempt_log_retention(root,keep=0,min_age_seconds=0)
            with self.assertRaises(ValueError):cleanup_attempt_logs(other,plan)
            a.unlink();target=Path(other)/"keep";target.write_text("keep");a.symlink_to(target)
            r=cleanup_attempt_logs(root,plan,apply=True,exclusive_access=True)
            self.assertEqual(r["removed"],[]);self.assertEqual(target.read_text(),"keep")
