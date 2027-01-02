"""Chat shortcuts. Only complete commands run, never partial matches in prose."""
import re
import unicodedata

CATALOG=[
 ("자체개선 최적화","자동 개발·충돌 복구·AI 미리 준비·핵심 답변 켜기"),
 ("GitHub 연속개선","병합과 연결 오류 안내 개선"),
 ("연속개선 시작","답변·채팅 인식·엔진 점검 3건"),
 ("연속개선 5개","앞에서부터 5건 순서대로 실행"),
 ("연속개선 전체","기본 3건과 AI 개발 14건"),
 ("채팅 연속개선","채팅 인식·맥락·답변 개선"),
 ("영상 연속개선","스토리·보간·카메라·화질 개선"),
 ("연속개선 상태","진행 중인 목표와 남은 목록"),
 ("작업 목록","현재 작업과 남은 번호 확인"),
 ("작업 추가: 영상 화질 개선","진행 또는 일시정지 중 뒤에 추가 · 여러 건은 세미콜론으로 구분"),
 ("대기 3번 먼저","목록 번호를 지정해 우선 처리"),
 ("대기 3번 제외","목록에서만 제외 · 파일 유지"),
 ("최근 결과","이번 실행의 최근 처리 결과 5건"),
 ("실패 내역","실패한 목표 전체 확인"),
 ("연속개선 멈춰","현재 항목을 마친 후 일시정지"),
 ("연속개선 재개","중단 지점부터 이어서 실행"),
 ("실패만 재시도","실패한 항목만 다시 실행"),
 ("/인식 연속개선 전체","실행 전 대상 파일 미리보기"),
 ("자체 기능개선 활성화","자동 개발과 로컬 저장 켜기"),
 ("자체 기능개선 실행","기본 3건을 지금 점검"),
 ("자체 기능개선 끄기","검토 후 저장으로 전환"),
 ("자체 기능개선 상태","자동 저장 및 GitHub 공유 상태"),
 ("AI 엔진 상태","요청 성공률과 복구 횟수"),
 ("엔진 복구","저장된 모델로 다시 시작"),
 ("전송 대기 목록","로컬 저장본 확인"),
 ("병합 사전 검사","전송 없이 대기 파일과 GitHub 소스 대조"),
 ("전체 병합 후 푸시","검토 후 GitHub에 전송"),
 ("GitHub 상태","최근 커밋의 테스트 확인"),
 ("/웹 파이썬","공개 자료 검색"),
 ("명령어","채팅 명령 전체 안내"),
]
HELP="사용 가능한 명령어\n"+"\n".join(f"{name}  ·  {desc}" for name,desc in CATALOG)+(
    "\n\n직접 지정하려면 ‘연속개선: 채팅 인식 개선; 웹검색 결과 개선’처럼 입력하세요. "
    "기본 목록은 1~17개, 직접 입력은 최대 50개입니다. 기본 3건 외에는 로컬 AI가 필요할 수 있습니다. "
    "목록을 마치면 자동 종료하며 반복 예약은 만들지 않습니다.")
def key(text):
    return re.sub(r"\s+","",unicodedata.normalize("NFKC",text).casefold()).removeprefix("/").rstrip("!.~")

LIVE={"guide","report","pause","queue","append","priority","exclude","results","failures"}

def control(text):
    value=key(text)
    if re.fullmatch(r"(?:왜실패했어[?]?|(?:오류|에러|실패)(?:기록|원인|이유|내용|메세지|메시지|내역)(?:좀)?(?:확인|보여|알려)?(?:해줘|주세요|줘|해주세요)?[?]?)",value):return "failures"
    if re.fullmatch(r"(?:이전|기존)?(?:실패한|실패했던|실패된|실패|안된)(?:거|것|항목|작업|파일|부분|것들|거들)(?:들)?(?:만)?(?:다시|재)(?:해줘|돌려줘|시작|실행|시도|진행|처리)(?:해줘|해주세요|줘)?",value):return "retry"
    if value in ("작업목록","작업목록보여줘","대기작업","대기작업목록","다음작업","작업순서","queue"):return "queue"
    if value in ("최근결과","작업결과","개선결과","최근작업결과"):return "results"
    if value in ("실패목록","실패내역","실패한작업","실패작업목록"):return "failures"
    if value.startswith(("작업추가:","다음작업추가:")):return "append"
    move=re.fullmatch(r"대기[0-9]{1,2}번(먼저|우선|제외)(?:해줘|해주세요)?",value)
    if move:return "exclude" if move[1]=="제외" else "priority"
    if value in ("명령어도움말","사용법","도움말","명령","명령어","명령어목록","명령어보여줘","명령어알려줘","사용가능한명령어","명령목록","help","commands"):
        return "guide"
    if re.fullmatch(r"(?:(?:연속|자동|기능)?개선|작업)?(?:진행상황|진행현황|진행상태|현황|상태|남은작업|남은목록)(?:확인|보여|알려)?(?:해줘|줘)?[?]?",value):
        return "report"
    if re.fullmatch(r"(?:(?:연속|자동|기능)?개선|작업)?(?:일시정지|일시중지|중지|중단|정지|멈춰|그만)(?:해줘|해주세요|줘)?",value):
        return "pause"
    if re.fullmatch(r"(?:(?:연속|기능)?개선|작업|남은작업)?(?:재개|이어서실행|이어하기|이어서진행|계속하기)(?:해줘|해주세요)?",value):
        return "resume"
    if re.fullmatch(r"(?:연속개선)?실패(?:한)?(?:작업|항목|목표)?(?:만)?(?:재시도|다시실행)(?:해줘|해주세요)?",value):
        return "retry"
    return None

