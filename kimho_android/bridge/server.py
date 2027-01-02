"""Paired-device HTTPS gateway for Kimho AI. No shell or arbitrary file endpoints."""
from __future__ import annotations
import argparse
import base64
import hashlib
import hmac
import json
import math
import re
import ssl
import socket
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
if __package__:
    from .firewall import IngressPolicy,ConnectionLimiter
else:
    from firewall import IngressPolicy,ConnectionLimiter

MAX_BODY = 128 * 1024
MAX_VIDEO = 16 * 1024 * 1024
MAX_JOBS = 8
MAX_CONNECTIONS = 8
TLS_TIMEOUT = 5
REQUEST_TIMEOUT = 10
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
        self.stop_event=threading.Event()
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="kimho-render")

    def submit(self, seconds, captions=None):
        if type(seconds) is not int or seconds not in (2,4,8):
            raise ValueError("seconds must be 2, 4 or 8")
        with self.lock:
            if any(j["state"] in ("queued","running") for j in self.jobs.values()):
                raise RuntimeError("render already running")
            while len(self.jobs) >= MAX_JOBS:
                old = next(iter(self.jobs))
                self.jobs.pop(old)
                (self.directory / (old+".mp4")).unlink(missing_ok=True)
            self.stop_event.clear()
            ident = uuid.uuid4().hex
            self.jobs[ident] = {"id": ident, "state": "queued", "seconds": seconds}
        self.pool.submit(self._run, ident, seconds, captions)
        return self.status(ident)

    def cancel(self):
        self.stop_event.set()

    def _run(self, ident, seconds, captions=None):
        target = self.directory / (ident+".mp4")
        with self.lock:
            self.jobs[ident]["state"] = "running"
        try:
            if captions or self.render is render_duel:
                from video_engine.duel_movie import make_duel
                frames=make_duel(str(target),seconds=seconds,captions=captions,cancel=self.stop_event)
            else:frames = self.render(target,seconds)
            size = target.stat().st_size
            if not 0 < size <= MAX_VIDEO:
                raise ValueError("invalid output size")
            with target.open("rb") as f:
                if f.read(8)[4:8] != b"ftyp": raise ValueError("not an MP4")
            update = {"state":"done","frames":frames,"bytes":size}
        except Exception as exc:
            target.unlink(missing_ok=True)
            update = {"state":"failed","error":"Video engine render failed; inspect local PC dependencies (Pillow, NumPy, FFmpeg)."}
            if captions:update["error"]="자막 렌더링 실패 · "+type(exc).__name__+" · 한글 글꼴과 FFmpeg 설치 상태를 확인하세요."
        with self.lock:
            if self.stop_event.is_set():
                target.unlink(missing_ok=True)
                update={"state":"cancelled"}
            self.jobs[ident].update(update)

    def snapshot(self):
        with self.lock:
            return [dict(j) for j in self.jobs.values()]

    def status(self, ident):
        with self.lock:
            if not isinstance(ident,str) or ident not in self.jobs: raise KeyError(ident)
            job=dict(self.jobs[ident])
            job["ready"]=job.get("state")=="done"
            job["finished"]=job.get("state") in ("done","failed","error","cancelled","canceled")
            return job

    def video(self, ident):
        if self.status(ident)["state"] != "done": raise RuntimeError("render not ready")
        with (self.directory / (ident+".mp4")).open("rb") as source:
            data=source.read(MAX_VIDEO+1)
        if not 0<len(data)<=MAX_VIDEO: raise ValueError("invalid output size")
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
        raw=response.read(1024*1024+1)
        if len(raw)>1024*1024:raise ValueError("model response exceeds byte budget")
        result=json.loads(raw)
    answer=result["choices"][0]["message"]["content"]
    if not isinstance(answer,str) or len(answer)>16000 or not answer.strip(): raise ValueError("invalid model reply")
    return {"choices":[{"message":{"role":"assistant","content":answer}}]}


