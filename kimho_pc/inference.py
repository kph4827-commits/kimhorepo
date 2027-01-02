"""Reliable loopback-only PC inference; never send chat to an external provider."""
from __future__ import annotations
import http.client
import json
import re
import urllib.error
import urllib.request

class ChatError(RuntimeError):
    pass

class TransportError(ChatError):pass

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None

def answer_text(value):
    if not isinstance(value,str):raise ChatError("AI가 답변 내용을 반환하지 않았습니다.")
    # Ignore hidden reasoning, including an unmatched closing marker.
    value=re.sub(r"(?is)<think>.*?</think>","",value).strip()
    if "</think>" in value.lower():
        value=re.split(r"(?i)</think>",value)[-1].strip()
    if not value or "<think>" in value.lower():raise ChatError("AI가 제한시간/토큰 안에 최종 답변을 생성하지 못했습니다.")
    return value

def local_chat(body,port,*,opener=None,timeout=300,max_tokens=1536):
    if type(port) is not int or not 1<=port<=65535:raise ChatError("로컬 AI 연결이 준비되지 않았습니다.")
    if not isinstance(body,dict):raise ValueError("Invalid messages")
    messages=body.get("messages")
    if not isinstance(messages,list) or not 1<=len(messages)<=14:raise ValueError("Invalid messages")
    if any(not isinstance(m,dict) or m.get("role") not in ("system","user","assistant") or not isinstance(m.get("content"),str) or len(m["content"])>16000 for m in messages):raise ValueError("Invalid messages")
    if any(not m["content"].translate({0x200b:None,0xfeff:None,0x2060:None}).strip() for m in messages):
        raise ValueError("빈 메시지는 전송할 수 없습니다.")
    # Disable Qwen thinking at the chat template and reserve the output budget for final text.
    payload={"model":"local","messages":messages,"max_tokens":max_tokens,"temperature":0.3,
             "stream":False,"chat_template_kwargs":{"enable_thinking":False}}
    req=urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions",data=json.dumps(payload,ensure_ascii=False).encode("utf-8"),headers={"Content-Type":"application/json"})
    opener=opener or urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect()).open
    try:
        with opener(req,timeout=timeout) as response:raw=response.read(1024*1024+1)
        if len(raw)>1024*1024:raise ChatError("AI 응답 크기 초과")
        result=json.loads(raw)
        answer=answer_text(result["choices"][0]["message"].get("content"))
        if result["choices"][0].get("finish_reason")=="length":answer+="\n\n[답변 길이 제한에 도달했습니다. 이어서 설명해 달라고 요청하세요.]"
    except urllib.error.HTTPError as exc:
        raise (TransportError if exc.code in (408,429,502,503,504) else ChatError)(f"로컬 AI HTTP 오류 ({exc.code}). 모델 연결을 점검하세요.") from exc
    except (TimeoutError,ConnectionError,urllib.error.URLError,http.client.IncompleteRead,http.client.RemoteDisconnected) as exc:
        raise TransportError("로컬 AI 연결 또는 응답 제한시간 초과. 엔진 복구 후 다시 시도하세요.") from exc
    except (KeyError,IndexError,TypeError,json.JSONDecodeError) as exc:
        raise ChatError("로컬 AI 응답 형식 오류") from exc
    if len(answer)>16000:raise ChatError("AI 응답 크기 초과")
    return {"choices":[{"message":{"role":"assistant","content":answer}}]}
