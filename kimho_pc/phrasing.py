"""Pure text helpers for local Korean command recognition."""
import re
import unicodedata

def normalize_korean(text):
    value=re.sub(r"[①-⑳]",lambda m:str(ord(m[0])-ord("①")+1)+". ",text)
    value=unicodedata.normalize("NFKC",value)
    value=re.sub(r"(?m)^[ \t]*[-*•▪]\s+","• ",value)
    value=re.sub(r"채팅\s*인씩|체팅\s*인식|챗\s*인식","채팅 인식",value)
    value=re.sub(r"(?i)깃허부|깃헙|기트허브|깃허브브", "GitHub",value)
    value=re.sub("[\u200b\ufeff\u2060]","",value)
    value=re.sub(r"챗팅|쳇팅|채팅창|체팅|채딩|채틴","채팅",value)
    value=re.sub(r"깃허브|github브?", "GitHub",value,flags=re.I)
    value=re.sub(r"인식기능|인식 기능|인식력|인식률","인식",value)
    value=re.sub(r"해\s*(?:죠|주라|쥐|줘요|주세용|주세여|줘봐|줘유)(?=[.!,\s]|$)","해줘",value)
    value=re.sub(r"기능\s*개션|기능\s*게선","기능개선",value)
    value=re.sub(r"연속\s*개(?:션|썬|선)(?=\s*(?:모두|전부))","연속개선",value)
    value=re.sub(r"연속개선\s*(?:모두|전부)","연속개선 전체",value)
    value=re.sub(r"기능\s*(계선|개산|개썬)", "기능개선",value)
    value=re.sub(r"(?:연속|연쏙)\s*(개션|계선|개산)", "연속개선",value)
    value=re.sub(r"기능개션|기능계선|기능개산|기능개선좀요","기능개선",value)
    return value.strip()

def numbered(text):
    # A date, a version or a decimal alone must never activate development.
    # Accept leading unnumbered lines followed by a correctly numbered list.
    lines=[s.strip() for s in text.splitlines() if s.strip()]
    if len(lines)>1 and any(re.match(r"\d{1,2}[.)](?!\d)",s) for s in lines):
        first=next(i for i,s in enumerate(lines) if re.match(r"\d{1,2}[.)](?!\d)",s))
        if first and all(re.match(rf"{i}[.)](?!\d)",line) for i,line in enumerate(lines[first:],first+1)):
            text="\n".join([f"{i}. {line}" for i,line in enumerate(lines[:first],1)]+lines[first:])
    parts=re.split(r"(?:^|\s+)(?:\(\d{1,2}\)|\d{1,2}[.)](?!\d))\s*",text)
    if len(parts)==1 and text.startswith("• "):parts=re.split(r"(?m)^• +",text)
    if len(parts)<3 or parts[0].strip() or len(parts)>51:return []
    return [s.strip() for s in parts[1:]]

def topics(text):
    key=re.sub(r"\s+","",text.casefold())
    goals=[]
    if re.search("병합|머지|푸쉬|푸시|github소스|소스가안맞",key):
        goals.append("GitHub 소스 병합 · "+text)
    if re.search("채팅인식|명령인식|대화인식|의도파악|명령어인식|채팅의도",key):
        goals.append("채팅 인식 · "+text)
    if re.search("ai엔진|인공지능엔진|엔진가동|모델가동",key):
        goals.append("AI 엔진 응답 점검 · "+text)
    if re.search("채팅답변|응대|답변품질",key):
        goals.append("채팅 답변 품질 · "+text)
    if re.search(r"화면|인터페이스|디자인|ui변경|ui를|ui개선",key):
        goals.append("화면 UI · "+text)
    return goals
