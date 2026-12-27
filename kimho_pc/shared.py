"""Thread-safe, session-only shared PC/mobile conversation and device pairing."""
from __future__ import annotations
import datetime, ipaddress, json, ssl, threading
from pathlib import Path
from cryptography import x509
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID
from kimho_android.bridge.server import DeviceAuth,Gateway,relay_chat

class SharedChat:
    def __init__(self,relay=relay_chat):
        self._lock=threading.RLock();self._request_lock=threading.Lock();self._history=[];self._relay=relay
    def snapshot(self):
        with self._lock:return [dict(m) for m in self._history]
    def clear(self):
        with self._request_lock, self._lock:self._history.clear()
    def request(self,body,port):
        messages=body.get("messages")
        if not isinstance(messages,list) or not messages or not isinstance(messages[-1],dict) or messages[-1].get("role")!="user":raise ValueError("Expected user message")
        prompt=messages[-1].get("content")
        if not isinstance(prompt,str) or not prompt.strip() or len(prompt)>1000:raise ValueError("Question must be 1-1000 characters")
        prompt=prompt.strip()
        with self._request_lock:
            # Only the explicit latest PC-mode question is added; never import prior phone-local messages.
            context=[{"role":"system","content":"한국어 개인 비서 Kimho AI입니다. 정확하고 간결하게 답하며 모르는 내용은 모른다고 하세요."}]
            with self._lock:context.extend(self._history[-2:])
            context.append({"role":"user","content":prompt+"\n/no_think"})
            reply=self._relay({"messages":context},port)
            answer=reply["choices"][0]["message"]["content"]
            import re
            answer=re.sub(r"(?is)<think>.*?</think>","",answer).strip()
            if not answer or "<think>" in answer.lower():raise RuntimeError("Incomplete model response")
            with self._lock:self._history.extend([{"role":"user","content":prompt},{"role":"assistant","content":answer[:16000]}]);self._history=self._history[-20:]
            return {"choices":[{"message":{"role":"assistant","content":answer}}]}

def private_ipv4(value):
    ip=ipaddress.IPv4Address(value)
    allowed=any(ip in ipaddress.IPv4Network(net) for net in ("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16","127.0.0.0/8"))
    if not allowed:raise ValueError("개인 LAN IPv4 주소만 허용됩니다.")
    return ip

def issue_certificate(directory,host):
    """Create a dedicated self-signed certificate with exact IP SAN and display pin."""
    ip=private_ipv4(host);directory=Path(directory);directory.mkdir(parents=True,exist_ok=True)
    cp=directory/"bridge.crt";kp=directory/"bridge.key"
    if cp.exists() and kp.exists():
        try:
            cert=x509.load_pem_x509_certificate(cp.read_bytes())
            key=serialization.load_pem_private_key(kp.read_bytes(),password=None)
            if (cert.not_valid_after_utc>datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(days=1)
                and ip in cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value.get_values_for_type(x509.IPAddress)
                and cert.public_key().public_numbers()==key.public_key().public_numbers()):
                return cp,kp,cert.fingerprint(hashes.SHA256()).hex()
        except Exception:pass
    key=ec.generate_private_key(ec.SECP256R1());name=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,str(ip))]);now=datetime.datetime.now(datetime.timezone.utc)
    cert=(x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key()).serial_number(x509.random_serial_number())
          .not_valid_before(now-datetime.timedelta(minutes=5)).not_valid_after(now+datetime.timedelta(days=365))
          .add_extension(x509.SubjectAlternativeName([x509.IPAddress(ip)]),critical=False).sign(key,hashes.SHA256()))
    kp.write_bytes(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
    cp.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    return cp,kp,cert.fingerprint(hashes.SHA256()).hex()

class PairingBridge:
    def __init__(self):self.server=None;self.thread=None
    def start(self,root,host,public_key,queue,port,shared):
        self.stop();auth=DeviceAuth(public_key);cp,kp,pin=issue_certificate(root,host)
        server=Gateway((str(private_ipv4(host)),8443),auth,queue,port,chat=shared.request,history=shared.snapshot)
        try:
            ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.minimum_version=ssl.TLSVersion.TLSv1_2
            ctx.load_cert_chain(cp,kp);server.socket=ctx.wrap_socket(server.socket,server_side=True)
        except Exception:server.server_close();raise
        self.server=server;self.thread=threading.Thread(target=server.serve_forever,daemon=True);self.thread.start()
        return "https://"+host+":8443",pin
    def stop(self):
        if self.server:
            self.server.shutdown();self.server.server_close()
            self.thread.join(timeout=3);self.server=None;self.thread=None