def strict_json_object(body):
    # UTF-8 only; scan structural nesting before invoking the JSON parser.
    text=body.decode("utf-8")
    depth=0;quoted=False;escaped=False
    for ch in text:
        if quoted:
            if escaped:escaped=False
            elif ch==chr(92):escaped=True
            elif ch=='"':quoted=False
        elif ch=='"':quoted=True
        elif ch in "[{":
            depth+=1
            if depth>32:raise ValueError("JSON nesting budget exceeded")
        elif ch in "]}":
            depth-=1
            if depth<0:raise ValueError("Invalid JSON nesting")
    def unique(pairs):
        result={}
        for k,v in pairs:
            if k in result:raise ValueError("Duplicate JSON field")
            result[k]=v
        return result
    def reject_constant(_):
        raise ValueError("Non-finite JSON value")
    def finite_float(raw):
        value=float(raw)
        if not math.isfinite(value):raise ValueError("Non-finite JSON value")
        return value
    try:
        value=json.loads(text,object_pairs_hook=unique,parse_constant=reject_constant,parse_float=finite_float)
    except RecursionError as exc:
        raise ValueError("JSON nesting budget exceeded") from exc
    if not isinstance(value,dict):raise ValueError("Expected JSON object")
    return value


class Gateway(ThreadingHTTPServer):
    daemon_threads=True
    request_queue_size=8
    def __init__(self,address,auth,queue,model_port,chat=relay_chat,history=None,*,
                 allowed_peer=None,tls_context=None,max_connections=MAX_CONNECTIONS,limiter=None):
        policy=IngressPolicy.create(address[0],allowed_peer)
        if tls_context is not None and (not isinstance(tls_context,ssl.SSLContext)
            or tls_context.protocol!=ssl.PROTOCOL_TLS_SERVER
            or tls_context.minimum_version<ssl.TLSVersion.TLSv1_2):
            raise ValueError("Gateway requires a TLS server context with TLS 1.2 minimum")
        if not policy.bind.is_loopback and tls_context is None:
            raise ValueError("LAN gateway requires TLS; cleartext is local-test-only")
        if type(max_connections) is not int or not 1<=max_connections<=32:
            raise ValueError("Invalid gateway connection budget")
        self.policy=policy;self.tls_context=tls_context
        self.firewall=limiter if limiter is not None else ConnectionLimiter()
        self.slots=threading.BoundedSemaphore(max_connections)
        self.auth,self.queue,self.model_port,self.chat=auth,queue,model_port,chat
        self.chat_gate=threading.BoundedSemaphore(1)
        self.history=history
        super().__init__((str(policy.bind),address[1]),Handler)

    def verify_request(self,request,client_address):
        # Called by TCPServer on the raw accepted socket, before TLS or parsing.
        if not self.policy.allows(client_address):
            self.firewall.record("peer_blocked");return False
        return self.firewall.admit()

    def process_request(self,request,client_address):
        if not self.slots.acquire(blocking=False):
            self.firewall.record("capacity_blocked");self.shutdown_request(request);return
        try:
            self.firewall.record("accepted")
            super().process_request(request,client_address)
        except BaseException:
            self.slots.release();raise

    def process_request_thread(self,request,client_address):
        # Handshake inside a bounded worker, never on the accept thread.
        conn=request
        try:
            request.settimeout(TLS_TIMEOUT)
            if self.tls_context is not None:
                try:conn=self.tls_context.wrap_socket(request,server_side=True)
                except (OSError,ssl.SSLError):self.firewall.record("tls_failed");return
            self.finish_request(conn,client_address)
        except OSError:
            pass # dropped/slow peers are not application failures
        except Exception:
            self.handle_error(conn,client_address)
        finally:
            try:self.shutdown_request(conn)
            finally:self.slots.release()

    def firewall_snapshot(self):
        return self.firewall.snapshot()

    def handle_error(self,request,client_address):
        # Avoid raw exception output that could include prompts or peer data.
        self.firewall.record("invalid_request")


