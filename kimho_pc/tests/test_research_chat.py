import base64
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
from urllib.parse import urlsplit,parse_qs
from kimho_pc.research import (Source,Research,github_search,read_readme,research,source_text,
                               classify,plan_for,pick_target,prompt_reference,MAX_JSON)
from kimho_pc.chat_development import make_draft,report
from kimho_pc.devtools import Workspace

def item(name="owner/example",license="MIT",private=False):
    return {"full_name":name,"html_url":"https://github.com/"+name,"license":{"spdx_id":license},
            "description":"A public test library","private":private,"archived":False}

class ResearchChatTests(unittest.TestCase):
    def test_github_search_approved_host_license_and_query(self):
        bad=item("owner/evil");bad["html_url"]="https://evil.example/"
        data={"items":[item(),item("owner/private",private=True),bad]}
        def opener(req,timeout):
            url=urlsplit(req.full_url);self.assertEqual(url.netloc,"api.github.com");self.assertEqual(url.scheme,"https")
            self.assertIn("license:mit",parse_qs(url.query)["q"][0])
            self.assertNotIn("Authorization",req.headers)
            return io.BytesIO(json.dumps(data).encode())
        rows=github_search("video quality",opener)
        self.assertEqual(len(rows),1);self.assertEqual(rows[0].license,"MIT")
        self.assertEqual(rows[0].url,"https://github.com/owner/example")
        self.assertEqual(github_search("x",lambda *_:io.BytesIO(json.dumps({"items":[item("owner/unlicensed","NOASSERTION")]}).encode())),[])
        with self.assertRaises(ValueError):github_search("x",lambda *_:io.BytesIO(b"x"*(MAX_JSON+1)))
    def test_readme_only_bounded_metadata(self):
        source=Source("owner/example","description","https://github.com/owner/example","GitHub","MIT")
        content=base64.b64encode(b"Useful documentation.\n```python\nsecret_code()\n```\n").decode()
        row=read_readme(source,lambda *_:io.BytesIO(json.dumps({"encoding":"base64","content":content}).encode()))
        self.assertIn("Useful documentation",row.excerpt);self.assertNotIn("secret_code",row.excerpt)
        self.assertEqual(row.url,source.url+"#readme")
        with self.assertRaises(ValueError):read_readme(Source("../bad","x","https://evil.example","GitHub","MIT"))
    def test_command_routing_and_no_question_trigger(self):
        self.assertEqual(classify("웹검색: 영상 처리"),("web","영상 처리"))
        self.assertEqual(classify("영상 품질 기능개선해줘")[0],"develop")
        self.assertEqual(classify("기능개선: 카메라 안정화")[0],"develop")
        self.assertEqual(classify("기능개선할수있도록했지?")[0],"chat")
        self.assertEqual(plan_for("카메라 안정화").relative,"video_engine/camera.py")
        self.assertEqual(plan_for("채팅 기능").relative,"kimho_pc/conversations.py")
        with self.assertRaises(ValueError):plan_for("모호한 요청")
    def test_partial_and_no_results(self):
        source=Source("owner/example","desc","https://github.com/owner/example","GitHub","MIT")
        def error(*_):raise OSError("unavailable")
        result=research("video",technical=True,wiki=error,github=lambda _: [source],readme=error)
        self.assertEqual(len(result.sources),1);self.assertEqual(len(result.errors),2)
        self.assertIn(source.url,source_text(result))
        self.assertIn(source.url,prompt_reference(result))
        prepare=Mock()
        draft=make_draft(".",plan_for("카메라"),"개선",1234,Mock(),search=lambda *_,**__:Research((),("fail",)),prepare=prepare)
        self.assertFalse(draft.valid);prepare.assert_not_called()
    def test_full_research_to_candidate_never_auto_applies(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);path=root/"video_engine/camera.py";path.parent.mkdir()
            original="def camera_view(image):\n    return image\n"
            path.write_bytes(original.encode())
            workspace=Workspace(root,"kimho-pc-improve/20270101-aaaaaaaa","a"*64)
            src=Source("owner/sample","Improve validation","https://github.com/owner/sample","GitHub","MIT")
            outcome=Research((src,))
            relay=Mock(return_value={"choices":[{"message":{"content":"def camera_view(image):\n    if image is None:\n        raise ValueError('image required')\n    return image"}}]})
            draft=make_draft(root,plan_for("카메라 검증"),"카메라 입력 검증",1234,relay,
                             search=lambda *_,**__:outcome,prepare=lambda _:workspace)
            self.assertTrue(draft.valid,draft.error)
            self.assertEqual(path.read_text(),original)
            self.assertIsNone(workspace.committed)
            self.assertIn(src.url,report(draft))
            self.assertIn("Untrusted public research",relay.call_args.args[0]["messages"][-1]["content"])
            broken=make_draft(root,plan_for("카메라 검증"),"검증",1234,
                              Mock(return_value={"choices":[{"message":{"content":"def ("}}]}),search=lambda *_,**__:outcome,prepare=lambda _:workspace)
            self.assertFalse(broken.valid);self.assertEqual(path.read_text(),original)
            self.assertIn("자동 커밋·푸시",report(broken))

if __name__=="__main__":unittest.main()
