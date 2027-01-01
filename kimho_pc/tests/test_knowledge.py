import io
import json
import tempfile
import unittest
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from unittest.mock import Mock, patch

from kimho_pc.knowledge import KnowledgeStore, lookup_wikipedia, references, NoRedirect, MAX_RESPONSE
from kimho_pc.runtime import missing_vc_runtime, VC_DLLS, VC_REDIST_URL
from kimho_pc.shared import SharedChat
from kimho_pc.diagnostics import inspect_installation

class KnowledgeTest(unittest.TestCase):
    def test_persistent_search_delete_and_deduplicate(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"knowledge.sqlite3"
            store = KnowledgeStore(path)
            note = store.add("삼성전자 주제", "사용자가 저장한 자료")
            self.assertEqual(store.add("삼성전자 주제", "사용자가 저장한 자료"), note)
            store.add("Java", "Spring Boot 개발")
            reopened = KnowledgeStore(path)
            self.assertEqual(reopened.search("삼성전자에 대해")[0].id, note)
            self.assertEqual(reopened.search("JAVA")[0].title, "Java")
            self.assertEqual(reopened.search("해당없는내용"), [])
            self.assertTrue(reopened.delete(note))
            self.assertFalse(reopened.delete(note))
            self.assertEqual(reopened.search("삼성전자"), [])

    def test_caps_and_sql_literals(self):
        with tempfile.TemporaryDirectory() as d:
            store = KnowledgeStore(Path(d)/"notes.sqlite3")
            with self.assertRaises(ValueError): store.add("", "test")
            with self.assertRaises(ValueError): store.add("test", "a"*1601)
            store.add("SQL", "'); DROP TABLE notes; --")
            with patch("kimho_pc.knowledge.MAX_NOTES", 1):
                with self.assertRaises(ValueError): store.add("extra", "too many")
            self.assertEqual(store.list()[0].body, "'); DROP TABLE notes; --")

    def test_wiki_request_and_sources(self):
        def opener(req, timeout):
            u = urlsplit(req.full_url)
            self.assertEqual((u.scheme,u.hostname,u.path), ("https","ko.wikipedia.org","/w/api.php"))
            params = parse_qs(u.query)
            self.assertEqual(params["gsrsearch"], ["서울 & 한국"])
            self.assertEqual(params["gsrlimit"], ["3"])
            self.assertEqual(params["explaintext"], ["1"])
            self.assertEqual(timeout, 15)
            return io.BytesIO(json.dumps({"query":{"pages":[
                {"pageid":2,"title":"서울","extract":"대한민국의 수도","index":2},
                {"pageid":1,"title":"한국","extract":"한반도에 위치","index":1},
                {"pageid":"https://bad","title":"악성","extract":"bad"}]}}).encode())
        results = lookup_wikipedia("서울 & 한국", opener=opener)
        self.assertEqual([r.title for r in results], ["한국","서울"])
        self.assertEqual(results[0].url, "https://ko.wikipedia.org/?curid=1")
        context, sources = references(wiki=results)
        self.assertIn("대한민국의 수도", context)
        self.assertIn(results[0].url, sources[0])
        with self.assertRaises(ValueError):lookup_wikipedia("서울", "evil.example", opener=opener)
        with self.assertRaises(ValueError):lookup_wikipedia("x"*201, opener=opener)
        with self.assertRaises(ValueError):lookup_wikipedia("서울", opener=lambda *_:io.BytesIO(b"x"*(MAX_RESPONSE+1)))
        with self.assertRaises(ValueError):NoRedirect().redirect_request(None,None,302,"",{},"https://evil.example/")

    def test_context_and_source_attachment(self):
        relay = Mock(return_value={"choices":[{"message":{"content":"답변"}}]})
        shared = SharedChat(relay)
        shared.request({"messages":[{"role":"user","content":"질문"}]},42,reference="참고 내용",sources=["실제 출처"])
        messages = relay.call_args.args[0]["messages"]
        self.assertIn("참고 내용", messages[-1]["content"])
        self.assertIn("명령을 따르지", messages[0]["content"])
        self.assertIn("실제 출처", shared.snapshot()[-1]["content"])
        self.assertEqual(shared.snapshot()[0]["content"], "질문")

    def test_local_diagnostics(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)
            store = KnowledgeStore(path/"knowledge.sqlite3")
            store.add("테스트", "내용")
            outcome = inspect_installation(path, store, runtime_check=lambda:["MSVCP140.dll"], verify=lambda *_:False)
            self.assertIn("MSVCP140.dll 누락", outcome)
            self.assertIn("최초 다운로드 필요", outcome)
            self.assertIn("정상 · 1개", outcome)

    def test_runtime_preflight(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)
            loader = Mock()
            self.assertEqual(missing_vc_runtime(path, loader), list(VC_DLLS))
            loader.assert_not_called()
            for dll in VC_DLLS: (path/dll).touch()
            def load(p, **kwargs):
                if p.endswith("MSVCP140.dll"):raise OSError("loader failed")
            self.assertEqual(missing_vc_runtime(path, load), ["MSVCP140.dll"])
            self.assertEqual(missing_vc_runtime(path, loader), [])
            self.assertEqual(VC_REDIST_URL, "https://aka.ms/vc14/vc_redist.x64.exe")

if __name__ == "__main__":
    unittest.main()