def parse(text):
    from kimho_pc import intent,maintenance
    from kimho_pc.phrasing import normalize_korean
    if ":" not in text and "：" not in text:
        text=normalize_korean(text)
    kind=control(text)
    if kind:return kind,""
    value=key(text)
    if re.fullmatch(r"(?:(?:깃허브|깃헙|github|git))?(?:로컬)?(?:소스|파일)?(?:병합|전송|업로드)(?:보류|실패|오류)?(?:사전검사|미리보기|원인확인|진단|점검|검사)(?:해줘|해주세요|해봐|좀)?",value):return "merge_check",""
    if re.fullmatch(r"(?:깃허브|깃헙|github|git)(?:의)?(?:빌드|연결|커밋|작업|동기화)?(?:현황|상태|결과)(?:좀)?(?:확인|조회|알려|보여)?(?:해줘|줘|주세요|해주세요)?[?]?",value):return "github_status",""
    if re.fullmatch(r"(?:로컬|내pc)(?:에서만든|에저장한|저장된)?(?:수정안|소스|파일|변경내용)(?:을|를)?(?:전부|모두|다)?(?:깃허브에|github에)?(?:병합해서전송|병합후푸시|합쳐서올려|병합하고올려)(?:줘|해줘|주세요|해주세요)?",value):return "publish_queue",""
    if re.fullmatch(r"(?:자체|자동)(?:기능)?개선(?:설정)?최적화(?:해줘|해주세요|실행)?",value):
        return "optimize",""
    if re.fullmatch(r"(?:github|git|깃)(?:소스)?(?:연속개선|연속기능개선)(?:시작|실행|진행|해줘|해주세요)?",value):
        return "develop","GitHub 소스 병합 · 독립적인 변경 검사 개선\n"+intent.BULK[3]
    if re.fullmatch(r"(?:전체|전부|모두)연속(?:기능)?개선(?:시작|실행|진행|해줘|해주세요)?",value):
        value="연속개선전체"
    if re.fullmatch(r"(?:채팅창|채팅)(?:에|에서)?(?:할수있는)?명령(?:어)?(?:기능)?(?:기타등등)?연속개선(?:실행|시작|해줘)?",value):
        value="채팅연속개선"
    direct=re.fullmatch(r"/?연속\s*개선\s*[:：]\s*(.+)",text,re.S)
    if direct:
        items=direct[1].strip()
        if re.search(r"하지\s*(마|말)|취소|중지|중단|금지|보류|[?？]",items):return "chat",text
        return "develop",items
    if re.fullmatch(r"연속(?:기능)?개선(?:채팅|영상)(?:시작|실행)?",value):
        value=("채팅" if "채팅" in value else "영상")+"연속개선"
    match=re.fullmatch(r"(채팅|영상)?연속(?:기능)?개선(?:작업)?(전체|[0-9]+(?:개|건|회)?)?(?:시작|진행|실행|계속)?(?:해줘|해주세요|해봐|부탁해)?",value)
    if not match:return None
    category,amount=match.groups()
    bulk=intent.BULK
    basic=(intent.CHAT,*maintenance.GOALS)
    if category=="영상":choices=bulk[9:13]
    elif category=="채팅":choices=(intent.CHAT,maintenance.RECOGNITION,bulk[1],bulk[4])
    else:choices=basic+("GitHub 소스 병합 · 독립적인 변경 검사 개선",)+bulk[1:]
    n=len(choices) if category or amount=="전체" else len(basic)
    if amount and amount!="전체":n=int(amount.rstrip("개건회")) if len(amount)<=4 else 0
    if not 1<=n<=len(choices):
        return "selection_error",f"이 목록에서는 1~{len(choices)}개를 선택하세요. ‘/인식 연속개선 전체’로 먼저 확인할 수 있습니다."
    return "develop","\n".join(choices[:n])
