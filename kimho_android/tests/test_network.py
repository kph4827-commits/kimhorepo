"""Exercise real TLS and real local model HTTP relay (stub model, not a neural model)."""
import base64, datetime, json, ssl, tempfile, threading, time, unittest, uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import urllib.request, urllib.error
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"bridge"))
from server import DeviceAuth, Gateway, RenderQueue, canonical, relay_chat
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
import ipaddress

class LocalModel(BaseHTTPRequestHandler):
    def log_message(self,*_):pass
    def do_POST(self):
        payload=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        assert self.path=="/v1/chat/completions"
        msg=payload["messages"][-1]["content"]
        raw=json.dumps({"choices":[{"message":{"content":"echo: "+msg}}]}).encode()
        self.send_response(200);self.send_header("Content-Length",str(len(raw)));self.end_headers();self.wfile.write(raw)

class NetworkTest(unittest.TestCase):
    def test_real_local_relay(self):
        server=ThreadingHTTPServer(("127.0.0.1",0),LocalModel)
        t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
        try:
            result=relay_chat({"messages":[{"role":"user","content":"안녕"}]},server.server_port)
            self.assertEqual("echo: 안녕",result["choices"][0]["message"]["content"])
            with self.assertRaises(ValueError):relay_chat({"messages":[{"role":"tool","content":"x"}]},server.server_port)
        finally:server.shutdown();server.server_close();t.join()
    def test_real_tls_paired_client(self):
        with tempfile.TemporaryDirectory() as folder:
            directory=Path(folder)
            key=ec.generate_private_key(ec.SECP256R1())
            pub=key.public_key().public_bytes(serialization.Encoding.DER,serialization.PublicFormat.SubjectPublicKeyInfo)
            name=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,"127.0.0.1")])
            now=datetime.datetime.now(datetime.timezone.utc)
            cert=(x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
                  .serial_number(x509.random_serial_number()).not_valid_before(now-datetime.timedelta(minutes=1))
                  .not_valid_after(now+datetime.timedelta(days=1))
                  .add_extension(x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address("127.0.0.1"))]),critical=False)
                  .sign(key,hashes.SHA256()))
            cp,kp=directory/"test.crt",directory/"test.key"
            cp.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
            kp.write_bytes(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
            queue=RenderQueue(directory/"renders")
            server=Gateway(("127.0.0.1",0),DeviceAuth(base64.b64encode(pub).decode()),queue,8080)
            ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.load_cert_chain(cp,kp)
            server.socket=ctx.wrap_socket(server.socket,server_side=True)
            t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
            try:
                path="/v1/status";ts=str(int(time.time()));nonce=str(uuid.uuid4())
                sig=key.sign(canonical("GET",path,ts,nonce,b""),ec.ECDSA(hashes.SHA256()))
                req=urllib.request.Request(f"https://127.0.0.1:{server.server_port}{path}",headers={
                    "X-Kimho-Time":ts,"X-Kimho-Nonce":nonce,"X-Kimho-Signature":base64.b64encode(sig).decode()})
                with self.assertRaises(urllib.error.URLError):urllib.request.urlopen(req,timeout=3,context=ssl.create_default_context())
                with urllib.request.urlopen(req,timeout=3,context=ssl.create_default_context(cafile=str(cp))) as r:
                    self.assertEqual("paired",json.load(r)["device"])
            finally:server.shutdown();server.server_close();t.join();queue.close()

if __name__=="__main__":unittest.main()
