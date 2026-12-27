import json,os,tempfile,unittest
from pathlib import Path
from video_engine.attempt_log_retention import plan_attempt_log_retention
class AttemptRetentionTests(unittest.TestCase):
    def test_dry_run(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            def log(i,status,mtime):
                run=f"{i:032x}";p=root/f"render-attempt-{run}.json"
                p.write_text(json.dumps({"schema_version":1,"run_id":run,"status":status,"attempts":[]}));os.utime(p,(mtime,mtime));return p
            old=log(1,"completed",10);new=log(2,"cancelled",30);active=log(3,"running",2)
            (root/"unrelated.json").write_text("{}");(root/"render-attempt-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa.json").write_text("broken")
            (root/"render-attempt-bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb.json").symlink_to(old)
            r=plan_attempt_log_retention(root,keep=1,min_age_seconds=20,now=100)
            self.assertEqual([x["name"] for x in r["candidates"]],[old.name])
            self.assertEqual(r["ignored_entries"],4);self.assertEqual(len(list(root.iterdir())),6)
            self.assertTrue(old.exists() and new.exists() and active.exists())
            self.assertEqual(plan_attempt_log_retention(root,keep=0,min_age_seconds=100,now=100)["candidates"],[])
            with self.assertRaises(ValueError):plan_attempt_log_retention(root,max_entries=2)
            print("RETENTION",r)
