import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock,patch
from kimho_pc.research import DOCS,MAX_HTML,Source,Research,read_document,prompt_reference,plan_for,classify
from kimho_pc.chat_development import make_draft
from kimho_pc.devtools import Workspace,automatic_candidate
from kimho_pc.github_sync import ci_status

class IntegratedTests(unittest.TestCase):
    def test_document_body_bounded_and_allowlisted(self):
        url=DOCS["video_engine/quality_gate.py"]
        def opener(req,timeout):
            self.assertEqual(req.full_url,url)
            self.assertNotIn("Authorization",req.headers)
            return io.BytesIO(b"<nav><p>nav irrelevant navigation content not useful at all</p></nav><p>Arithmetic mean uses the sum of inputs divided by the count of inputs.</p><script>evil()</script><pre>dangerous()</pre>")
        row=read_document(url,opener)
        self.assertIn("Arithmetic mean",row.excerpt)
        self.assertNotIn("irrelevant",row.excerpt)
        self.assertNotIn("evil",row.excerpt)
        self.assertNotIn("dangerous",row.excerpt)
        with self.assertRaises(ValueError):read_document("https://evil.example/",opener)
        with self.assertRaises(ValueError):read_document(url,lambda *_:io.BytesIO(b"x"*(MAX_HTML+1)))
        rows=Research((Source("listing","description","https://github.com/a/b","GitHub"),row))
        self.assertTrue(prompt_reference(rows).startswith("[공식 기술 문서"))

    def test_retry_contract_and_no_writes(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);path=root/"video_engine/camera.py";path.parent.mkdir()
            original="def camera_view(image):\n    return image\n"
            path.write_text(original,encoding="utf-8")
            ws=Workspace(root,"kimho-pc-improve/20270101-12345678","1"*64)
            found=Research((Source("docs","details",DOCS["video_engine/camera.py"],"공식 기술 문서"),))
            def reply(code):return {"choices":[{"message":{"content":code}}]}
            relay=Mock(side_effect=[reply("def camera_view(image, new):\n    return new"),reply("def camera_view(image):\n    if image is None:\n        raise ValueError('image')\n    return image")])
            search=Mock(return_value=found);progress=Mock()
            draft=make_draft(root,plan_for("카메라"),"입력 검증",1234,relay,search=search,prepare=lambda _:ws,progress=progress)
            self.assertTrue(draft.valid,draft.error);self.assertEqual(draft.attempts,2)
            self.assertIn("Previous draft failed validation",relay.call_args.args[0]["messages"][-1]["content"])
            self.assertEqual(search.call_args.kwargs["document"],DOCS["video_engine/camera.py"])
            self.assertEqual(path.read_text(),original);self.assertIsNone(ws.committed)
            self.assertEqual(progress.call_count,4)
            for code in ("def camera_view(image):\n    return image  # comment", "def camera_view(image):\n    return image\nextra=1", "def other(image):\n    return image"):
                with self.assertRaises(ValueError):automatic_candidate(root,"video_engine/camera.py",1,2,code)

    def test_github_status_exact_commit_and_no_false_success(self):
        sha="a"*64
        rows={"workflow_runs":[{"id":123,"head_sha":sha,"event":"push","name":"PC build","status":"completed","conclusion":"failure"},{"id":456,"head_sha":"b"*64,"event":"push","name":"wrong","status":"completed","conclusion":"success"}]}
        def opener(req,timeout):
            self.assertIn("head_sha="+sha,req.full_url);self.assertIn("event=push",req.full_url)
            return io.BytesIO(json.dumps(rows).encode())
        result=ci_status(sha,opener)
        self.assertIn("failure",result);self.assertIn("/actions/runs/123",result);self.assertNotIn("456",result)
        with self.assertRaises(ValueError):ci_status("a?x=1",opener)
        self.assertIn("통과로 간주하지",ci_status(sha,lambda *_:io.BytesIO(b'{"workflow_runs":[]}')))
        self.assertEqual(classify("/github 연결")[0],"github_connect");self.assertEqual(classify("/github 상태")[0],"github_status")

    def test_dry_run_branch_only(self):
        work=Workspace(Path("."),"kimho-pc-improve/20270101-12345678","a"*64)
        with patch.object(work,"clean") as clean,patch("kimho_pc.devtools.git",return_value="") as git:
            self.assertIn("원격 변경 없음",work.check_connection())
            clean.assert_called_once()
            args=git.call_args.args
            self.assertIn("--dry-run",args);self.assertNotIn("--force",args);self.assertEqual(args[-1],"HEAD:refs/heads/"+work.branch)
            self.assertIsNone(work.committed)

if __name__=="__main__":unittest.main()
