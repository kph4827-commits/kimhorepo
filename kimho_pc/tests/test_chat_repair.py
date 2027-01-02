import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock,patch
from kimho_pc.inference import local_chat, ChatError,answer_text
from kimho_pc.shared import SharedChat
from kimho_pc.runtime import stage_crt, CRT_REQUIRED
from kimho_pc.research import plan_for,classify

class ChatRepairTests(unittest.TestCase):
    def test_real_request_shape_loopback_and_korean_answer(self):
        def open_(req,timeout):
            self.assertEqual(req.full_url,"http://127.0.0.1:1234/v1/chat/completions")
            payload=json.loads(req.data)
            self.assertFalse(payload["chat_template_kwargs"]["enable_thinking"])
            self.assertEqual(payload["messages"][0]["content"],"안녕")
            return io.BytesIO(json.dumps({"choices":[{"message":{"content":"안녕하세요!"}}]}).encode())
        result=local_chat({"messages":[{"role":"user","content":"안녕"}]},1234,opener=open_)
        self.assertEqual(result["choices"][0]["message"]["content"],"안녕하세요!")
    def test_empty_response_retries_once_fresh_context(self):
        relay=Mock(side_effect=[ChatError("empty"), {"choices":[{"message":{"content":"안녕하세요"}}]}])
        chat=SharedChat(relay)
        chat.request({"messages":[{"role":"user","content":"안녕"}]},1234)
        self.assertEqual(relay.call_count,2)
        self.assertEqual(len(chat.snapshot()),2)
        with self.assertRaises(ChatError):answer_text("<think>unfinished")
        self.assertEqual(answer_text("hidden</think>한국어 답변"),"한국어 답변")
    def test_verified_app_local_crt_only(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);bundle=root/"bundle";bundle.mkdir();engine=root/"engine";engine.mkdir()
            manifest={}
            for name in CRT_REQUIRED:
                content=("fixture "+name).encode();(bundle/name).write_bytes(content);manifest[name]=hashlib.sha256(content).hexdigest()
            (bundle/"manifest.json").write_text(json.dumps(manifest))
            self.assertTrue(stage_crt(engine,bundle))
            self.assertTrue(all((engine/name).is_file() for name in CRT_REQUIRED))
            (bundle/"msvcp140.dll").write_bytes(b"tampered")
            with self.assertRaises(RuntimeError):stage_crt(engine,bundle)
    def test_repair_targets_and_natural_web_command(self):
        self.assertEqual(plan_for("채팅 기능 개선").relative,"kimho_pc/inference.py")
        self.assertEqual(plan_for("웹브라우징 기능개선").relative,"kimho_pc/research.py")
        self.assertEqual(plan_for("GitHub 연결 개선").relative,"kimho_pc/github_sync.py")
        self.assertEqual(classify("웹에서 파이썬 찾아줘"),("web","파이썬"))

if __name__=="__main__":unittest.main()

class BoundedQuality(unittest.TestCase):
    def test_repeat_twice_yields_honest_recovery(self):
        relay=Mock(return_value={"choices":[{"message":{"content":"네, 기능 개선할 수 있습니다."}}]})
        chat=SharedChat(relay)
        chat.request({"messages":[{"role":"user","content":"채팅 개선 설명"}]},1234)
        self.assertEqual(relay.call_count,2)
        self.assertIn("아직 새 수정안을 실행하지 않았습니다",chat.snapshot()[-1]["content"])
    def test_model_timeout_uses_active_profile(self):
        from kimho_pc.web_app import BrowserApp
        with tempfile.TemporaryDirectory() as d:
            app=BrowserApp(d)
            try:
                app.profile="max";app.runtime.active_profile="fast"
                with patch("kimho_pc.web_app.local_chat") as chat:
                    app.model_chat({},1234)
                    self.assertEqual(chat.call_args.kwargs["timeout"],300)
                    app.runtime.active_profile="max"
                    app.model_chat({},1234)
                    self.assertEqual(chat.call_args.kwargs["timeout"],900)
            finally:app.close()
