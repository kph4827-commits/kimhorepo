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
    api("action",dict(action="chat",mode="auto",prompt="대용량 기능개선 시작해줘"))
    last=-1
    for _ in range(1000):
        s=api()
        if len(s["batch"])!=last or not s["busy"]:
            last=len(s["batch"])
            report={k:s[k] for k in ("version","batch","remaining","failed_goals","status","busy")}
            report["saved"]=len(s["outbox"])
            (out/"summary.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
            print(f'{last}/14 processed, {len(s["outbox"])} saved, {len(s["failed_goals"])} failed',flush=True)
            if last:print(s["batch"][-1][:400],flush=True)
            if s["outbox"]:
                z=api("backup-all");(out/"Kimho_Drafts.zip").write_bytes(z)
                with zipfile.ZipFile(out/"Kimho_Drafts.zip") as archive:
                    assert archive.testzip() is None
        if not s["busy"]:break
        time.sleep(3)
    assert not s["sent"] and last==14 and not s["busy"] and not s["remaining"] and s["outbox"]
    print('Final report',json.dumps(report,ensure_ascii=False),flush=True)
    api("action",dict(action="quit",confirmed=True))
    proc.wait(timeout=30)
finally:
    if proc.poll() is None:subprocess.run(["taskkill","/PID",str(proc.pid),"/T","/F"],check=False)
