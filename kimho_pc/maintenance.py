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
