"""One-shot web research -> isolated source -> draft; never automatically publishes."""
from __future__ import annotations
from dataclasses import dataclass
from kimho_pc.research import Plan,Research,research,pick_target,prompt_reference,source_text,DOCS
from kimho_pc.devtools import Workspace,prepare_workspace,propose,automatic_candidate

@dataclass
class Draft:
    research: Research
    workspace: Workspace|None=None
    target: tuple[str,int,int]|None=None
    replacement: str=""
    valid: bool=False
    error: str=""
    attempts: int=0
    direct_edit: bool=False
    already_applied: bool=False

def message_patch(goal,source):
    """Handle an explicit exception text edit without generating a new function."""
    import ast,re,textwrap
    match=re.fullmatch(r"(?:[^:\n]{1,100}:\s*)?ValueError (?:message|메시지) '([^'\r\n]{1,180})' (?:→|->) '([^'\r\n]{1,180})'",goal.strip())
    if not match:return None
    before,after=match.groups()
    clean=textwrap.dedent(source)
    matches=[]
    for node in ast.walk(ast.parse(clean)):
        if not isinstance(node,ast.Raise) or not isinstance(node.exc,ast.Call):continue
        call=node.exc
        if not isinstance(call.func,ast.Name) or call.func.id!="ValueError" or len(call.args)!=1:continue
        arg=call.args[0]
        if isinstance(arg,ast.Constant) and arg.value==before:
            matches.append(ast.get_source_segment(clean,arg))
    if len(matches)!=1 or not matches[0] or source.count(matches[0])!=1:
        raise ValueError("기존 오류 문구가 없거나 여러 곳에 있습니다. 수신한 파일을 확인하세요.")
    return source.replace(matches[0],repr(after),1)

def make_draft(app_root,plan:Plan,goal,port,relay,*,search=research,prepare=prepare_workspace,progress=lambda _:None,offline=False,allow_local=False):
    if not offline:progress("공식 문서 및 공개 웹 조사 중…")
    found=Research(()) if offline else search(plan.query,technical=True,document=DOCS.get(plan.relative))
    draft=Draft(found)
    if not found.sources and not allow_local:
        draft.error="공개 웹 자료를 확보하지 못했습니다. 자동 수정안을 중단했습니다."
        return draft
    try:
        progress("로컬 소스 준비 중…" if offline else "GitHub 수신 또는 로컬 소스 준비 중…")
        draft.workspace=prepare(app_root)
        draft.target=pick_target(draft.workspace.root,plan)
        relative,first,last=draft.target
        if not offline and search is research:
            from kimho_pc.library_refs import augment
            from kimho_pc.devtools import read_source,selection
            progress("관련 라이브러리 선택 및 공식 API 문서 조회 중…")
            source=read_source(draft.workspace.root,relative)
            found=augment(found,goal,source,selection(source,first,last))
            draft.research=found
        from kimho_pc import maintenance
        if goal in maintenance.GOALS:
            replacement=maintenance.patch(draft.workspace.root,draft.target,goal)
            if replacement is None:
                draft.already_applied=True
                return draft
            automatic_candidate(draft.workspace.root,relative,first,last,replacement)
            draft.replacement=replacement;draft.valid=True;draft.direct_edit=True
            return draft
        from kimho_pc.intent import quality_patch,CHAT
        if goal==CHAT and relative=="kimho_pc/quality.py":
            replacement=quality_patch(draft.workspace.root,draft.target)
            if not replacement:
                from kimho_pc.intent import LIVE_RULE,MERGE_RULE
                from kimho_pc.devtools import read_source,selection
                text=selection(read_source(draft.workspace.root,relative),first,last)
                if LIVE_RULE in text and MERGE_RULE in text:
                    draft.already_applied=True
                    return draft
            if replacement:
                progress("답변 품질 규칙 수정안 생성 및 함수 검사 중…")
                automatic_candidate(draft.workspace.root,relative,first,last,replacement)
                draft.replacement=replacement;draft.valid=True;draft.rule_based=True
                return draft
        if "ValueError " in goal:
            from kimho_pc.devtools import read_source,selection
            literal=message_patch(goal,selection(read_source(draft.workspace.root,relative),first,last))
            if literal is not None:
                automatic_candidate(draft.workspace.root,relative,first,last,literal)
                draft.replacement=literal;draft.valid=True;draft.direct_edit=True
                return draft
        for attempt in (1,2):
            draft.attempts=attempt
            progress(f"로컬 AI 코드 생성 및 검사 {attempt}/2…")
            try:
                draft.replacement=propose(draft.workspace.root,relative,first,last,goal,port,relay,prompt_reference(found),draft.error)
                automatic_candidate(draft.workspace.root,relative,first,last,draft.replacement)
                draft.valid=True;draft.error=""
                break
            except (SyntaxError,ValueError) as exc:
                from kimho_pc.devtools import NoChange
                if isinstance(exc,NoChange):
                    draft.unchanged=True
                    draft.error=""
                    return draft
                draft.error=str(exc)[:1200]
    except Exception as exc:
        from kimho_pc.batch_state import failure
        draft.error=failure(exc)
    return draft

def report(draft):
    text="웹 조사 결과 (외부 자료는 검증되지 않은 참고용)\n"+source_text(draft.research)
    if draft.workspace:text+="\n\n개선 작업 브랜치: "+draft.workspace.branch
    if draft.target:
        path,first,last=draft.target
        text+=f"\n개선 대상: {path}, {first}~{last}줄"
    if draft.attempts:text+=f"\nAI 수정안 시도: {draft.attempts}회"
    if draft.valid:text+="\n문법·함수 계약·변경 범위 검사 통과. 소스 수정안은 아직 미적용이며, 사용자 검토·승인이 필요합니다."
    elif draft.error:text+="\n개선안 자동 검사 실패/중단: "+draft.error+"\n자동 커밋·푸시는 실행하지 않았습니다."
    return text[:16000]
