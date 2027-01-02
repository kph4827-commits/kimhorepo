"""Explicit Korean improvement commands, independent of model generation."""
import re, unicodedata
from kimho_pc.research import classify,plan_for
from kimho_pc import maintenance,commands
from kimho_pc.phrasing import normalize_korean,numbered,topics

CHAT="채팅 답변 품질 향상"
DEFAULT=CHAT+"\n대화 맥락에서 마지막 정정 우선 반영\n웹검색 결과 중복 제거"
BULK=(CHAT,"대화 맥락에서 마지막 정정 우선 반영","웹검색 중복 URL 제거","GitHub 연결 시간 초과 안내 개선",
      "채팅 빈 메시지 오류 처리","예제 GIF 프레임 수 검사","대화 저장 시 빈 제목 처리",
      "화면 진행률 범위 검사","Android 영상 작업 상태 조회 개선","스토리 시간 경계값 검사","영상 보간 입력 범위 검증",
      "카메라 좌표 유효성 검사","영상 화질 측정의 빈 프레임 검사","scripts MP4 검증 오류 안내 개선")
def compact(value):
    return re.sub(r"\s+","",value.casefold()).rstrip(".!~ㅋㅎ")
FOLLOW=re.compile(r"(?:응|네|그래)?(?:계속|바로|지금|한번더|이어서|다시|추가|그거|그대로|아까꺼|즉시){0,6}(?:실행|진행|계속|이어서|한번더|다시해)(?:해줘|해주세요|해|하자|부탁해|줘)?")
def grouped(text):
    items=numbered(text)
    if not items:return None
    if not re.search("개선|고도화|수정|고쳐|강화|최적화|간소화",text):return None
    result=[]
    for item in items:
        if not item or len(item)>450:return None
        if maintenance.ON.fullmatch(compact(item)):continue
        if re.fullmatch(r"(?:그리고)?(?:전반적으로|전체적으로)?(?:(?:간소화|단순화)(?:및|와))?기능개선(?:이)?(?:적용(?:됩니다)?|해줘|실행)?",compact(item)):
            result.append("화면 진행률 표시 간소화")
            continue
        if not re.search("개선|고도화|수정|고쳐|강화|최적화|올려|오류|보완|향상|간소화|해줘|검증|추가|극대화|변경|단순화",item):return None
        goals=topics(item) or [item]
        try:
            for goal in goals:
                plan_for(goal)
                if goal in result:continue
                prefix,sep,detail=goal.partition(" · ")
                idx=next((i for i,prior in enumerate(result) if sep and prior.startswith(prefix+sep)),None)
                if idx is not None and len(result[idx])+len(detail)<495:result[idx]+=" / "+detail
                else:result.append(goal)
        except ValueError:return None
    return "\n".join(result) if 0<len(result)<=50 else None

def preview_selection(key,history):
    match=re.fullmatch(r"(?:미리보기|인식결과)([0-9]{1,2}(?:번?(?:,|와|과|및)[0-9]{1,2})*)번(?:만|을)?(?:실행|진행|적용)(?:해줘|해주세요|해)?",key)
    if not match:return None
    missing=("selection_error","바로 전 미리보기에서 실행할 번호를 골라 주세요. 먼저 ‘미리보기’를 누르면 대상 파일을 확인할 수 있습니다.")
    if len(history)<2:return missing
    prompt,reply=history[-2:]
    if (prompt.get("role")!="user" or reply.get("role")!="assistant" or not prompt.get("content","").startswith("/인식 ")
            or not reply.get("content","").startswith("인식 결과 · 기능개선 (실행 안 함)")):return missing
    from kimho_pc.quality import goals_for
    kind,goal=command(prompt["content"][4:],"auto",[])
    if kind!="develop":return missing
    plans=goals_for(goal)
    selected=[]
    for n in dict.fromkeys(map(int,re.findall(r"\d+",match[1]))):
        if not 1<=n<=len(plans):return missing
        task,plan=plans[n-1]
        if f"{n}. {task} → {plan.relative}" not in reply["content"].splitlines():return missing
        selected.append(task)
    return "develop","\n".join(selected)

