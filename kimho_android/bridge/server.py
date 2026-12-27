"""Paired-device HTTPS gateway for Kimho AI. No shell or arbitrary file endpoints."""
from __future__ import annotations
import argparse
import base64
import hashlib
import hmac
import json
import re
import ssl
import threading
import time
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec

MAX_BODY = 128 * 1024
MAX_VIDEO = 16 * 1024 * 1024
MAX_JOBS = 8
JOB = re.compile(r"[0-9a-f]{32}")
NONCE = re.compile(r"[0-9a-f-]{36}")


def canonical(method: str, path: str, timestamp: str, nonce: str, body: bytes) -> bytes:
    return "\n".join((method, path, timestamp, nonce, hashlib.sha256(body).hexdigest())).encode("utf-8")


class DeviceAuth:
    def __init__(self, public_key: str):
        self.key = serialization.load_der_public_key(base64.b64decode(public_key.strip(), validate=True))
        if not isinstance(self.key, ec.EllipticCurvePublicKey) or not isinstance(self.key.curve, ec.SECP256R1):
            raise ValueError("Expected a P-256 device public key")
        self.nonces: dict[str, float] = {}
        self.lock = threading.Lock()

    def verify(self, method, path, headers, body, now=None):
        now = time.time() if now is None else now
        stamp = headers.get("X-Kimho-Time", "")
        nonce = headers.get("X-Kimho-Nonce", "")
        signature = headers.get("X-Kimho-Signature", "")
        if not re.fullmatch(r"[0-9]{1,11}", stamp) or abs(now - int(stamp)) > 60:
            return False
        if not NONCE.fullmatch(nonce) or len(signature) > 160:
            return False
        try:
            self.key.verify(base64.b64decode(signature, validate=True), canonical(method,path,stamp,nonce,body), ec.ECDSA(hashes.SHA256()))
        except (ValueError, InvalidSignature):
            return False
        with self.lock:
            self.nonces = {n: t for n,t in self.nonces.items() if t > now}
            if nonce in self.nonces or len(self.nonces) >= 4096:
                return False
            self.nonces[nonce] = now + 130
        return True


def render_duel(path: Path, seconds: int):
    # Existing repository engine, not a simulated result.
    from video_engine.duel_movie import make_duel
    return make_duel(str(path), seconds=seconds, preset="preview", blur_samples=1)


class RenderQueue:
    def __init__(self, directory: Path, render=render_duel):
        self.directory = directory
        self.directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.render = render
        self.jobs: dict[str, dict] = {}
        self.lock = threading.Lock()
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="kimho-render")

    def submit(self, seconds):
        if type(seconds) is not int or seconds not in (2,4,8):
            raise ValueError("seconds must be 2, 4 or 8")
        with self.lock:
            if any(j["state"] in ("queued","running") for j in self.jobs.values()):
                raise RuntimeError("render already running")
            while len(self.jobs) >= MAX_JOBS:
                old = next(iter(self.jobs))
                self.jobs.pop(old)
                (self.directory / (old+".mp4")).unlink(missing_ok=True)
            ident = uuid.uuid4().hex
            self.jobs[ident] = {"id": ident, "state": "queued", "seconds": seconds}
        self.pool.submit(self._run, ident, seconds)
        return self.status(ident)

    def _run(self, ident, seconds):
        target = self.directory / (ident+".mp4")
        with self.lock:
            self.jobs[ident]["state"] = "running"
        try:
            frames = self.render(target,seconds)
            size = target.stat().st_size
            if not 0 < size <= MAX_VIDEO:
                raise ValueError("invalid output size")
            with target.open("rb") as f:
                if f.read(8)[4:8] != b"ftyp": raise ValueError("not an MP4")
            update = {"state":"done","frames":frames,"bytes":size}
        except Exception:
            target.unlink(missing_ok=True)
            update = {"state":"failed","error":"Video engine render failed; inspect local PC dependencies (Pillow, NumPy, FFmpeg)."}
        with self.lock:
            self.jobs[ident].update(update)

    def snapshot(self):
        with self.lock:
            return [dict(j) for j in self.jobs.values()]

    def status(self, ident):
        with self.lock:
            if ident not in self.jobs: raise KeyError(ident)
            return dict(self.jobs[ident])

    def video(self, ident):
        if self.status(ident)["state"] != "done": raise RuntimeError("render not ready")
        data=(self.directory / (ident+".mp4")).read_bytes()
        if len(data)>MAX_VIDEO: raise ValueError("output too large")
        return data

    def close(self):
        self.pool.shutdown(wait=True, cancel_futures=True)


def relay_chat(body, port):
    messages=body.get("messages")
    if not isinstance(messages,list) or not 1<=len(messages)<=14: raise ValueError("invalid messages")
    for m in messages:
        if not isinstance(m,dict) or m.get("role") not in ("system","user","assistant") or not isinstance(m.get("content"),str) or len(m["content"])>16000:
            raise ValueError("invalid message")
    payload=json.dumps({"model":"local","messages":messages,"max_tokens":512,"temperature":0.7,"stream":False}).encode()
    req=urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions",data=payload,headers={"Content-Type":"application/json"})
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs): return None
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    with opener.open(req,timeout=120) as response:
        result=json.loads(response.read(1024*1024+1))
    answer=result["choices"][0]["message"]["content"]
    if not isinstance(answer,str) or len(answer)>16000 or not answer.strip(): raise ValueError("invalid model reply")
    return {"choices":[{"message":{"role":"assistant","content":answer}}]}


