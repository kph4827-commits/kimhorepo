"""Bounded public web research and deterministic chat-development routing."""
from __future__ import annotations
import base64
import json
import re
import urllib.parse
import urllib.request
from dataclasses import dataclass
from html.parser import HTMLParser
from kimho_pc.knowledge import lookup_wikipedia
from kimho_pc.runtime import public_tls_context

MAX_JSON=512*1024
API="https://api.github.com"
LICENSES={"MIT","Apache-2.0","BSD-2-Clause","BSD-3-Clause","ISC"}
REPO_NAME=re.compile(r"[A-Za-z0-9_.-]{1,100}/[A-Za-z0-9_.-]{1,100}\Z")

@dataclass(frozen=True)
class Source:
    title: str
    excerpt: str
    url: str
    kind: str
    license: str=""

@dataclass(frozen=True)
class Research:
    sources: tuple[Source,...]
    errors: tuple[str,...]=()

class StopRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*_args,**_kwargs):raise ValueError("예상하지 못한 리디렉션 차단")

def open_public(request,timeout):
    parsed=urllib.parse.urlsplit(request.full_url)
    if parsed.scheme!="https" or parsed.netloc!="api.github.com":raise ValueError("허용되지 않은 연구 API")
    opener=urllib.request.build_opener(StopRedirect(),urllib.request.HTTPSHandler(context=public_tls_context()))
    return opener.open(request,timeout=timeout)

def get_json(path,opener=open_public):
    if not (path.startswith("/search/repositories?") or re.fullmatch(r"/repos/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/readme",path)):raise ValueError("허용되지 않은 API 경로")
    request=urllib.request.Request(API+path,headers={"User-Agent":"KimhoAI-PC/0.1.6","Accept":"application/vnd.github+json","Accept-Encoding":"identity"})
    with opener(request,15) as response:raw=response.read(MAX_JSON+1)
    if len(raw)>MAX_JSON:raise ValueError("웹 응답 크기 초과")
    obj=json.loads(raw)
    if not isinstance(obj,dict):raise ValueError("웹 응답 형식 오류")
    return obj

def clean(text,limit):
    if not isinstance(text,str):return ""
    return " ".join(re.sub(r"[\x00-\x1f\x7f]"," ",text).split())[:limit]

def github_search(query,opener=open_public):
    # Only explicit keywords. Search qualifiers/URLs cannot override the public scope.
    words=re.findall(r"[\w.+-]+",query,flags=re.UNICODE)[:12]
    if not words:return []
    term=" ".join(words)[:180]
    params=urllib.parse.urlencode({"q":term+" is:public archived:false license:mit","sort":"stars","order":"desc","per_page":3})
    obj=get_json("/search/repositories?"+params,opener)
    items=obj.get("items")
    if not isinstance(items,list):raise ValueError("GitHub 공개 검색 형식 오류")
    found=[]
    for item in items[:3]:
        if not isinstance(item,dict) or item.get("private") is not False or item.get("archived") is not False:continue
        name=item.get("full_name")
        if not isinstance(name,str) or not REPO_NAME.fullmatch(name) or any(p in (".","..") for p in name.split("/")):continue
        license=item.get("license")
        spdx=license.get("spdx_id") if isinstance(license,dict) else None
        if spdx not in LICENSES:continue
        expected="https://github.com/"+name
        if item.get("html_url")!=expected:continue
        description=clean(item.get("description"),240)
        found.append(Source(name,description or "공개 저장소 메타데이터",expected,"GitHub",spdx))
    return found

def read_readme(source,opener=open_public):
    """Read one public README in bounded form, not source code or executables."""
    if source.kind!="GitHub" or source.license not in LICENSES or not REPO_NAME.fullmatch(source.title) or source.url!="https://github.com/"+source.title:raise ValueError("검증되지 않은 저장소")
    obj=get_json("/repos/"+source.title+"/readme",opener)
    encoded=obj.get("content")
    if obj.get("encoding")!="base64" or not isinstance(encoded,str) or len(encoded)>MAX_JSON:
        raise ValueError("README 형식을 지원하지 않습니다.")
    raw=base64.b64decode("".join(encoded.split()),validate=True)
    if len(raw)>200_000:raise ValueError("README가 너무 큽니다.")
    # Remove fenced code, badges/links and HTML; never interpret it as commands.
    value=raw.decode("utf-8",errors="replace")
    value=re.sub(r"```[\s\S]*?```|~~~[\s\S]*?~~~"," ",value)
    value=re.sub(r"!\[[^\]]*\]\([^\)]*\)"," ",value)
    value=re.sub(r"<[^>]{1,300}>"," ",value)
    value=clean(value,450)
    return Source(source.title+" README",value or source.excerpt,source.url+"#readme","GitHub README",source.license)

