import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from kimho_pc import intent
from kimho_pc.quality import goals_for
from kimho_pc.web_app import BrowserApp
from kimho_pc.research import pick_target

class Recognition(unittest.TestCase):
    def test_list(self):
        text="""1.자동적으로 푸쉬시 병합오류가안나게 전체를 수정해서라도 하는부분
2.채팅 인식 및 AI엔진 가동률을 최대치로올려줘
3.푸쉬할때 GITHUB 에있는소스가안맞으면 전체를 수정해서 마출수있도록
4.그리고 전반적으로 간소화 및 기능개선 적용
5.채팅인식기능 고도화"""
        kind,value=intent.command(text,"auto",[])
        self.assertEqual(kind,"develop")
        targets=[pick_target(Path(__file__).resolve().parents[2],p)[0] for _,p in goals_for(value)]
        self.assertEqual(targets.count("kimho_pc/merge_text.py"),1)
        self.assertIn("kimho_pc/phrasing.py",targets)
        self.assertIn("kimho_pc/web_app.py",targets)

    def test_preview(self):
        with TemporaryDirectory() as d:
            app=BrowserApp(d)
            try:
                with patch.object(app.runtime,"start") as boot,patch("kimho_pc.web_app.make_draft") as draft:
                    app.action(dict(action="chat",prompt="/인식 1.쳇팅 인식 개선 2.AI 엔진 가동률 올려줘"))
                    app.worker.join(5)
                    reply=app.shared.snapshot()[-1]["content"]
                    self.assertIn("phrasing.py",reply)
                    self.assertIn("web_app.py",reply)
                    boot.assert_not_called();draft.assert_not_called()
            finally:app.close()

    def test_followup(self):
        history=[]
        for s in ("체팅 인식 기능 고도화 해쥐","한번 더","계속 진행해줘"):
            kind,goal=intent.command(s,"chat",history)
            self.assertEqual(kind,"develop")
            self.assertIn("채팅 인식",goal)
            history.extend([dict(role="user",content=s),dict(role="assistant",content="완료")])
        history.extend([dict(role="user",content="날씨는?"),dict(role="assistant",content="모릅니다")])
        self.assertEqual(intent.command("계속","auto",history)[0],"chat")

    def test_refusals_and_questions(self):
        for s in ["1.채팅 개선 2.푸쉬 중단","채팅 인식 개선 가능해?","엔진 가동률 올리는 방법","채팅인식 개선은 하지마","1. 채팅 개선 2. 점심 메뉴","0.10.1은 뭐야?"]:
            self.assertEqual(intent.command(s,"auto",[])[0],"chat",s)
