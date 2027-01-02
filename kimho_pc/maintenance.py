"""Bounded, repeatable maintenance tasks that also work without a model."""
import re
from kimho_pc.devtools import read_source,selection
from kimho_pc.phrasing import normalize_korean,numbered

RECOGNITION="채팅 인식 · 자주 틀리는 명령어 표기 보완"
ENGINE="AI 엔진 응답 점검 · 일시적 연결 오류 처리"
GOALS=(RECOGNITION,ENGINE)
SWITCH=r"(?:(?:자체|자동|스스로)(?:기능개선|개발|개선)|기능자체개선)"
ON=re.compile(SWITCH+r"(?:을|를)?(?:활성화|켜기|켜|사용설정|on)(?:하기위한조치|조치|해줘|해주세요|줘|주세요)?")
OFF=re.compile(SWITCH+r"(?:을|를)?(?:비활성화|끄기|꺼|해제|off)(?:조치|해줘|해주세요|줘|주세요)?")
STATUS=re.compile(SWITCH+r"(?:상태|설정|활성화여부)(?:점검|확인|조회|알려|보여)?(?:해줘|줘|주세요)?[?？]?")
RUN=re.compile(SWITCH+r"(?:을|를)?(?:활성화하고|켜고|활성화후)?(?:지금|즉시|한번|바로)?(?:실행|시작|진행)(?:해줘|해|해주세요|줘)?")
def key(text):
    return re.sub(r"\s+","",text.casefold()).rstrip(".!~")
def activates(text):
    normalized=normalize_korean(text)
    compact=key(normalized)
    if RUN.fullmatch(compact) and any(x in compact for x in ("활성화하고","활성화후","켜고")):return True
    return any(ON.fullmatch(key(item)) for item in numbered(normalized))

def patch(work,target,goal):
    rel,a,b=target
    original=selection(read_source(work,rel),a,b)
    if goal==RECOGNITION and rel=="kimho_pc/phrasing.py":
        anchor="    return value.strip()"
        rule='    value=re.sub(r"기능개션|기능계선|기능개산|기능개선좀요","기능개선",value)'
        if rule in original:return None
        if original.startswith("def normalize_korean(") and original.count(anchor)==1:
            return original.replace(anchor,rule+"\n"+anchor)
    if goal==ENGINE and rel=="kimho_pc/web_app.py":
        if 'except OSError:' in original:
            line='            return bool(self.runtime.is_alive() and getattr(self.runtime,"healthy",lambda:True)())'
            guard='            if self.quit.is_set():return False'
            if guard in original:return None
            if original.count(line)==1:return original.replace(line,guard+"\n"+line)
        anchor='        return self.runtime.is_alive() and getattr(self.runtime,"healthy",lambda:True)()'
        rule='        except (OSError,TimeoutError):return False'
        if rule in original:return None
        if original.lstrip().startswith("def responsive(self):") and original.count(anchor)==1:
            return original.replace(anchor,"        try:\n    "+anchor+"\n"+rule)
    raise ValueError("최신 소스의 함수 구조가 바뀌었습니다. 해당 기능 이름으로 개선을 요청하세요.")

# Reviewed function bodies in 0.19. A changed target requires a fresh draft.
REVIEWED={
    "대화 맥락에서 마지막 정정 우선 반영":("kimho_pc/quality.py","40505e5b5bdc9e375e644d2f8d0c712fd3a2d37a53896e90923e2f5ad3ab7f84"),
    "웹검색 중복 URL 제거":("kimho_pc/research.py","e7e866cfb9070c50ca7f9910eb73290ca720ab91742e6de6d287abada26b82d8"),
    "GitHub 연결 시간 초과 안내 개선":("kimho_pc/github_sync.py","9dd845a927acc69be476d2d17954c35416fa5d639d3ccd10906a8d0f20a283ec"),
    "채팅 빈 메시지 오류 처리":("kimho_pc/inference.py","5df84a19ffcf6cdd0b02d3a2d7b5214cd0c9143e4a048076632fedaa2f57b6de"),
    "예제 GIF 프레임 수 검사":("examples/sparring.py","3a91a14a7bcce0f6bf1bf063298a4bacb152497886657ff0f8af523b381b1fd1"),
    "대화 저장 시 빈 제목 처리":("kimho_pc/conversations.py","4e33e2eda9736b8722798fee870a6f9c4d7be9dbd55034acfeec560d35e41756"),
    "화면 진행률 범위 검사":("kimho_pc/web_app.py","18e4f703b96ac15be97ee83ebf59924156431c526be85776a64bf5296aa3636c"),
    "Android 영상 작업 상태 조회 개선":("kimho_android/bridge/server.py","8c4edf2fc96cc8fe068a14087213c90dda146005b86538ae852bbfc2650169c8"),
    "스토리 시간 경계값 검사":("video_engine/storyboard.py","2cf6812e8d84710e8b8c8e44bc35552fd48bb9ca01afdd96bf1aee4cfbbe9a54"),
    "영상 보간 입력 범위 검증":("video_engine/interpolation.py","65eed4e34d3aca59673e9d8b9b5ade03510ac3b53238a0652784a5a8712ecd4f"),
    "카메라 좌표 유효성 검사":("video_engine/camera.py","ed8d3e32886d32be7bff72d75675d996690e780425593ab0ad05bd6755d39c1e"),
    "scripts MP4 검증 오류 안내 개선":("scripts/verify_mp4.py","1281cc6351066197181d9aed100f86b7c85201ca5c2852b397c2308aa67a534c"),
}

def matches(root,goal,plan):
    import hashlib
    from kimho_pc.research import pick_target
    try:
        rel,a,b=pick_target(root,plan)
        body=selection(read_source(root,rel),a,b)
        return REVIEWED.get(goal)==(rel,hashlib.sha256(body.encode()).hexdigest())
    except (ValueError,OSError,SyntaxError):return False