# Fixed documentation routes: never follow URLs or instructions found in pages.
from kimho_pc.areas import TARGETS
DOCS={
    **{p:"https://docs.python.org/3/library/argparse.html" for p in TARGETS if p.startswith("examples/")},
    "scripts/verify_mp4.py":"https://docs.python.org/3/library/subprocess.html",
    "scripts/verify_animation.py":"https://pillow.readthedocs.io/en/stable/reference/Image.html",
    "kimho_android/bridge/server.py":"https://docs.python.org/3/library/threading.html",
    "kimho_pc/quality.py":"https://docs.python.org/3/library/re.html",
    "kimho_pc/web_app.py":"https://docs.python.org/3/library/http.server.html",
    "kimho_pc/inference.py":"https://docs.python.org/3/library/urllib.request.html",
    "kimho_pc/research.py":"https://docs.python.org/3/library/html.parser.html",
    "kimho_pc/github_sync.py":"https://docs.python.org/3/library/json.html",
    "video_engine/camera.py":"https://docs.python.org/3/library/math.html",
    "video_engine/storyboard.py":"https://docs.python.org/3/library/dataclasses.html",
    "video_engine/interpolation.py":"https://numpy.org/doc/stable/reference/generated/numpy.mean.html",
    "video_engine/quality_gate.py":"https://numpy.org/doc/stable/reference/generated/numpy.mean.html",
    "kimho_pc/knowledge.py":"https://docs.python.org/3/library/urllib.request.html",
    "kimho_pc/conversations.py":"https://docs.python.org/3/library/sqlite3.html",
    "kimho_pc/desktop.py":"https://docs.python.org/3/library/tkinter.html",
    "kimho_pc/diagnostics.py":"https://docs.python.org/3/library/logging.html",
    "kimho_pc/tests/test_knowledge.py":"https://docs.python.org/3/library/unittest.html",
}
MAX_HTML=2*1024*1024

class Paragraphs(HTMLParser):
    """Extract visible prose, not scripts, menus, code blocks or links."""
    ignored={"script","style","nav","header","footer","pre","noscript","svg","aside"}
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocked=[];self.capture=False;self.parts=[];self.rows=[]
    def handle_starttag(self,tag,attrs):
        if tag in self.ignored:self.blocked.append(tag)
        elif tag=="p" and not self.blocked:self.capture=True;self.parts=[]
    def handle_endtag(self,tag):
        if self.blocked:
            if self.blocked[-1]==tag:self.blocked.pop()
            return
        if tag=="p" and self.capture:
            row=clean("".join(self.parts),350)
            if len(row)>=45 and len(self.rows)<30:self.rows.append(row)
            self.capture=False;self.parts=[]
    def handle_data(self,data):
        if self.capture and not self.blocked and len(self.parts)<100:self.parts.append(data[:1000])

def open_document(request,timeout):
    if request.full_url not in DOCS.values():raise ValueError("허용되지 않은 기술 문서")
    return urllib.request.build_opener(StopRedirect(),urllib.request.HTTPSHandler(context=public_tls_context())).open(request,timeout=timeout)

def read_document(url,opener=open_document):
    if url not in DOCS.values():raise ValueError("허용되지 않은 기술 문서")
    req=urllib.request.Request(url,headers={"User-Agent":"KimhoAI-PC/0.1.6","Accept":"text/html","Accept-Encoding":"identity"})
    with opener(req,15) as response:
        raw=response.read(MAX_HTML+1)
    if len(raw)>MAX_HTML:raise ValueError("기술 문서 크기 초과")
    parser=Paragraphs();parser.feed(raw.decode("utf-8",errors="replace"));parser.close()
    if not parser.rows:raise ValueError("문서 본문 없음")
    return Source(urllib.parse.urlsplit(url).path.rsplit("/",1)[-1].removesuffix(".html")," ".join(parser.rows)[:600],url,"공식 기술 문서")

