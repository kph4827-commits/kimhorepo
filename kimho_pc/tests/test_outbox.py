import tempfile,unittest,subprocess,sys,zipfile
from pathlib import Path
from unittest.mock import patch
from kimho_pc import outbox as o
from kimho_pc.devtools import git,automatic_candidate,ORIGIN

class OfflineTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name);self.repo=self.root/"source";self.repo.mkdir()
        git(self.repo,"init","--object-format=sha256",".")
        self.rel="video_engine/storyboard.py"
        p=self.repo/self.rel;p.parent.mkdir();p.write_bytes(b"def example():\n    return 1\n")
        git(self.repo,"add",".");git(self.repo,"-c","user.name=Fixture","-c","user.email=test@example.invalid","commit","-m","base")
        subprocess.run([sys.executable,str(Path(o.__file__).parent/"ci/seed.py")],cwd=self.repo,check=True)
        self.seed=self.repo/"source-seed.zip"
    def edit(self,w):
        return automatic_candidate(w.root,self.rel,1,2,"def example():\n    return 2")
    def test_seed_commit_offline_restart_upload(self):
        w=o.from_seed(self.root,self.seed)
        git(w.root,"config","user.name","Fixture");git(w.root,"config","user.email","test@example.invalid")
        row=o.save(self.root,w,self.edit(w))
        self.assertEqual(row["state"],"commit",row)
        remote=self.root/"remote";remote.mkdir();git(remote,"init","--bare","--object-format=sha256",".")
        with patch("kimho_pc.devtools.git",side_effect=RuntimeError("offline")):
            with self.assertRaises(RuntimeError):o.upload(self.root,row["id"],row["diff"])
        self.assertEqual(o.pending(self.root),[row])
        def temp_git(root,*args,**kwargs):
            if args[0]=="push":
                self.assertEqual(args[-1],"HEAD:refs/heads/"+w.branch)
                return git(root,"-c","protocol.file.allow=always",*args[:-2],str(remote),args[-1])
            return git(root,*args,**kwargs)
        # The server knows the base, just like GitHub.
        git(self.repo,"-c","protocol.file.allow=always","push",str(remote),"HEAD:refs/heads/base")
        with patch("kimho_pc.devtools.git",side_effect=temp_git):
            sha,url=o.upload(self.root,row["id"],row["diff"])
        self.assertEqual(git(remote,"rev-parse",w.branch),sha)
        self.assertEqual(o.pending(self.root),[])
    def test_no_git(self):
        with patch.object(o,"git_exe",return_value=None):
            w=o.from_seed(self.root,self.seed);row=o.save(self.root,w,self.edit(w))
            self.assertEqual(row["state"],"patch")
            self.assertIn("return 2",(o.path_for(self.root,row["id"])/self.rel).read_text())
        with self.assertRaises(ValueError):o.upload(self.root,row["id"],"not approved")
        with self.assertRaises(ValueError):o.path_for(self.root,"../escape")
