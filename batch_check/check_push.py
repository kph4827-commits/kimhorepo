"""Exercise the released Windows app in an isolated local session. Never push generated edits."""
import json,os,subprocess,time,urllib.request,zipfile
from pathlib import Path
from urllib.parse import urlsplit
root=Path(os.environ["RUNNER_TEMP"])/"KimhoBatch"
root.mkdir(exist_ok=True)
session=root/"session"
out=Path("batch-result");out.mkdir(exist_ok=True)
proc=subprocess.Popen([str(Path("Kimho_AI_PC.exe").resolve()),"--web-test"],env={**os.environ,"KIMHO_WEB_TEST_ROOT":str(root/"data"),"KIMHO_WEB_TEST_URL_FILE":str(session)})
try:
    for _ in range(120):
        if session.exists() and session.stat().st_size:break
        if proc.poll() is not None:raise RuntimeError("App stopped during startup")
        time.sleep(1)
    url=urlsplit(session.read_text().strip());assert url.hostname=="127.0.0.1"
    origin="http://127.0.0.1:"+str(url.port)
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    def api(path="state",body=None):
        req=urllib.request.Request(origin+"/api/"+path,data=json.dumps(body).encode() if body else None,headers={"Origin":origin,"Authorization":"Bearer "+url.fragment,"Content-Type":"application/json"})
        with opener.open(req,timeout=45) as r:return r.read() if path=="backup-all" else json.load(r)
    ready=api()
    assert ready["auto_develop"] and ready["version"]=="0.3.0" and len(ready["bulk"])==14
    import re
    def wait_idle():
        for _ in range(180):
            state=api()
            if not state["busy"]:return state
            time.sleep(1)
        raise RuntimeError("Timed out waiting for app")
    api("action",dict(action="chat",mode="chat",offline=True,prompt="채팅 기능개선좀 해줘"))
    state=wait_idle()
    row,=state["outbox"]
    assert row["file"]=="kimho_pc/quality.py" and row["state"]=="commit",state["status"]
    assert row["base"]=="d8ae4d6179fa450b641bb0eec2e6e296accdc30de1e2aaef6b2953047716356b"
    assert re.fullmatch(r"kimho-pc-improve/[0-9]{8}-[0-9a-f]{8}",row["branch"])
    changes=[l for l in row["diff"].splitlines() if l.startswith(("+","-")) and not l.startswith(("+++","---"))]
    assert changes==["+    text += ' 가능하다는 대답만 하지 말고 첫 문장에 질문의 핵심 답을 쓰세요. 해결 요청은 지금 할 일과 확인 방법을 구체적으로 제시하세요. 도구가 실행되지 않았으면 완료라고 하지 마세요.'"],changes
    print("Local commit",row["sha"],row["branch"],flush=True)
    api("action",dict(action="sync",confirmed=True,id=row["id"],diff=row["diff"]))
    state=wait_idle()
    print("App sync",state["github"],flush=True)
    assert not state["outbox"] and state["last_sync"]==row["sha"]
    ref="refs/heads/"+row["branch"]
    result=subprocess.check_output(["git","ls-remote","https://github.com/kph4827-commits/kimhorepo.git",ref],text=True).split()
    assert result==[row["sha"],ref]
    print("Verified remote",*result,flush=True)
    api("action",dict(action="quit",confirmed=True))
    proc.wait(timeout=30)
finally:
    if proc.poll() is None:subprocess.run(["taskkill","/PID",str(proc.pid),"/T","/F"],check=False)