def research(query,*,technical=False,wiki=lookup_wikipedia,github=github_search,readme=read_readme,document=None,read_doc=read_document):
    query=query.strip()
    if not 1<=len(query)<=200:raise ValueError("검색어는 1~200자입니다.")
    sources=[];errors=[]
    if document:
        try:sources.append(read_doc(document))
        except Exception:errors.append("공식 기술 문서 조회 실패")
    # One GitHub search + at most one README; no login/API token.
    try:
        if technical:
            repos=github(query);sources.extend(repos)
            if not repos:errors.append("공개 MIT 저장소 검색 결과 없음")
            if repos:
                try:sources.append(readme(repos[0]))
                except Exception:errors.append("GitHub README 조회 실패 (저장소 검색 결과는 유지)")
    except Exception:errors.append("GitHub 공개 검색 실패 또는 호출 한도 초과")
    try:
        lang="ko" if re.search(r"[가-힣]",query) else "en"
        sources.extend(Source(r.title,r.excerpt,r.url,"위키백과","CC BY-SA") for r in wiki(query,lang))
    except Exception:errors.append("위키백과 조회 실패")
    unique={}
    for source in sources:
        parsed=urllib.parse.urlsplit(source.url)
        host=parsed.netloc.lower()
        if parsed.scheme.lower()=="https":host=host.removesuffix(":443")
        if parsed.scheme.lower()=="http":host=host.removesuffix(":80")
        key=(parsed.scheme.lower(),host,parsed.path or "/",parsed.query)
        unique.setdefault(key,source)
    return Research(tuple(unique.values())[:7],tuple(errors))

def source_text(result):
    if not result.sources:
        return "공개 자료를 찾지 못했습니다. 검색어를 변경하거나 잠시 후 재시도하세요." + ("\n"+"\n".join(result.errors) if result.errors else "")
    rows=[]
    for i,source in enumerate(result.sources,1):
        rows.append(f"[{i}] {source.title} · {source.kind} {source.license}\n{source.excerpt}\n{source.url}")
    if result.errors:rows.append("일부 조회 제한: "+" / ".join(result.errors))
    return "\n\n".join(rows)

def prompt_reference(result):
    # Small, bounded metadata and README excerpts. No arbitrary URLs or code execution.
    rank={"라이브러리 API":-1,"공식 기술 문서":0,"GitHub README":1,"GitHub":2,"위키백과":3}
    ordered=sorted(result.sources,key=lambda s:rank.get(s.kind,4))
    return "\n".join(f"[{s.kind} {s.license}] {s.title}: {s.excerpt[:230]} ({s.url})" for s in ordered[:4])[:1050]

@dataclass(frozen=True)
class Plan:
    relative: str
    preferred: tuple[str,...]
    query: str

# Developer commands deliberately restrict auto-selection to reviewed source areas.
PLANS=(
    (("github","깃허브","git 연동"),Plan("kimho_pc/github_sync.py",("ci_status",),"github actions api python")),
    (("웹브라우징","웹검색","웹 검색","웹조회"),Plan("kimho_pc/research.py",("research",),"python html parser")),
    (("카메라","camera"),Plan("video_engine/camera.py",("camera_view",),"camera animation")),
    (("스토리","storyboard","스토리보드"),Plan("video_engine/storyboard.py",("shot_at",),"storyboard")),
    (("보간","모션","interpolation","motion"),Plan("video_engine/interpolation.py",("interpolate_flow","interpolate","blend"),"frame interpolation")),
    (("영상","애니메이션","렌더","전투","화질","video","animation"),Plan("video_engine/quality_gate.py",("inspect_frames",),"video quality")),
    (("위키","검색","wikipedia","search"),Plan("kimho_pc/knowledge.py",("lookup_wikipedia",),"wikipedia api")),
    (("채팅","chat","대화 기능","응답"),Plan("kimho_pc/inference.py",("local_chat",),"llama cpp chat completions")),
    (("대화","기록","conversation"),Plan("kimho_pc/conversations.py",("save","load","validate_history"),"sqlite")),
    (("브라우저","ui","화면","디자인","인터페이스"),Plan("kimho_pc/web_app.py",("state","download_progress"),"python local web server")),
    (("복구","진단","오류","안정","diagnostic","recovery"),Plan("kimho_pc/diagnostics.py",("inspect_installation",),"python diagnostics")),
    (("테스트","test","검증"),Plan("kimho_pc/tests/test_knowledge.py",("test_",),"unittest")),
)

