"""Read actual public CI results for exactly the selected commit, no token."""
from __future__ import annotations
import json
import re
import urllib.request
from kimho_pc.research import open_public,clean,MAX_JSON

REPO="kph4827-commits/kimhorepo"
SHA=re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")

def ci_status(sha, opener=open_public):
    if not isinstance(sha, str) or not SHA.fullmatch(sha):raise ValueError("잘못된 커밋 ID")
    url=f"https://api.github.com/repos/{REPO}/actions/runs?head_sha={sha}&event=push&per_page=10"
    req=urllib.request.Request(url,headers={"User-Agent":"KimhoAI-PC/0.1.6","Accept":"application/vnd.github+json","Accept-Encoding":"identity"})
    try:
        with opener(req,15) as response:raw=response.read(MAX_JSON+1)
    except OSError as exc:
        if isinstance(getattr(exc,"reason",exc),TimeoutError) or "timed out" in str(exc).lower():
            raise TimeoutError("GitHub 빌드 상태 조회 시간 초과 (15초) · 푸시 성공 여부는 별도로 확인하세요. 잠시 후 GitHub 상태를 다시 요청하세요.") from exc
        raise
    if len(raw)>MAX_JSON:raise ValueError("CI 응답 크기 초과")
    obj=json.loads(raw)
    if not isinstance(obj,dict) or not isinstance(obj.get("workflow_runs"),list):raise ValueError("CI 응답 형식 오류")
    rows=[]
    for run in obj["workflow_runs"][:10]:
        if not isinstance(run,dict) or run.get("head_sha")!=sha or run.get("event")!="push":continue
        ident=run.get("id")
        if type(ident)!=int or ident<=0:continue
        status=clean(run.get("status"),40) or "unknown"
        conclusion=clean(run.get("conclusion"),40)
        rows.append(f"{clean(run.get('name'),120)}: {status} / {conclusion or '결과 대기'}\nhttps://github.com/{REPO}/actions/runs/{ident}")
    return f"GitHub CI · 커밋 {sha}\n"+("\n\n".join(rows) if rows else "아직 이 커밋의 푸시 테스트 실행이 조회되지 않습니다. 통과로 간주하지 않습니다. 잠시 후 다시 확인하세요.")
