import base64, hashlib, json, ssl, tempfile, threading, time, unittest, urllib.request, urllib.error, uuid, zipfile
from pathlib import Path
from cryptography import x509
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import ec
from kimho_pc.runtime import allowed, valid, extract_engine, public_tls_context, missing_issuer, open_download
from unittest.mock import patch, Mock
from kimho_pc.shared import SharedChat, PairingBridge, issue_certificate, private_ipv4
from kimho_android.bridge.server import DeviceAuth, Gateway, RenderQueue, canonical

class CompanionTest(unittest.TestCase):
    def test_sync(self):
        captured=[]
        def relay(body,port):
            captured.append(body["messages"])
            return {"choices":[{"message":{"content":"<think>ignored</think> 한국어 응답"}}]}
        shared=SharedChat(relay)
        shared.request({"messages":[{"role":"user","content":"휴대폰 이전 비밀"},{"role":"user","content":"PC에서 질문"}]},8000)
        shared.request({"messages":[{"role":"user","content":"S24에서 질문"}]},8000)
        self.assertEqual(len(shared.snapshot()),4)
        self.assertNotIn("휴대폰 이전 비밀",str(captured))
        self.assertIn("PC에서 질문",str(captured[-1]))
        self.assertEqual(shared.snapshot()[-1]["content"],"한국어 응답")
        shared.clear();self.assertEqual(shared.snapshot(),[])
    def test_cert(self):
        with tempfile.TemporaryDirectory() as d:
            cert,_,pin=issue_certificate(d,"127.0.0.1")
            parsed=x509.load_pem_x509_certificate(cert.read_bytes())
            self.assertEqual(parsed.fingerprint(hashes.SHA256()).hex(),pin)
            self.assertEqual(issue_certificate(d,"127.0.0.1")[2],pin)
            self.assertNotEqual(issue_certificate(d,"192.168.1.10")[2],pin)
        with self.assertRaises(ValueError):private_ipv4("8.8.8.8")
    def test_certificate_private_key_permissions_and_symlink_rejection(self):
        import os,stat
        with tempfile.TemporaryDirectory() as d:
            cert,key,pin=issue_certificate(d,"127.0.0.1")
            if os.name=="posix":
                self.assertEqual(stat.S_IMODE(key.stat().st_mode),0o600)
                key.chmod(0o644)
                self.assertEqual(issue_certificate(d,"127.0.0.1")[2],pin)
                self.assertEqual(stat.S_IMODE(key.stat().st_mode),0o600)
                target=Path(d)/"other.key";target.write_bytes(b"keep unchanged")
                key.unlink();key.symlink_to(target)
                with self.assertRaisesRegex(ValueError,"symlinks"):issue_certificate(d,"127.0.0.1")
                self.assertEqual(target.read_bytes(),b"keep unchanged")

    def test_pairing_requires_explicit_phone_peer_before_stopping_existing_pair(self):
        bridge=PairingBridge()
        with patch.object(bridge,"stop") as stop:
            with self.assertRaisesRegex(ValueError,"exact registered phone IPv4"):
                bridge.start("unused","192.168.1.10","unused",None,8080,None)
            with self.assertRaises(ValueError):
                bridge.start("unused","192.168.1.10","unused",None,8080,None,allowed_peer="8.8.8.8")
            stop.assert_not_called()

    def test_gateway(self):
        key=ec.generate_private_key(ec.SECP256R1())
        pub=base64.b64encode(key.public_key().public_bytes(serialization.Encoding.DER,serialization.PublicFormat.SubjectPublicKeyInfo)).decode()
        with tempfile.TemporaryDirectory() as d:
            cert,pk,pin=issue_certificate(d,"127.0.0.1")
            render=RenderQueue(Path(d)/"out");shared=SharedChat(lambda body,port:{"choices":[{"message":{"content":"ok"}}]})
            tls=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);tls.minimum_version=ssl.TLSVersion.TLSv1_2;tls.load_cert_chain(cert,pk)
            gateway=Gateway(("127.0.0.1",0),DeviceAuth(pub),render,0,shared.request,shared.snapshot,tls_context=tls)
            thread=threading.Thread(target=gateway.serve_forever,daemon=True);thread.start()
            try:
                opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPSHandler(context=ssl.create_default_context(cafile=str(cert))))
                base=f"https://127.0.0.1:{gateway.server_address[1]}"
                def req(method,path,body=b""):
                    timestamp=str(int(time.time()));nonce=str(uuid.uuid4())
                    sig=base64.b64encode(key.sign(canonical(method,path,timestamp,nonce,body),ec.ECDSA(hashes.SHA256()))).decode()
                    return urllib.request.Request(base+path,data=body if method=="POST" else None,method=method,headers={"X-Kimho-Time":timestamp,"X-Kimho-Nonce":nonce,"X-Kimho-Signature":sig})
                with self.assertRaises(urllib.error.HTTPError) as err:opener.open(base+"/v1/history")
                self.assertEqual(err.exception.code,401)
                chat=req("POST","/v1/chat",json.dumps({"messages":[{"role":"user","content":"mobile"}]}).encode())
                with opener.open(chat) as r:self.assertEqual(json.load(r)["choices"][0]["message"]["content"],"ok")
                with self.assertRaises(urllib.error.HTTPError) as err:opener.open(chat)
                self.assertEqual(err.exception.code,401)
                with opener.open(req("GET","/v1/history")) as r:self.assertEqual(json.load(r)["messages"][0]["content"],"mobile")
            finally:gateway.shutdown();gateway.server_close();thread.join();render.close()
    def test_tls_context_and_issuer_fallback(self):
        ctx=public_tls_context()
        self.assertTrue(ctx.check_hostname)
        self.assertEqual(ctx.verify_mode,ssl.CERT_REQUIRED)
        self.assertGreater(ctx.cert_store_stats()["x509_ca"],0)
        issuer=ssl.SSLCertVerificationError(1,"issuer")
        issuer.verify_code=20
        expired=ssl.SSLCertVerificationError(1,"expired")
        expired.verify_code=10
        self.assertTrue(missing_issuer(urllib.error.URLError(issuer)))
        self.assertFalse(missing_issuer(urllib.error.URLError(expired)))
        req=urllib.request.Request("https://github.com/example")
        native,public=Mock(return_value=ctx),Mock(return_value=ctx)
        with patch("kimho_pc.runtime.download_tls_factories",return_value=(native,public)),patch("kimho_pc.runtime.urllib.request.build_opener") as build:
            first,second=Mock(),Mock()
            first.open.side_effect=urllib.error.URLError(issuer)
            build.side_effect=[first,second]
            self.assertIs(open_download(req),second.open.return_value)
            self.assertEqual(build.call_count,2)
            public.assert_called_once()
        native,public=Mock(return_value=ctx),Mock(return_value=ctx)
        with patch("kimho_pc.runtime.download_tls_factories",return_value=(native,public)),patch("kimho_pc.runtime.urllib.request.build_opener") as build:
            build.return_value.open.side_effect=urllib.error.URLError(expired)
            with self.assertRaises(RuntimeError):open_download(req)
            public.assert_not_called()
    def test_download_and_zip(self):
        self.assertTrue(allowed("https://release-assets.githubusercontent.com/a"))
        self.assertFalse(allowed("https://github.com.bad/a"))
        self.assertFalse(allowed("http://github.com/a"))
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);f=root/"x";f.write_bytes(b"exact")
            self.assertTrue(valid(f,5,hashlib.sha256(b"exact").hexdigest()))
            self.assertFalse(valid(f,5,"0"*64))
            archive=root/"runtime.zip"
            with zipfile.ZipFile(archive,"w") as z:z.writestr("../evil","x")
            with self.assertRaises(ValueError):extract_engine(archive,root/"engine")
            self.assertFalse((root/"evil").exists())
            with zipfile.ZipFile(archive,"w") as z:z.writestr("bin/llama-server.exe","test")
            self.assertEqual(extract_engine(archive,root/"engine").read_text(),"test")

if __name__=="__main__":unittest.main()
