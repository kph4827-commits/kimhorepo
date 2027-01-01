import difflib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from kimho_pc import align,team,outbox
from kimho_pc.devtools import git,BASE_REF,automatic_candidate
from kimho_pc.intent import quality_patch,LIVE_RULE
from kimho_pc.research import plan_for,pick_target

class ProjectMerge(unittest.TestCase):
    def test_adjacent_edits_and_alias(self):
        old="import math as m\ndef calc(x):\n    x = abs(x)\n    return m.floor(x)\n"
        new=old.replace("floor","ceil")
        live=old.replace("math as m","math as num").replace("m.floor","num.floor").replace("abs(x)","abs(x)+1")
        a,b=align.aliases(old,live,new)
        merged=team.combine(live,a,b)
        self.assertEqual(merged,live.replace("floor","ceil"))

    def test_legacy_reverse(self):
        old="".join(f"x={i}\n" for i in range(40))
        new=old.replace("x=1\n","x=22\ny=4\n").replace("x=32\n","")
        diff="".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile="a/f",tofile="b/f"))
        self.assertEqual(align.recover_base(new,diff),old)
        with self.assertRaises(ValueError):align.recover_base(new.replace("y=4","y=7"),diff)

    def test_relative_dependencies(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);git(root,"init","--object-format=sha256",".")
            p=root/"pkg";p.mkdir()
            (p/"a.py").write_text("from .b import f\n")
            (p/"b.py").write_text("def g():pass\n")
            git(root,"add",".")
            with self.assertRaisesRegex(team.Conflict,"pkg.b.f"):team.project_check(root)

    def test_already_applied_chat_rule(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=root/"kimho_pc/quality.py";p.parent.mkdir()
            p.write_text("def guidance(prompt,style):\n    text = ''\n    return text + "+repr(LIVE_RULE)+"\n",encoding="utf8")
            plan=plan_for("채팅 답변 품질 향상")
            result=quality_patch(root,pick_target(root,plan))
            p.write_text(result,encoding="utf8")
            self.assertIsNone(quality_patch(root,pick_target(root,plan)))

    def test_atomic_group(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);remote=root/"remote";remote.mkdir()
            git(remote,"init","--object-format=sha256","--bare",".")
            src=root/"src";src.mkdir();git(src,"init","--object-format=sha256",".")
            files=["kimho_pc/quality.py","video_engine/storyboard.py"]
            for f in files:
                path=src/f;path.parent.mkdir();path.write_bytes(b"def f(x):\n    return x\n")
            git(src,"add",".");team.commit_source(src,"base")
            base=git(src,"rev-parse","HEAD")
            git(src,"-c","protocol.file.allow=always","push",str(remote),"HEAD:"+BASE_REF)
            def route(repo,*args,**kw):
                if args[0] in {"ls-remote","fetch","push"}:
                    return git(repo,"-c","protocol.file.allow=always",*(str(remote) if a=="origin" else a for a in args),**kw)
                return git(repo,*args,**kw)
            with patch.object(team,"git",side_effect=route):
                rows=[]
                for f in files:
                    w=team.fresh(root)
                    edit=automatic_candidate(w.root,f,1,2,"def f(x):\n    return x+1")
                    rows.append(outbox.save(root,w,edit))
                patchfile=outbox.path_for(root,rows[1]["id"])/"change.patch"
                original=patchfile.read_bytes();patchfile.write_bytes(b"altered")
                with self.assertRaises(team.Conflict):team.send(root,rows)
                self.assertEqual(len(outbox.pending(root)),2)
                self.assertEqual(team.tip(w.root),base)
                patchfile.write_bytes(original)
                sha,changed=team.send(root,rows)
                self.assertTrue(changed)
                self.assertEqual(git(remote,"rev-parse",sha+"^"),base)
                self.assertEqual(set(git(remote,"diff","--name-only",base,sha).splitlines()),set(files))
                self.assertEqual(team.tip(w.root),sha)
                self.assertEqual(outbox.pending(root),[])
