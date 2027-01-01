"""Watch the exact pushed commit. Keep the old app until a new launcher is ready."""
import json, os, re, secrets, subprocess, sys, time, urllib.request, urllib.error
from pathlib import Path
from kimho_pc.team import SHA,REF
from kimho_pc.updates import MAX_BODY,MAX_EXE,REPO,open_metadata
from kimho_pc.runtime import download_with_retry,valid,clean_child_env

def api(path):
    req=urllib.request.Request("https://api.github.com/repos/"+REPO+"/"+path,headers={"User-Agent":"KimhoAI-PC","Accept":"application/vnd.github+json"})
    with open_metadata(req,15) as response:raw=response.read(MAX_BODY+1)
    if len(raw)>MAX_BODY:raise ValueError("메타데이터 크기 초과")
    return json.loads(raw)

def artifact(sha,get=api):
    if not SHA.fullmatch(sha):raise ValueError("커밋 오류")
    runs=get("actions/runs?event=push&head_sha="+sha+"&per_page=20")["workflow_runs"]
    job=next((j for j in runs if j.get("head_sha")==sha and j.get("head_branch")==REF[11:] and
              j.get("event")=="push" and j.get("path")==".github/workflows/kimho-pc-build.yml"),None)
    if not job or job.get("status")!="completed":return
    if job.get("conclusion")!="success":raise ValueError("Windows 빌드 실패 · 현재 버전 유지")
    tag="kimho-build-"+sha
    release=get("releases/tags/"+tag)
    url=f"https://github.com/{REPO}/releases/download/{tag}/Kimho_AI_PC.exe"
    if release.get("target_commitish")==sha and release.get("tag_name")==tag and release.get("draft") is False:
        for a in release["assets"]:
            if (a.get("state")=="uploaded" and a.get("browser_download_url")==url and type(a.get("size")) is int
                and 0<a["size"]<=MAX_EXE and re.fullmatch("sha256:[a-f0-9]{64}",a.get("digest") or "")):
                return url,a["size"],a["digest"][7:]
    raise ValueError("빌드 출처 또는 해시 오류 · 현재 버전 유지")

def launch(app,sha,asset):
    url,size,digest=asset
    folder=app.root/"builds"/sha
    folder.mkdir(parents=True,exist_ok=True)
    target=folder/"Kimho_AI_PC.exe"
    download_with_retry(url,target,size,digest,lambda n,t:app.download_progress("새 EXE",n,t))
    if not valid(target,size,digest):raise ValueError("새 EXE 검증 실패")
    app.set_status("새 EXE 실행 확인 중")
    history=app.shared.snapshot()
    session=app.conversations.save(history) if history else 0
    marker=secrets.token_hex(16)
    ready=folder/marker
    env=clean_child_env()
    env.update(PYINSTALLER_RESET_ENVIRONMENT="1",KIMHO_HANDOFF=marker,KIMHO_HISTORY=str(session))
    proc=subprocess.Popen([str(target)],cwd=str(folder),env=env)
    for _ in range(180):
        if proc.poll() is not None:break
        if ready.exists() and ready.read_text().strip()==sha:
            ready.unlink(missing_ok=True)
            return
        time.sleep(.5)
    if proc.poll() is None:proc.terminate()
    raise ValueError("새 버전 시작 확인 실패 · 기존 창 유지")

def receive(app):
    key=os.environ.pop("KIMHO_HANDOFF","")
    if not re.fullmatch("[0-9a-f]{32}",key):return
    folder=Path(sys.executable).parent
    revision=(Path(sys._MEIPASS)/"revision.txt").read_text().strip()
    if not SHA.fullmatch(revision) or folder!=app.root/"builds"/revision:raise ValueError("빌드 번호 불일치")
    session=int(os.environ.pop("KIMHO_HISTORY","0"))
    if session:app.shared.replace(app.conversations.load(session))
    app.status="실행 중 · 새 빌드 "+revision[:12]
    return folder/key,revision
