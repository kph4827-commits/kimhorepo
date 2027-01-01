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
    def test_bad_cache_and_broken_git(self):
        bad=self.root/"dev-repository.git";bad.mkdir()
        (bad/"keep").write_text("preserve")
        with patch.object(o,"SEED",self.seed),patch.object(o,"git",side_effect=RuntimeError("fatal: not a git repository (or any of the parent directories): .git")),patch.object(o,"prepare_workspace",side_effect=RuntimeError("not a git repository")):
            w=o.prepare(self.root)
            row=o.save(self.root,w,self.edit(w))
            self.assertEqual(row["state"],"patch")
            self.assertIn("인식 실패",row["reason"])
            self.assertEqual(o.pending(self.root),[row])
        recovered=o.managed_repo(self.root,True)
        self.assertNotEqual(recovered,bad)
        self.assertEqual(o.managed_repo(self.root),recovered)
        self.assertEqual((bad/"keep").read_text(),"preserve")
    def test_lost_metadata_rebuild(self):
        import shutil
        w=o.from_seed(self.root,self.seed)
        restored=o.from_seed(self.root,self.seed)
        for ws in (w,restored):
            git(ws.root,"config","user.name","Fixture")
            git(ws.root,"config","user.email","test@example.invalid")
        row=o.save(self.root,w,self.edit(w))
        self.assertEqual(row["state"],"commit")
        shutil.rmtree(w.root/".git",onerror=lambda fn,p,e: (__import__("os").chmod(p,0o700),fn(p)))
        with patch.object(o,"prepare_workspace",return_value=restored),patch.object(o.Workspace,"push",return_value="test"):
            sha,_=o.upload(self.root,row["id"],row["diff"])
        self.assertEqual(git(restored.root,"rev-parse","HEAD"),sha)
        self.assertFalse(o.pending(self.root))
    def test_quality_draft_without_git_metadata(self):
        from kimho_pc.chat_development import make_draft
        from kimho_pc.research import plan_for
        from kimho_pc.devtools import selection,read_source
        rel="kimho_pc/quality.py"
        with zipfile.ZipFile(self.seed,"a") as z:z.write(Path(o.__file__).parent/"quality.py","files/"+rel)
        goal="채팅답변 품질 향상"
        def reply(body,port):
            source=body["messages"][1]["content"].split("```python\n")[1].split("```")[0]
            return {"choices":[{"message":{"content":source.replace("return text",'return text + " 핵심을 먼저 설명하세요."')}}]}
        with patch.object(o,"SEED",self.seed),patch.object(o,"git",side_effect=RuntimeError("fatal: not a git repository")):
            draft=make_draft(self.root,plan_for(goal),goal,1234,reply,offline=True,allow_local=True,prepare=lambda root:o.prepare(root,True))
            self.assertTrue(draft.valid,draft.error)
            row=o.save(self.root,draft.workspace,automatic_candidate(draft.workspace.root,*draft.target,draft.replacement))
            self.assertEqual(row["state"],"patch")
            self.assertEqual(row["file"],rel)
