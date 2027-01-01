import io
import json
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest.mock import Mock, patch
from kimho_pc.web_app import BrowserApp,LocalServer,RequestError
from kimho_pc.shared import SharedChat
from kimho_pc.research import Research,Source

class DummyRuntime:
    def __init__(self,root):
        self.root=Path(root);self.port=None
    def is_alive(self):return self.port is not None
    def start(self,progress,*,offline=False):
        progress("AI 모델",1,1);self.port=1234;return self.port
    def stop(self):self.port=None

class WebTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();root=Path(self.tmp.name)
        self.runtime=DummyRuntime(root/"models")
        self.relay=Mock(return_value={"choices":[{"message":{"content":"안녕하세요. 로컬 테스트 답변입니다."}}]})
        self.app=BrowserApp(root,runtime=self.runtime,shared=SharedChat(self.relay))
        self.server=LocalServer(self.app)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.thread.join();self.app.close();self.tmp.cleanup()
    def request(self,path,body=None,auth=True,origin=None,host=None):
        headers={}
        if auth:headers["Authorization"]="Bearer "+self.server.token
        if origin:headers["Origin"]=origin
        if body is not None:
            headers.update({"Content-Type":"application/json","Origin":origin or self.server.origin})
        if host:headers["Host"]=host
        req=urllib.request.Request(self.server.origin+path,data=json.dumps(body).encode() if body is not None else None,headers=headers)
        try:
            with urllib.request.urlopen(req,timeout=5) as response:return response.status,response.read()
        except urllib.error.HTTPError as exc:return exc.code,exc.read()
    def wait_done(self):
        until=time.monotonic()+5
        while self.app.busy and time.monotonic()<until:time.sleep(.02)
        self.assertFalse(self.app.busy)
    def test_local_check_and_private_backup(self):
        import zipfile
        root=self.app.root
        with patch("kimho_pc.outbox.git_exe",return_value=None):
            self.assertEqual(self.request("/api/action",{"action":"local-check"})[0],200)
            self.wait_done()
            self.assertIn("로컬 저장 가능",self.app.github)
            self.assertIn("미설치",self.app.github)
        ident="20270101-12345678";folder=root/"outbox"/ident
        (folder/"kimho_pc").mkdir(parents=True)
        (folder/"kimho_pc/quality.py").write_text("example")
        (folder/"private.txt").write_text("secret")
        (folder/"record.json").write_text(json.dumps(dict(id=ident,file="kimho_pc/quality.py",diff="diff",state="patch",base="a"*64)))
        url="/api/backup/"+ident
        self.assertEqual(self.request(url,auth=False)[0],403)
        self.assertEqual(self.request(url,origin="https://attacker.invalid")[0],403)
        code,raw=self.request(url)
        self.assertEqual(code,200)
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            self.assertEqual(set(z.namelist()),{"base.json","change.patch","kimho_pc/quality.py"})
            self.assertEqual(z.read("change.patch"),b"diff")
        self.assertEqual(self.request("/api/backup/../private.txt")[0],404)

    def test_local_auth_origin_host_and_assets(self):
        self.assertEqual(self.server.server_address[0],"127.0.0.1")
        self.assertEqual(self.request("/",auth=False)[0],200)
        self.assertEqual(self.request("/api/state",auth=False)[0],403)
        self.assertEqual(self.request("/api/state",host="attacker.invalid")[0],403)
        self.assertEqual(self.request("/api/action",{"action":"new"},origin="https://attacker.invalid")[0],403)
        self.assertEqual(self.request("/api/action",{"action":"new"},auth=False)[0],403)
        self.assertNotIn(self.server.token.encode(),self.request("/",auth=False)[1])
    def test_first_send_consent_actual_history_and_save(self):
        self.assertEqual(self.request("/api/action",{"action":"chat","prompt":"안녕","mode":"chat"})[0],409)
        self.assertFalse(self.runtime.is_alive())
        self.assertEqual(self.request("/api/action",{"action":"chat","prompt":"안녕","mode":"chat","download":True})[0],200)
        self.wait_done()
        code,raw=self.request("/api/state")
        s=json.loads(raw);self.assertTrue(s["engine"]);self.assertEqual(s["history"][0]["content"],"안녕")
        self.assertIn("안녕하세요",s["history"][1]["content"])
        self.assertEqual(self.request("/api/action",{"action":"save"})[0],200)
        self.assertEqual(len(self.app.state()["saved"]),1)
    def test_research_requires_approval_and_no_unapproved_commit(self):
        body={"action":"chat","mode":"web","prompt":"공개 검색"}
        self.assertEqual(self.request("/api/action",body)[0],409)
        src=Source("Fixture","Fixture excerpt","https://github.com/a/b","GitHub","MIT")
        with patch("kimho_pc.web_app.research",return_value=Research((src,))) as search:
            self.assertEqual(self.request("/api/action",{**body,"consent":True})[0],200)
            self.wait_done();search.assert_called_once_with("공개 검색",technical=True)
        self.assertEqual(self.app.state()["sources"][0]["url"],src.url)
        self.assertEqual(self.request("/api/action",{"action":"publish","approval":"wrong","confirmed":True})[0],409)
        self.assertEqual(self.request("/api/action",{"action":"publish","approval":"wrong"})[0],400)

if __name__=="__main__":unittest.main()
