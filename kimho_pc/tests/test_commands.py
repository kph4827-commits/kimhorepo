from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch,Mock
import unittest
from kimho_pc.intent import command,CHAT,DEFAULT,LIVE_RULE
from kimho_pc.web_app import BrowserApp
from kimho_pc.devtools import Workspace

class CommandTests(unittest.TestCase):
    def test_quoted_cases(self):
        for mode in ("auto","chat"):
            self.assertEqual(command("채팅 기능개선좀 해줘",mode,[]),("develop",CHAT))
            for prompt in ("실행해줘 아무렇게나 최신기능 및 기타등등해서 마음대로 해봐","기능개선 예약 및 계획 추가 및 즉시 실행","한번더 기능개선 진행"):
                self.assertEqual(command(prompt,mode,[]),("develop",DEFAULT))
            for prompt in ("기능개선 가능한가요?","채팅 기능개선 하지마","실행해줘","기능 개선 방법을 알려줘","실행하지 말고 설명해줘"):
                self.assertEqual(command(prompt,mode,[])[0],"chat")
            self.assertEqual(command("실행해줘",mode,[dict(role="user",content="채팅 기능개선좀 해줘"),dict(role="assistant",content="네")]),("develop",CHAT))
    def test_exact_chat_without_model(self):
        with TemporaryDirectory() as d:
            root=Path(d);key="20270101-abc12345"
            work=root/"dev-worktrees"/key;work.mkdir(parents=True);(work/"kimho_pc").mkdir()
            p=work/"kimho_pc/quality.py";original=b"def guidance(prompt,style):\n    text = str(prompt) + style\n    return text\n"
            p.write_bytes(original);ws=Workspace(work,"kimho-pc-improve/"+key,"1"*64)
            app=BrowserApp(root);app.action(dict(action='auto-develop',enabled=False))
            with patch("kimho_pc.outbox.prepare",return_value=ws),patch.object(app,"ensure_runtime",side_effect=AssertionError("unexpected model")):
                app.action(dict(action="chat",mode="chat",prompt="채팅 기능개선좀 해줘",offline=True))
                app.worker.join(6)
            self.assertIn("quality.py",app.preview["file"])
            self.assertIn(LIVE_RULE,app.preview["diff"])
            self.assertIn("수정안 1건",app.shared.snapshot()[-1]["content"])
            app.action(dict(action="direct-answers",enabled=True));app.close()
            app=BrowserApp(root)
            self.assertTrue(app.state()["direct_answers"])
            self.assertTrue(app.preview)
            relay=Mock(return_value={"choices":[{"message":{"content":"정상 답변"}}]})
            app.shared._relay=relay;app.shared.request(dict(messages=[dict(role="user",content="질문")]),1234)
            self.assertIn(LIVE_RULE,relay.call_args.args[0]["messages"][0]["content"])
            app.action(dict(action="direct-answers",enabled=False))
            self.assertFalse((root/"direct-answers.enabled").exists())
            self.assertEqual(p.read_bytes(),original)
            app.close()
