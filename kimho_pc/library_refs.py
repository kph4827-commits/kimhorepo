"""Select public API references locally. Never transmit source or user prompts."""
import ast,re,urllib.request
from functools import lru_cache
from kimho_pc.research import Source,Research,Paragraphs,MAX_HTML,StopRedirect,public_tls_context,clean

# module, official page, API, task keywords, locally authored usage pattern
CATALOG=[
 ("cv2","dc/d6b/group__video__track","calcOpticalFlowFarneback","광류 모션 opticalflow","cv2.calcOpticalFlowFarneback(prev, next_frame, flow, *params)"),
 ("cv2","da/d54/group__imgproc__transform","remap","워핑 경계값 재매핑","cv2.remap(src, map_x, map_y, interpolation)"),
 ("numpy","numpy.clip","clip","범위 제한 클리핑 오버플로 픽셀","np.clip(values, low, high)"),
 ("numpy","numpy.interp","interp","보간 모션 interpolation","np.interp(x, xp, fp)"),
 ("numpy","numpy.isfinite","isfinite","nan 무한 유효","np.isfinite(values).all()"),
 ("numpy","numpy.mean","mean","평균 화질 노이즈","np.mean(frame, dtype=np.float64)"),
 ("PIL","Image","resize","리사이즈 축소 해상도 pillow","image.resize(size, Image.Resampling.LANCZOS)"),
 ("PIL","ImageFilter","GaussianBlur","블러 흐림","image.filter(ImageFilter.GaussianBlur(radius))"),
 ("math","math","isfinite","시간 음수 좌표","math.isfinite(value)"),
 ("math","math","isclose","정밀 오차 카메라","math.isclose(a, b, abs_tol=epsilon)"),
 ("bisect","bisect","bisect_right","스토리 구간 타임라인 탐색","bisect.bisect_right(sorted_times, t)"),
 ("sqlite3","sqlite3","execute","검색 쿼리 기억","cursor.execute(sql, params)"),
 ("sqlite3","sqlite3","executemany","저장 일괄 기록","cursor.executemany(sql, rows)"),
 ("re","re","sub","응대 말투 답변 공백","re.sub(pattern, replacement, text)"),
 ("collections","collections","deque","맥락 히스토리 대화","collections.deque(history, maxlen=n)"),
 ("urllib","urllib.request","urlopen","시간초과 타임아웃 연결 응답","urllib.request.urlopen(request, timeout=seconds)"),
 ("json","json","loads","github 깃허브 채팅 json","json.loads(text)"),
 ("html","html.parser","handle_data","웹검색 웹브라우징 본문","HTMLParser.handle_data(self, data)"),
 ("logging","logging","warning","진단 오류","logger.warning(message)"),
 ("unittest","unittest","assertRaises","테스트 예외","self.assertRaises(Error, fn, arg)"),
 ("time","time","monotonic","진행률 속도 화면","time.monotonic()"),
]
def url_for(item):
    mod,page=item[:2]
    if mod=="cv2":return "https://docs.opencv.org/4.13.0/"+page+".html"
    if mod=="numpy":return "https://numpy.org/doc/stable/reference/generated/"+page+".html"
    if mod=="PIL":return "https://pillow.readthedocs.io/en/stable/reference/"+page+".html"
    return "https://docs.python.org/3/library/"+page+".html"

def choose(goal,source,selected):
    imports=set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node,ast.Import):imports.update(a.name.split('.')[0] for a in node.names)
        if isinstance(node,ast.ImportFrom) and node.module:imports.add(node.module.split('.')[0])
    ranked=[]
    for item in CATALOG:
        mod,page,api,keys,_=item
        called=bool(re.search(r'\b'+api+r'\b',selected))
        hits=sum(k.lower() in goal.lower() for k in keys.split())
        named=bool(re.search(r'\b'+api+r'\b',goal,re.I))
        if hits or named or called or mod in imports:
            ranked.append((12*named+5*hits+3*called+2*(mod in imports),item))
    return [row for score,row in sorted(ranked,key=lambda x:-x[0])[:2]]

class Sections(Paragraphs):
    def __init__(self):
        super().__init__();self.section="";self.entries=[]
    def handle_starttag(self,tag,attrs):
        if tag=="dt" and not self.blocked:self.section=dict(attrs).get("id") or ""
        if tag=="div" and "memitem" in (dict(attrs).get("class") or "").split():self.section=""
        if tag=="td" and "memname" in (dict(attrs).get("class") or "").split():self.in_name=True
        super().handle_starttag(tag,attrs)
    def handle_data(self,data):
        if getattr(self,"in_name",False):
            symbol=re.search(r"cv::(calcOpticalFlowFarneback|remap)\b",data)
            if symbol:self.section="cv2."+symbol.group(1)
        super().handle_data(data)
    def handle_endtag(self,tag):
        if tag=="td":self.in_name=False
        super().handle_endtag(tag)
        if self.rows:
            self.entries.append((self.section,self.rows.pop()))

@lru_cache(maxsize=12)
def fetch(url):
    if url not in {url_for(x) for x in CATALOG}:raise ValueError("unsupported library")
    opener=urllib.request.build_opener(StopRedirect(),urllib.request.HTTPSHandler(context=public_tls_context()))
    req=urllib.request.Request(url,headers={"User-Agent":"KimhoAI-PC/0.2.1","Accept-Encoding":"identity"})
    with opener.open(req,timeout=9) as r:raw=r.read(MAX_HTML+1)
    if len(raw)>MAX_HTML:raise ValueError("oversize")
    return raw

def lookup(item,reader=fetch):
    mod,page,api,_,pattern=item
    url=url_for(item)
    parser=Sections();parser.feed(reader(url).decode("utf8","replace"));parser.close()
    rows=[(key,text) for key,text in parser.entries if key.split(".")[-1]==api]
    if not rows:rows=[("",text) for _,text in parser.entries if re.search(r"\b"+api+r"\b",text,re.I)]
    if not rows:raise ValueError("API section unavailable")
    key,body=rows[0]
    if mod!="cv2" and re.fullmatch(r"[a-zA-Z0-9_.]+",key):url+="#"+key
    return Source(page if mod=="numpy" else ("cv2" if mod=="cv2" else page)+"."+api,pattern+" · "+clean(body,175),url,"라이브러리 API",{"cv2":"Apache-2.0","numpy":"BSD-3-Clause","PIL":"Pillow (HPND)"}.get(mod,"PSF"))

def augment(found,goal,source,selected,reader=fetch):
    refs=[];errors=list(found.errors)
    for item in choose(goal,source,selected):
        try:refs.append(lookup(item,reader))
        except Exception:errors.append(item[2]+" 문서 확인 실패")
    return Research(tuple(refs)+found.sources,tuple(errors))