def command(prompt,mode,history):
    if mode=="web":return mode,prompt
    text=unicodedata.normalize("NFC",prompt).strip()
    if mode in ("chat","auto") and text.startswith("/인식 "):return "inspect",text[4:].strip()
    if mode in ("chat","auto") and (re.search(r"[`“”‘’「」]|[\"']",text) and not text.startswith("/")):
        return "chat",prompt
    shortcut=commands.parse(text)
    if shortcut:return shortcut
    normalized=normalize_korean(text)
    switch=compact(normalized)
    if mode in ("auto","chat","develop"):
        if maintenance.STATUS.fullmatch(switch):return "self_status",prompt
        if maintenance.ON.fullmatch(switch):return "self_on",prompt
        if maintenance.OFF.fullmatch(switch):return "self_off",prompt
        if maintenance.RUN.fullmatch(switch):return "develop","\n".join((CHAT,*maintenance.GOALS))
        if mode=="develop" and numbered(normalized) and maintenance.activates(text):
            goals=grouped(normalized)
            if goals:return "develop",goals
    query=compact(normalized).rstrip("?？")
    if mode in ("chat","auto"):
        if re.fullmatch(r"(?:로컬)?(?:ai|인공지능)?엔진(?:상태|가동[률율]|상태확인|연결상태|점검)(?:확인|조회|보여|알려)?(?:해줘|주세요|해주세요|줘)?",query):
            return "engine_status",prompt
        if re.fullmatch(r"(?:깃허브|github|깃헙)?(?:푸시|푸쉬|전송|병합|업로드)?대기(?:목록|상태|내역)?(?:확인|조회|보여|알려)?(?:해줘|줘|주세요|해주세요)?",query):
            return "queue_status",prompt
    key=compact(normalized)
    if mode!="develop" and not key.startswith(("/개선","/기능개선","/웹")):
        if re.search(r"예를들어|하지말자|안할래|하지않아|안할거|그만|멈춰|하지마|하지말|하지않|하지는마|금지|취소|중단|중지|보류|말아줘|안해도|하지못|하지좀마|하지는말|실행하지|푸시하지|푸쉬하지|하지않고|말고|하지말아",key.replace("일치하지않으면","불일치시")):
            return "chat",prompt
        if numbered(normalized) and not re.search(r"[?？]|가능할까|있나요|방법|설명|예시|알려줘|어떻게|예를|해도돼|되나요|인가요",key):
            # A declarative numbered request can include “수정할 수 있습니다”.
            if re.search(r"극대화하세요|변경해줘|적용하세요|개선해주세요",key):
                goals=grouped(normalized)
                if goals:return "develop",goals
        if re.search(r"[?？]|예시|뜻이|무엇|하는거야|인가요|되나요|어때|가능하|가능해|해도돼|할수있|어떻게|설명해|알려줘|왜|방법|무슨뜻|되나요|되니$|어디서|하는법",key):
            return "chat",prompt
        selection=preview_selection(key,history)
        if selection:return selection
        if re.fullmatch(r"(?:깃허브|깃헙|github|깃허부)(?:푸시|푸쉬|병합)?(?:상태|테스트결과|빌드상태)(?:확인|조회)?(?:해줘|해주세요)?",key):
            return "github_status",prompt
        if re.fullmatch(r"(?:깃허브|깃헙|github)연결(?:점검|확인)?(?:해줘|해주세요)?",key):
            return "github_connect",prompt
        if re.fullmatch(r"(?:로컬)?(?:ai|인공지능)?엔진(?:재시작|다시시작|복구|재연결|다시켜)(?:해줘|줘|해주세요)?",key):
            return "recover_engine",prompt
        if re.fullmatch(r"(?:깃허브|github|깃헙)?(?:에)?(?:저장된|대기중인|대기|전체|모든|로컬)*(?:소스|변경사항|파일)?(?:전체|일괄)?(?:병합하고|병합후|병합해서|병합및|병합)?(?:푸쉬|푸시|push|전송|올려)(?:해줘|줘|주세요|해주세요|실행)?",key):
            return "publish_queue",prompt
        if FOLLOW.fullmatch(key):
            for prev in reversed(history[-12:]):
                if prev.get("role")!="user":continue
                previous=prev["content"]
                if FOLLOW.fullmatch(compact(normalize_korean(previous))):continue
                kind,goal=command(previous,"auto",[])
                if kind=="develop":return kind,goal
                break
            return "chat",prompt
        if numbered(normalized):
            goals=grouped(normalized)
            return ("develop",goals) if goals else ("chat",prompt)
        if re.search(r"(개선|고도화|최적화|강화|올려|향상|수정|고쳐|보완)(?:좀|해줘|해주세요|해|줘|부탁해|적용|실행|진행)*$",key):
            goals=topics(normalized)
            if goals and len(normalized)<=450:return "develop","\n".join(goals)
        if re.fullmatch(r"(?:응|그리고|지금)?(?:pc|피씨)?(?:프로그램)?(?:대용량|대규모|일괄|대량)(?:으로)?(?:기능|소스)?개선(?:작업)?(?:한번더|또|즉시|계속|바로|좀)*(?:시작|실행|진행|해|부탁)?(?:해줘|해봐|해주세요|줘|주세요|해)?",key):
            return "develop","\n".join(BULK)
        if re.fullmatch(r"(?:응|그리고)?(?:채팅|챗팅|쳇팅|채팅창|chat|대화|챗|쳇)(?:기능|답변|응답|인식|품질|오류|에러|이|을|좀|더)*(?:개선|고쳐|수정|강화|고도화|업그레이드|향상)(?:좀|해|줘|주세요|부탁해|진행|실행|해봐|해주라|해줄래)*",key):
            return "develop",CHAT
        if re.fullmatch(r"(?:기능|소스)개선(?:작업)?(?:계속|더|한번더|또|즉시|추가|좀)*(?:실행|진행|시작|해줘|해주세요|부탁해)*",key):
            return "develop",DEFAULT
    if mode=="develop" or text.startswith(("/","기능개선:","소스개선:")):return _command(text,mode,history)
    kind,goal=_command(normalized,mode,history)
    if kind=="chat":return kind,prompt
    if kind=="web":return classify(text)
    return kind,goal