class Handler(BaseHTTPRequestHandler):
    server_version="KimhoBridge/0.1"
    def setup(self):
        super().setup()
        self.connection.settimeout(REQUEST_TIMEOUT)
    def handle(self):
        # A per-read timeout alone permits indefinitely slow byte-at-a-time
        # requests. Enforce a total header/body deadline, including TLS reads.
        def expire():
            self.server.firewall.record("request_deadline")
            try:self.connection.shutdown(socket.SHUT_RDWR)
            except OSError:pass
        self._read_timer=threading.Timer(REQUEST_TIMEOUT,expire)
        self._read_timer.daemon=True
        self._read_timer.start()
        try:super().handle()
        finally:self._read_timer.cancel()
    def log_message(self, *_):
        pass  # Do not log prompts, signatures, addresses or query data.
    def send_bytes(self,code,data,kind):
        self.send_response(code); self.send_header("Content-Type",kind); self.send_header("Content-Length",str(len(data)))
        self.send_header("Cache-Control","no-store"); self.send_header("X-Content-Type-Options","nosniff");self.send_header("Connection","close");self.close_connection=True; self.end_headers(); self.wfile.write(data)
    def reply(self,code,obj):
        self.send_bytes(code,json.dumps(obj,ensure_ascii=False).encode(),"application/json; charset=utf-8")
    def do_GET(self): self.handle_request("GET")
    def do_POST(self): self.handle_request("POST")
    def handle_request(self,method):
        try:
            self.close_connection=True
            # Reject ambiguous framing/authentication fields before body reads.
            sensitive=("Content-Length","Host","X-Kimho-Time","X-Kimho-Nonce","X-Kimho-Signature")
            if (any(self.headers.get_all(h) is not None and len(self.headers.get_all(h))!=1 for h in sensitive)
                or self.headers.get_all("Transfer-Encoding") is not None or self.headers.get_all("Expect") is not None):
                self.server.firewall.record("invalid_request");return self.reply(400,{"error":"ambiguous headers or unsupported framing"})
            if not (self.path in (("/v1/status","/v1/history") if method=="GET" else ("/v1/chat","/v1/render"))
                or (method=="GET" and re.fullmatch(r"/v1/(?:render|video)/[0-9a-f]{32}",self.path))):
                self.server.firewall.record("invalid_request");return self.reply(404,{"error":"unknown route"})
            raw_length=self.headers.get("Content-Length","0")
            if not raw_length.isascii() or not raw_length.isdecimal() or len(raw_length)>8: return self.reply(400,{"error":"invalid length"})
            length=int(raw_length)
            if length>MAX_BODY or (method=="GET" and length): return self.reply(413,{"error":"invalid body size"})
            body=self.rfile.read(length) if length else b""
            if len(body)!=length:return self.reply(400,{"error":"incomplete body"})
            self._read_timer.cancel() # processing is independently bounded
            if not self.server.auth.verify(method,self.path,self.headers,body):
                self.server.firewall.record("auth_failed");return self.reply(401,{"error":"device authentication failed"})
            if method=="GET" and self.path=="/v1/status":
                return self.reply(200,{"service":"Kimho Bridge","version":"0.1.0","device":"paired","renderer":"kimhorepo.duel_movie"})
            if method=="GET" and self.path=="/v1/history":
                if self.server.history is None:return self.reply(404,{"error":"shared history inactive"})
                return self.reply(200,{"messages":self.server.history()})
            if method=="POST" and self.path=="/v1/chat":
                if not self.server.chat_gate.acquire(False): return self.reply(409,{"error":"model busy"})
                try: return self.reply(200,self.server.chat(strict_json_object(body),self.server.model_port))
                finally: self.server.chat_gate.release()
            if method=="POST" and self.path=="/v1/render":
                return self.reply(202,self.server.queue.submit(strict_json_object(body)["seconds"]))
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
    p.add_argument("--allow-peer",help="exact registered phone private IPv4; required for LAN binding")
    p.add_argument("--model-port",type=int,default=8080)
    p.add_argument("--output",type=Path,default=Path(__file__).parent/"private"/"renders")
    a=p.parse_args()
    if not 1<=a.port<=65535 or not 1<=a.model_port<=65535:p.error("invalid port")
    try:IngressPolicy.create(a.bind,a.allow_peer)
    except ValueError as exc:p.error(str(exc))
    auth=DeviceAuth(a.device_key_file.read_text(encoding="utf-8-sig").strip())
    context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);context.minimum_version=ssl.TLSVersion.TLSv1_2
    context.load_cert_chain(a.cert,a.key)
    queue=RenderQueue(a.output)
    try:server=Gateway((a.bind,a.port),auth,queue,a.model_port,allowed_peer=a.allow_peer,tls_context=context)
    except Exception:queue.close();raise
    print(f"Kimho Bridge listening on https://{a.bind}:{a.port}; one paired device.",flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close();queue.close()


if __name__=="__main__": main()
