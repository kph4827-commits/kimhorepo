import json,os,tempfile
from pathlib import Path

def save_manifest(path,data):
    path=Path(path)
    fd,tmp=tempfile.mkstemp(dir=path.parent,suffix=".json")
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(data,f,ensure_ascii=False,indent=2,allow_nan=False)
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def load_manifest(path):
    with open(path,encoding="utf-8") as f:data=json.load(f)
    if not isinstance(data,dict):raise ValueError("Expected object")
    return data
