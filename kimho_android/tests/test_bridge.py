import base64, json, tempfile, threading, time, unittest, urllib.request, urllib.error, uuid
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"bridge"))
from server import DeviceAuth, RenderQueue, Gateway, canonical
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import hashes, serialization

class BridgeTest(unittest.TestCase):
    def setUp(self):
        self.private=ec.generate_private_key(ec.SECP256R1())
        key=self.private.public_key().public_bytes(serialization.Encoding.DER,serialization.PublicFormat.SubjectPublicKeyInfo)
        self.auth=DeviceAuth(base64.b64encode(key).decode())
        self.tmp=tempfile.TemporaryDirectory()
        def render(path, seconds):
            path.write_bytes(b"\x00\x00\x00\x18ftypisom"+b"x"*40)
            return seconds*24
        self.queue=RenderQueue(Path(self.tmp.name),render)
        self.server=Gateway(("127.0.0.1",0),self.auth,self.queue,8080,lambda data,port:{"choices":[{"message":{"content":"test reply"}}]})
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        self.url="http://127.0.0.1:"+str(self.server.server_port)
    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.thread.join();self.queue.close();self.tmp.cleanup()
    def headers(self,method,path,body=b"",stamp=None,key=None):
        stamp=str(int(time.time()) if stamp is None else stamp);nonce=str(uuid.uuid4())
        sig=(key or self.private).sign(canonical(method,path,stamp,nonce,body),ec.ECDSA(hashes.SHA256()))
        return {"X-Kimho-Time":stamp,"X-Kimho-Nonce":nonce,"X-Kimho-Signature":base64.b64encode(sig).decode(),"Content-Type":"application/json"}
    def request(self,method,path,body=b"",headers=None):
        h=self.headers(method,path,body) if headers is None else headers
        try:
            with urllib.request.urlopen(urllib.request.Request(self.url+path,data=body if method=="POST" else None,method=method,headers=h),timeout=4) as r:return r.status,r.read()
        except urllib.error.HTTPError as e:return e.code,e.read()
    def test_paired_device(self):
        self.assertEqual(200,self.request("GET","/v1/status")[0])
    def test_missing_auth(self):
        self.assertEqual(401,self.request("GET","/v1/status",headers={})[0])
    def test_other_device(self):
        h=self.headers("GET","/v1/status",key=ec.generate_private_key(ec.SECP256R1()))
        self.assertEqual(401,self.request("GET","/v1/status",headers=h)[0])
    def test_replay(self):
        h=self.headers("GET","/v1/status")
        self.assertEqual(200,self.request("GET","/v1/status",headers=h)[0])
        self.assertEqual(401,self.request("GET","/v1/status",headers=h)[0])
    def test_expired(self):
        h=self.headers("GET","/v1/status",stamp=int(time.time())-80)
        self.assertEqual(401,self.request("GET","/v1/status",headers=h)[0])
    def test_tampering(self):
        h=self.headers("POST","/v1/render",b'{"seconds":2}')
        self.assertEqual(401,self.request("POST","/v1/render",b'{"seconds":8}',h)[0])
    def test_render(self):
        status,body=self.request("POST","/v1/render",b'{"seconds":2}');self.assertEqual(202,status)
        ident=json.loads(body)["id"]
        for _ in range(30):
            _,raw=self.request("GET","/v1/render/"+ident)
            if json.loads(raw)["state"]=="done":break
            time.sleep(.03)
        status,video=self.request("GET","/v1/video/"+ident);self.assertEqual(200,status);self.assertEqual(b"ftyp",video[4:8])
    def test_invalid_duration(self):
        self.assertEqual(400,self.request("POST","/v1/render",b'{"seconds":60}')[0])
    def test_chat(self):
        s,b=self.request("POST","/v1/chat",b'{"messages":[{"role":"user","content":"hello"}]}')
        self.assertEqual(200,s);self.assertEqual("test reply",json.loads(b)["choices"][0]["message"]["content"])
    def test_unknown_route(self):self.assertEqual(404,self.request("GET","/v1/unknown")[0])
    def test_traversal(self):self.assertEqual(404,self.request("GET","/v1/video/..%2Fsecret")[0])

if __name__=="__main__":unittest.main()
