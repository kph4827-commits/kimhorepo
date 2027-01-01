from tempfile import TemporaryDirectory
from pathlib import Path
import unittest
from kimho_pc import areas,team,intent
from kimho_pc.research import plan_for,pick_target
from kimho_pc.devtools import ALLOWED_FILES,git
from kimho_pc.web_app import BrowserApp,RequestError

class AreaTests(unittest.TestCase):
    def test_functions(self):
        for name in areas.TARGETS:
            with self.subTest(name=name):
                self.assertIn(name,ALLOWED_FILES)
                plan=plan_for(name+" 오류 처리 개선")
                self.assertEqual(pick_target(Path(__file__).resolve().parents[2],plan)[0],name)
        with self.assertRaises(ValueError):plan_for("scripts/../secret.py 오류 개선")
    def test_chat(self):
        for word,folder in zip(("예제","Android","endgine","scripts"),areas.SECTIONS):
            kind,goal=intent.command(word+" 개선해줘","chat",[])
            self.assertEqual(kind,"develop")
            self.assertTrue(plan_for(goal).relative.startswith(folder+"/"))
    def test_catalog(self):
        with TemporaryDirectory() as d:
            p=Path(d);git(p,"init","--object-format=sha256",".")
            for rel in areas.TARGETS:
                f=p/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_text("test")
            git(p,"add",".");git(p,"-c","user.name=Test","-c","user.email=t@example.invalid","commit","-m","shared")
            info=team.describe(p,git(p,"rev-parse","HEAD"))
            self.assertEqual(len(info["available"]),13)
            self.assertEqual(info["history"][0][65:],"shared")
    def test_no_personal_store(self):
        with TemporaryDirectory() as d:
            p=Path(d)/"knowledge.sqlite3";p.write_bytes(b"old")
            app=BrowserApp(d)
            try:
                self.assertNotIn("notes",app.state())
                for action in ("note","note_delete"):
                    with self.assertRaises(RequestError):app.action(dict(action=action,id=1))
                app.action(dict(action="watch-source",enabled=True))
                self.assertTrue(app.state()["watch"]);self.assertFalse(app.state()["auto_sync"])
                self.assertEqual(p.read_bytes(),b"old")
            finally:app.close()