class Gateway(ThreadingHTTPServer):
    daemon_threads=True
    def __init__(self,address,auth,queue,model_port,chat=relay_chat,history=None):
        super().__init__(address,Handler)
        self.auth,self.queue,self.model_port,self.chat=auth,queue,model_port,chat
        self.chat_gate=threading.BoundedSemaphore(1)
        self.history=history


class Handler(BaseHTTPRequestHandler):
    server_version="KimhoBridge/0.1"
    def setup(self):
        super().setup()
        self.connection.settimeout(15)
    def log_message(self, *_):
        pass  # Do not log prompts, signatures, addresses or query data.
    def send_bytes(self,code,data,kind):
        self.send_response(code); self.send_header("Content-Type",kind); self.send_header("Content-Length",str(len(data)))
        self.send_header("Cache-Control","no-store"); self.send_header("X-Content-Type-Options","nosniff"); self.end_headers(); self.wfile.write(data)
    def reply(self,code,obj):
        self.send_bytes(code,json.dumps(obj,ensure_ascii=False).encode(),"application/json; charset=utf-8")
    def do_GET(self): self.handle_request("GET")
    def do_POST(self): self.handle_request("POST")
    def handle_request(self,method):
        try:
            if self.headers.get("Transfer-Encoding"): return self.reply(400,{"error":"transfer encoding not supported"})
            raw_length=self.headers.get("Content-Length","0")
            if not raw_length.isdigit() or len(raw_length)>8: return self.reply(400,{"error":"invalid length"})
            length=int(raw_length)
            if length>MAX_BODY or (method=="GET" and length): return self.reply(413,{"error":"invalid body size"})
            body=self.rfile.read(length) if length else b""
            if len(body)!=length:return self.reply(400,{"error":"incomplete body"})
            if not self.server.auth.verify(method,self.path,self.headers,body): return self.reply(401,{"error":"device authentication failed"})
            if method=="GET" and self.path=="/v1/status":
                return self.reply(200,{"service":"Kimho Bridge","version":"0.1.0","device":"paired","renderer":"kimhorepo.duel_movie"})
            if method=="GET" and self.path=="/v1/history":
                if self.server.history is None:return self.reply(404,{"error":"shared history inactive"})
                return self.reply(200,{"messages":self.server.history()})
            if method=="POST" and self.path=="/v1/chat":
                if not self.server.chat_gate.acquire(False): return self.reply(409,{"error":"model busy"})
                try: return self.reply(200,self.server.chat(json.loads(body),self.server.model_port))
                finally: self.server.chat_gate.release()
            if method=="POST" and self.path=="/v1/render":
                return self.reply(202,self.server.queue.submit(json.loads(body)["seconds"]))
            if method=="GET":
                for prefix,video in (("/v1/render/",False),("/v1/video/",True)):
                    if self.path.startswith(prefix):
                        ident=self.path[len(prefix):]
                        if not JOB.fullmatch(ident): return self.reply(404,{"error":"invalid job"})
                        if video:return self.send_bytes(200,self.server.queue.video(ident),"video/mp4")
                        return self.reply(200,self.server.queue.status(ident))
            return self.reply(404,{"error":"unknown route"})
        except (ValueError,TypeError,AttributeError,json.JSONDecodeError): self.reply(400,{"error":"invalid request"})
        except KeyError: self.reply(404,{"error":"not found or missing field"})
        except RuntimeError: self.reply(409,{"error":"busy or not ready"})
        except (OSError,HTTPError): self.reply(503,{"error":"local service unavailable"})
        except Exception: self.reply(500,{"error":"local service error"})


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--device-key-file",type=Path,required=True)
    p.add_argument("--cert",type=Path,required=True);p.add_argument("--key",type=Path,required=True)
    p.add_argument("--bind",default="127.0.0.1");p.add_argument("--port",type=int,default=8443)
    p.add_argument("--model-port",type=int,default=8080)
    p.add_argument("--output",type=Path,default=Path(__file__).parent/"private"/"renders")
    a=p.parse_args()
    if not 1<=a.port<=65535 or not 1<=a.model_port<=65535:p.error("invalid port")
    auth=DeviceAuth(a.device_key_file.read_text(encoding="utf-8-sig").strip())
    queue=RenderQueue(a.output)
    server=Gateway((a.bind,a.port),auth,queue,a.model_port)
    context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);context.minimum_version=ssl.TLSVersion.TLSv1_2
    context.load_cert_chain(a.cert,a.key);server.socket=context.wrap_socket(server.socket,server_side=True)
    print(f"Kimho Bridge listening on https://{a.bind}:{a.port}; one paired device.",flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close();queue.close()


if __name__=="__main__": main()
