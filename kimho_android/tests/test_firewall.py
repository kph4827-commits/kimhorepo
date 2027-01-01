"""Local synthetic adversarial regression tests; no external network access."""
import base64
import contextlib
import json
import socket
import ssl
import tempfile
import threading
import time
import unittest
import urllib.request
import urllib.error
import uuid
from pathlib import Path
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import ec
from kimho_android.bridge.firewall import IngressPolicy,ConnectionLimiter
from kimho_android.bridge.server import DeviceAuth,Gateway,RenderQueue,canonical
from kimho_pc.shared import issue_certificate

class PolicyTests(unittest.TestCase):
    def test_lan_fail_closed_exact_registered_peer(self):
        for host,peer in (("0.0.0.0",None),("8.8.8.8","10.0.0.2"),("::",None),("localhost",None),
                          ("192.168.1.10",None),("192.168.1.10","192.168.1.0/24"),
                          ("192.168.1.10","8.8.8.8"),("192.168.1.10","127.0.0.1"),
                          ("192.168.1.10","192.168.1.10"),("169.254.0.1",None)):
            with self.subTest(host=host,peer=peer),self.assertRaises(ValueError):IngressPolicy.create(host,peer)
        p=IngressPolicy.create("192.168.1.10","192.168.1.42")
        self.assertTrue(p.allows(("192.168.1.42",12345)))
        for wrong in (("192.168.1.43",12),("1.2.3.4",12),("::ffff:192.168.1.42",12),("127.0.0.1",12),("192.168.1.42",12,0,0)):
            self.assertFalse(p.allows(wrong))
        local=IngressPolicy.create("127.0.0.1")
        self.assertTrue(local.allows(("127.0.0.1",12)));self.assertFalse(local.allows(("127.0.0.2",12)))
        with self.assertRaises(ValueError):IngressPolicy.create("127.0.0.1","127.0.0.2")

    def test_lan_requires_tls_before_binding(self):
        with self.assertRaisesRegex(ValueError,"TLS"):
            Gateway(("192.168.1.10",0),None,None,8080,allowed_peer="192.168.1.42")

    def test_fixed_bucket_and_recovery(self):
        clock=[10.0]
        f=ConnectionLimiter(burst=2,rate=1,clock=lambda:clock[0])
        self.assertTrue(f.admit());self.assertTrue(f.admit());self.assertFalse(f.admit())
        clock[0]+=0.5;self.assertFalse(f.admit())
        clock[0]+=0.5;self.assertTrue(f.admit())
        self.assertEqual(f.snapshot()["rate_blocked"],2)
        self.assertNotIn("192.168.1.42",str(f.snapshot()))

@contextlib.contextmanager
def local_gateway(*,tls=True,max_connections=8,limiter=None):
    with tempfile.TemporaryDirectory() as d:
        key=ec.generate_private_key(ec.SECP256R1())
        pub=base64.b64encode(key.public_key().public_bytes(serialization.Encoding.DER,serialization.PublicFormat.SubjectPublicKeyInfo)).decode()
        queue=RenderQueue(Path(d)/"renders");calls=[]
        def chat(body,port):calls.append(1);return {"ok":True}
        context=client=None
        if tls:
            cert,pk,_=issue_certificate(Path(d)/"cert","127.0.0.1")
            context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);context.minimum_version=ssl.TLSVersion.TLSv1_2;context.load_cert_chain(cert,pk)
            client=ssl.create_default_context(cafile=str(cert))
        s=Gateway(("127.0.0.1",0),DeviceAuth(pub),queue,8080,chat=chat,tls_context=context,max_connections=max_connections,limiter=limiter)
        t=threading.Thread(target=s.serve_forever,daemon=True);t.start()
        try:yield s,key,client,calls
        finally:s.shutdown();s.server_close();t.join();queue.close()

def wait_for(predicate):
    deadline=time.monotonic()+3
    while not predicate():
        if time.monotonic()>deadline:raise AssertionError("firewall state not reached")
        time.sleep(.01)