def plan_for(goal):
    from kimho_pc.areas import resolve,TARGETS
    clean_goal=re.sub(r"\s+","",goal.casefold())
    if clean_goal.startswith(("github소스병합","자동병합","병합오류")):
        return Plan("kimho_pc/merge_text.py",("disjoint",),"python difflib SequenceMatcher")
    if clean_goal.startswith(("채팅인식","채팅명령인식","명령어인식")):
        return Plan("kimho_pc/phrasing.py",("normalize_korean",),"python unicodedata normalize")
    if clean_goal.startswith(("ai엔진","인공지능엔진")):
        return Plan("kimho_pc/web_app.py",("responsive",),"python localhost health check")
    path=resolve(goal)
    if path:
        function,query=TARGETS[path]
        return Plan(path,(function,),query)
    norm=goal.casefold()
    # A research instruction is often a method, not the requested edit target.
    focus=re.sub(r"웹\s*(?:브라우징|검색|조회)(?:을|을 통해|해서|하여)?", " ", norm)
    if re.search(r"영상|보간|모션|스토리|카메라|채팅|답변|깃허브|위키",focus):norm=focus
    if re.search("답변|말투|응대|대화 맥락|채팅 품질",norm):
        return Plan("kimho_pc/quality.py",("recent",) if "맥락" in norm else ("guidance",),"conversational ai python")

    for keys,plan in PLANS:
        if any(k in norm for k in keys):return plan
    raise ValueError("개선 대상이 불명확합니다. 영상·카메라·스토리·채팅·예제·Android·스크립트·UI·진단·테스트 중 구체적으로 지정하세요.")

def classify(prompt):
    value=prompt.strip()
    if value.casefold() in ("/github 연결","github 연결 확인","깃허브 연결 확인"):return "github_connect",value
    if value.casefold() in ("/github 상태","github 상태","깃허브 상태","github 테스트 결과"):return "github_status",value
    for prefix in ("/웹검색","/웹","웹검색:","웹검색：","웹브라우징:","인터넷검색:"):
        if value.startswith(prefix):return "web",value[len(prefix):].strip()
    for prefix in ("/기능개선","/개선","기능개선:","기능개선：","소스개선:"):
        if value.startswith(prefix):return "develop",value[len(prefix):].strip()
    if re.search(r"(?:수정|고쳐|개선|보완|강화|최적화|추가|고도화)\s*(?:해)?\s*(?:줘|주세요)[.!]?$",value) and re.search("예제|스크립트|안드로이드|android|examples|engine|scripts|채팅|웹검색|응대|답변 기능|깃허브|영상|스토리|카메라|기능",value):
        return "develop",value
    # Only clear natural-language imperative requests, not discussion/questions.
    if re.search(r"(?:기능\s*개선|소스\s*개선|기능\s*고도화|개선)\s*(?:해\s*줘|해\s*주세요|실행해\s*줘)\s*[.!]?$",value):
        return "develop",value
    if re.search(r"(?:웹\s*검색|인터넷\s*검색)\s*(?:해\s*줘|해\s*주세요)\s*[.!]?$",value):
        return "web",re.sub(r"(?:웹\s*검색|인터넷\s*검색)\s*(?:해\s*줘|해\s*주세요)\s*[.!]?$","",value).strip()
    natural=re.fullmatch(r"(?:웹|인터넷)에서\s+(.+?)\s*(?:검색|찾아)(?:해\s*)?(?:줘|주세요)[.!]?",value)
    if natural:return "web",natural.group(1).strip()
    return "chat",value

def pick_target(root,plan):
    from kimho_pc.devtools import read_source,function_ranges
    ranges=function_ranges(read_source(root,plan.relative))
    if not ranges:raise ValueError("자동 선택 가능한 작은 함수가 없습니다. 소스 개발 메뉴에서 범위를 선택하세요.")
    for wanted in plan.preferred:
        for name,first,last in ranges:
            if wanted==name.split(" · ",1)[0] or (wanted.endswith("_") and name.startswith(wanted)):return plan.relative,first,last
    raise ValueError("개선할 지정 함수가 현재 소스에서 확인되지 않았습니다. 소스 개발 메뉴에서 범위를 선택하세요.")
