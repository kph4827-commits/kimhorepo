"""Exercise a second copy of the packaged EXE and private session recovery."""
import json,os,secrets,shutil,subprocess,sys,tempfile,time,urllib.request
from pathlib import Path
from urllib.parse import urlsplit
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from kimho_pc.conversations import ConversationStore

with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp);sha=os.environ["GITHUB_SHA"]
    folder=root/"builds"/sha;folder.mkdir(parents=True)
    target=folder/"Kimho_AI_PC.exe";shutil.copyfile(sys.argv[1],target)
    messages=[dict(role="user",content="테스트"),dict(role="assistant",content="복원 확인")]
    session=ConversationStore(root/"conversations.sqlite3").save(messages)
    key=secrets.token_hex(16)
    env=dict(os.environ,KIMHO_WEB_TEST_ROOT=str(root),KIMHO_WEB_TEST_URL_FILE=str(root/"url"),KIMHO_HISTORY=str(session),KIMHO_HANDOFF=key)
    proc=subprocess.Popen([str(target),"--web-test"],env=env)
    try:
        for _ in range(180):
            if (root/"url").exists():break
            if proc.poll() is not None:raise RuntimeError("New process exited")
            time.sleep(.5)
        assert (folder/key).read_text()==sha
        u=urlsplit((root/"url").read_text());assert u.hostname=="127.0.0.1"
        base=f"http://127.0.0.1:{u.port}"
        headers={"Origin":base,"Authorization":"Bearer "+u.fragment,"Content-Type":"application/json"}
        def api(path,data=None):
            req=urllib.request.Request(base+"/api/"+path,data=data,headers=headers)
            with urllib.request.urlopen(req,timeout=10) as response:return json.load(response)
        assert api("state")["history"]==messages
        api("action",b'{"action":"quit","confirmed":true}')
        assert proc.wait(timeout=30)==0
        print("Verified side-by-side EXE revision and conversation recovery")
    finally:
        if proc.poll() is None:subprocess.run(["taskkill","/PID",str(proc.pid),"/T","/F"])