def signed(key,method,path,body=b""):
    ts=str(int(time.time()));nonce=str(uuid.uuid4())
    sig=key.sign(canonical(method,path,ts,nonce,body),ec.ECDSA(hashes.SHA256()))
    return {"X-Kimho-Time":ts,"X-Kimho-Nonce":nonce,"X-Kimho-Signature":base64.b64encode(sig).decode(),"Content-Type":"application/json"}

def raw_request(s,raw,source="127.0.0.1"):
    with socket.create_connection(("127.0.0.1",s.server_port),timeout=3,source_address=(source,0)) as sock:
        try:
            sock.sendall(raw);return sock.recv(4096)
        except (ConnectionResetError,ConnectionAbortedError,BrokenPipeError):return b""

class LiveFirewallTests(unittest.TestCase):
    def test_unregistered_tcp_peer_blocked_before_tls_and_signed_peer_works(self):
        with local_gateway() as (s,key,client,calls):
            # Synthetic second loopback address is a real TCP source distinct
            # from the allowed address, not a forged forwarded header.
            other=socket.socket()
            try:other.bind(("127.0.0.2",0))
            except OSError:
                other.close();self.skipTest("second loopback address not available")
            try:
                other.settimeout(3);other.connect(("127.0.0.1",s.server_port))
                with self.assertRaises((OSError,ssl.SSLError)):
                    client.wrap_socket(other,server_hostname="127.0.0.1")
            finally:other.close()
            wait_for(lambda:s.firewall_snapshot()["peer_blocked"]==1)
            self.assertEqual(s.firewall_snapshot()["accepted"],0)
            self.assertEqual(s.firewall_snapshot()["tls_failed"],0)
            path="/v1/status";url=f"https://127.0.0.1:{s.server_port}"+path
            h=signed(key,"GET",path)
            with urllib.request.urlopen(urllib.request.Request(url,headers=h),context=client,timeout=3) as r:
                self.assertEqual(json.load(r)["device"],"paired")
            with self.assertRaises(urllib.error.HTTPError) as err:
                urllib.request.urlopen(urllib.request.Request(url,headers={"X-Forwarded-For":"127.0.0.1"}),context=client,timeout=3)
            self.assertEqual(err.exception.code,401);self.assertEqual(s.firewall_snapshot()["auth_failed"],1)
            with self.assertRaises(urllib.error.HTTPError) as err:
                urllib.request.urlopen(urllib.request.Request(url,headers=h),context=client,timeout=3)
            self.assertEqual(err.exception.code,401)
            self.assertEqual(calls,[])
            print("Real TLS: unregistered TCP peer blocked before TLS; signed device accepted, forged/replay rejected.")

    def test_capacity_rejects_and_releases_after_slow_tls_client(self):
        with local_gateway(max_connections=1) as (s,key,client,_):
            blocker=socket.create_connection(("127.0.0.1",s.server_port),timeout=3)
            try:
                wait_for(lambda:s.firewall_snapshot()["accepted"]==1)
                with socket.create_connection(("127.0.0.1",s.server_port),timeout=3) as denied:
                    try:self.assertEqual(denied.recv(1024),b"")
                    except ConnectionResetError:pass
                wait_for(lambda:s.firewall_snapshot()["capacity_blocked"]==1)
            finally:blocker.close()
            wait_for(lambda:s.firewall_snapshot()["tls_failed"]==1)
            # TLS handshake failure must release the connection slot.
            path="/v1/status";url=f"https://127.0.0.1:{s.server_port}"+path
            with urllib.request.urlopen(urllib.request.Request(url,headers=signed(key,"GET",path)),context=client,timeout=3) as r:
                self.assertEqual(r.status,200)

    def test_rate_limit_and_recovery_on_actual_socket(self):
        clock=[0.0];lim=ConnectionLimiter(burst=2,rate=1.0,clock=lambda:clock[0])
        with local_gateway(tls=False,limiter=lim) as (s,_,_,_):
            req=b"GET /v1/status HTTP/1.0\r\nHost: localhost\r\n\r\n"
            self.assertIn(b"401",raw_request(s,req));self.assertIn(b"401",raw_request(s,req))
            self.assertEqual(raw_request(s,req),b"")
            wait_for(lambda:s.firewall_snapshot()["rate_blocked"]==1)
            clock[0]+=1
            self.assertIn(b"401",raw_request(s,req))

    def test_ambiguous_framing_routes_and_spoofed_headers_never_reach_chat(self):
        with local_gateway(tls=False) as (s,key,_,calls):
            packets=[
                b"POST /v1/chat HTTP/1.0\r\nHost: x\r\nContent-Length: 0\r\nContent-Length: 1\r\n\r\n",
                b"POST /v1/chat HTTP/1.0\r\nHost: x\r\nTransfer-Encoding: chunked\r\n\r\n",
                b"POST /v1/chat HTTP/1.0\r\nHost: x\r\nX-Kimho-Nonce: a\r\nX-Kimho-Nonce: b\r\nContent-Length: 0\r\n\r\n",
                b"POST /v1/chat HTTP/1.0\r\nHost: x\r\nExpect: 100-continue\r\nContent-Length: 1\r\n\r\n",
            ]
            for pkt in packets:self.assertIn(b"400",raw_request(s,pkt))
            self.assertIn(b"404",raw_request(s,b"GET /v1/video/..%2fsecret HTTP/1.0\r\nHost: x\r\n\r\n"))
            self.assertIn(b"401",raw_request(s,b"POST /v1/chat HTTP/1.0\r\nHost: x\r\nX-Forwarded-For: 127.0.0.1\r\nContent-Length: 0\r\n\r\n"))
            self.assertEqual(calls,[])
            # Actual registered client still gets chat, not just status.
            body=b'{"messages":[{"role":"user","content":"test"}]}'
            h=signed(key,"POST","/v1/chat",body)
            with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{s.server_port}/v1/chat",data=body,headers=h),timeout=3) as r:
                self.assertEqual(json.load(r),{"ok":True})
            self.assertEqual(calls,[1])


    def test_absolute_read_deadline_releases_tls_slot(self):
        from unittest.mock import patch
        # Real local TLS socket; small synthetic deadline avoids long waits.
        with patch("kimho_android.bridge.server.REQUEST_TIMEOUT",0.35):
            with local_gateway(max_connections=1) as (s,key,client,_):
                with socket.create_connection(("127.0.0.1",s.server_port),timeout=2) as raw:
                    with client.wrap_socket(raw,server_hostname="127.0.0.1") as peer:
                        peer.sendall(b"GET /v1/status HTTP/1.0\r\n")
                        # Each inter-byte wait is shorter than the inactivity timeout.
                        for _ in range(8):
                            time.sleep(.09)
                            try:peer.sendall(b"x")
                            except OSError:break
                        wait_for(lambda:s.firewall_snapshot()["request_deadline"]==1)
                wait_for(lambda:s.slots._value==1)
                path="/v1/status";url=f"https://127.0.0.1:{s.server_port}"+path
                with urllib.request.urlopen(urllib.request.Request(url,headers=signed(key,"GET",path)),context=client,timeout=2) as r:
                    self.assertEqual(r.status,200)

    def test_signed_ambiguous_json_never_reaches_chat(self):
        with local_gateway(tls=False) as (s,key,_,calls):
            url=f"http://127.0.0.1:{s.server_port}/v1/chat"
            for body in (b'{"messages":[],"messages":[]}',b'{"messages":NaN}',b'{"messages":1e400}',b'[]',b'{"x":'+b'['*1500+b'0'+b']'*1500+b'}'):
                with self.assertRaises(urllib.error.HTTPError) as err:
                    urllib.request.urlopen(urllib.request.Request(url,data=body,headers=signed(key,"POST","/v1/chat",body)),timeout=3)
                self.assertEqual(err.exception.code,400)
            self.assertEqual(calls,[])
            body=json.dumps({"messages":[{"role":"user","content":'ok [{\\"]}'}]}).encode()
            with urllib.request.urlopen(urllib.request.Request(url,data=body,headers=signed(key,"POST","/v1/chat",body)),timeout=3) as r:
                self.assertEqual(r.status,200)
            self.assertEqual(calls,[1])

if __name__=="__main__":unittest.main()