def _command(prompt,mode,history):
    if mode=="web":return mode,prompt
    if re.fullmatch(r"(?:그리고|응)?(?:대용량|대규모|대량|일괄)(?:기능|소스)?개선(?:작업)?(?:즉시|계속)?(?:시작|실행|진행|해)(?:해줘|해봐|해주세요|줘|주세요)?",compact(prompt)):
        return "develop","\n".join(BULK)
    if mode=="develop":
        if not re.search(r"[\n;；]",prompt) and re.search(r"기능\s*개선|채팅답변 품질 향상",prompt):
            return mode,target(prompt)
        return mode,prompt
    value=compact(prompt)
    if value.startswith(("/개선","/기능개선","기능개선:","기능개선：","소스개선:")):
        kind,goal=classify(prompt)
        return kind,goal or DEFAULT
    if re.search(r"[?？]|취소|하지마|하지말|하지않|말아|실행금지|중단|중지|가능해|가능한|할수있|어떻게|왜|설명해|알려줘|예시|실행하지|안해줘|보류|방법|하지는마",value) or len(prompt)>500:
        return ("chat",prompt) if mode=="chat" or re.search("개선|실행|수정|추가",value) else classify(prompt)
    if re.match(r"^(?:응)?(?:실행|진행)해줘",value) and re.search("기능|개선|최신기능",value):
        return "develop",DEFAULT
    if re.search(r"개선|고도화|업그레이드|최적화|보완|강화",value) and re.search(r"examples|android|engine|endgine|scripts|예제|스크립트|안드로이드|기능|채팅|답변|대화|응대|웹검색|웹브라우징|영상|깃허브|github|스토리|카메라|소스|모션|오류",value):
        if re.search(r"(?:해줘|해주세요|해봐|해줄래|부탁해|부탁드려요|실행|진행|시작|적용|계속|하자|해라|해보자|해주라|해주세요|해주세용|개선|고도화|업그레이드|최적화)(?:좀|해|해줘|해주세요|해봐)?$",value):
            return "develop",target(prompt)
    return ("chat",prompt) if mode=="chat" else classify(prompt)

def target(prompt):
    value=compact(prompt)
    if value in ("채팅답변품질향상","채팅답변품질개선","채팅품질개선"):return CHAT
    if re.fullmatch(r"(?:응)?(?:채팅|대화|chat|쳇팅|채팅창)(?:기능)?(?:좀)?(?:개선|고도화|업그레이드|강화)(?:좀)?(?:해줘|해주세요|해봐|해|진행|실행|부탁해)?",value):return CHAT
    try:plan_for(prompt)
    except ValueError:return DEFAULT
    return prompt

LIVE_RULE="가능하다는 대답만 하지 말고 첫 문장에 질문의 핵심 답을 쓰세요. 해결 요청은 지금 할 일과 확인 방법을 구체적으로 제시하세요. 도구가 실행되지 않았으면 완료라고 하지 마세요."

def quality_patch(work,target):
    from kimho_pc.devtools import selection,read_source
    rel,first,last=target
    old=selection(read_source(work,rel),first,last)
    if rel!="kimho_pc/quality.py" or not old.startswith("def guidance(") or old.count("    return text")!=1:
        return None
    if LIVE_RULE in old:
        if MERGE_RULE in old:return None
        return old.replace("    return text","    if re.search('병합|푸시|push|merge',prompt,re.I):\n        text += "+repr(" "+MERGE_RULE)+"\n    return text")
    return old.replace("    return text","    text += "+repr(" "+LIVE_RULE)+"\n    return text")

MERGE_RULE="로컬 저장, 원격 전송, 테스트 통과를 구분하고 확인된 단계와 실패한 파일을 먼저 알려 주세요."
