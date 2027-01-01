import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from kimho_pc.devtools import (ORIGIN,ALLOWED_FILES,git,approved_origin,workspace_from_base,
                               read_source,candidate,propose,function_ranges)
from kimho_pc.conversations import ConversationStore,validate_history
from kimho_pc.shared import SharedChat

class DevTests(unittest.TestCase):
    def test_conversation_save_load_delete(self):
        history=[{"role":"user","content":"안녕하세요"},{"role":"assistant","content":"안녕하세요!"}]
        with tempfile.TemporaryDirectory() as tmp:
            store=ConversationStore(Path(tmp)/"history.sqlite3")
            ident=store.save(history)
            self.assertEqual(store.save(history),ident)
            reopened=ConversationStore(Path(tmp)/"history.sqlite3")
            self.assertEqual(reopened.load(ident),history)
            shared=SharedChat(Mock());shared.replace(reopened.load(ident))
            self.assertEqual(shared.snapshot(),history)
            self.assertTrue(reopened.delete(ident));self.assertFalse(reopened.list())
            with self.assertRaises(ValueError):validate_history([{"role":"system","content":"bad"}])
    def test_real_git_worktree_and_commit_separate_original(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);repo=root/"repo";repo.mkdir()
            git(repo,"init","--object-format=sha256",".")
            git(repo,"config","user.name","Fixture");git(repo,"config","user.email","fixture@example.invalid")
            git(repo,"remote","add","origin",ORIGIN)
            path=repo/ALLOWED_FILES[0];path.parent.mkdir()
            path.write_text("def value():\n    return 1\n",encoding="utf-8")
            git(repo,"add","--",ALLOWED_FILES[0]);git(repo,"commit","--no-gpg-sign","-m","fixture")
            base=git(repo,"rev-parse","HEAD")
            work=workspace_from_base(repo,root/"worktrees",base)
            original=read_source(work.root,ALLOWED_FILES[0])
            self.assertEqual(function_ranges(original)[0][1:],(1,2))
            edit=candidate(work.root,ALLOWED_FILES[0],2,2,"    return 2")
            self.assertIn("+    return 2",edit.diff)
            commit=work.apply_commit(edit)
            self.assertNotEqual(base,commit)
            self.assertEqual(read_source(repo,ALLOWED_FILES[0]),original)
            self.assertIn("return 2",read_source(work.root,ALLOWED_FILES[0]))
            self.assertEqual(git(repo,"rev-parse","HEAD"),base)
            self.assertEqual(git(repo,"status","--porcelain"),"")
            # Test the exact push arguments but never push a fixture to user's repository.
            def local_git(r,*args,**kwargs):
                if args[0]=="push":
                    self.assertEqual(args[-1],"HEAD:refs/heads/"+work.branch)
                    self.assertNotIn("--force",args)
                    return ""
                return git(r,*args,**kwargs)
            with patch("kimho_pc.devtools.git",side_effect=local_git):
                url=work.push()
            self.assertIn(work.branch,url)
    def test_bad_source_and_bad_replacement_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);path=root/ALLOWED_FILES[0];path.parent.mkdir()
            path.write_text("def a():\n    return 1\n",encoding="utf-8")
            for forbidden in ("../escape.py",".github/workflows/ci.yml","kimho_pc/runtime.py"):
                with self.assertRaises(ValueError):read_source(root,forbidden)
            with self.assertRaises(SyntaxError):candidate(root,ALLOWED_FILES[0],2,2,"    return (")
            with self.assertRaises(ValueError):candidate(root,ALLOWED_FILES[0],1,3,"foo")
            relay=Mock(return_value={"choices":[{"message":{"content":"    return 2"}}]})
            output=propose(root,ALLOWED_FILES[0],2,2,"improve",1234,relay)
            self.assertEqual(output,"    return 2")
            self.assertIn("return 1",relay.call_args.args[0]["messages"][-1]["content"])
            self.assertNotIn("def a()",relay.call_args.args[0]["messages"][-1]["content"])
    def test_unapproved_remote_rejected(self):
        with patch("kimho_pc.devtools.git",return_value="https://evil.example/repo.git"):
            with self.assertRaises(ValueError):approved_origin(".")
    def test_generated_patch_never_executed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);path=root/ALLOWED_FILES[0];path.parent.mkdir();path.write_text("value=1\n")
            marker=root/"never"
            output=candidate(root,ALLOWED_FILES[0],1,1,f"from pathlib import Path\nPath({str(marker)!r}).touch()")
            self.assertFalse(marker.exists())
            self.assertIn("touch()",output.result)

if __name__=="__main__":unittest.main()
