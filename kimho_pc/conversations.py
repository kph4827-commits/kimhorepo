"""User-saved local conversation snapshots, not automatically uploaded."""
from __future__ import annotations
from contextlib import closing
import json
import sqlite3
from pathlib import Path

MAX_SESSIONS=100
MAX_MESSAGES=20

def validate_history(messages):
    if not isinstance(messages,list) or len(messages)>MAX_MESSAGES or len(messages)%2:
        raise ValueError("대화 기록 형식이 잘못되었습니다.")
    result=[]
    for i,m in enumerate(messages):
        role="user" if i%2==0 else "assistant"
        if not isinstance(m,dict) or m.get("role")!=role or not isinstance(m.get("content"),str) or not 1<=len(m["content"])<=16000:
            raise ValueError("대화 기록 항목이 잘못되었습니다.")
        result.append({"role":role,"content":m["content"]})
    return result

class ConversationStore:
    def __init__(self,path):
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True)
        with closing(sqlite3.connect(self.path,timeout=5)) as con,con:
            con.execute("CREATE TABLE IF NOT EXISTS conversations(id INTEGER PRIMARY KEY, title TEXT NOT NULL, content TEXT NOT NULL, created TEXT DEFAULT CURRENT_TIMESTAMP)")
    def save(self,messages):
        messages=validate_history(messages)
        if not messages:raise ValueError("저장할 대화가 없습니다.")
        titles=(" ".join(m["content"].translate({0x200b:None,0xfeff:None,0x2060:None}).split()) for m in messages[::2])
        title=next((s[:80] for s in titles if s),"새 대화")
        payload=json.dumps(messages,ensure_ascii=False)
        with closing(sqlite3.connect(self.path,timeout=5)) as con,con:
            con.execute("BEGIN IMMEDIATE")
            found=con.execute("SELECT id FROM conversations WHERE content=?",(payload,)).fetchone()
            if found:return found[0]
            if con.execute("SELECT count(*) FROM conversations").fetchone()[0]>=MAX_SESSIONS:
                raise ValueError("저장 한도 100개입니다. 이전 대화를 삭제하세요.")
            return con.execute("INSERT INTO conversations(title,content) VALUES(?,?)",(title,payload)).lastrowid
    def list(self):
        with closing(sqlite3.connect(self.path,timeout=5)) as con:
            return con.execute("SELECT id,title,created FROM conversations ORDER BY id DESC LIMIT ?",(MAX_SESSIONS,)).fetchall()
    def load(self,ident):
        with closing(sqlite3.connect(self.path,timeout=5)) as con:
            row=con.execute("SELECT content FROM conversations WHERE id=?",(ident,)).fetchone()
            if not row:raise KeyError("저장된 대화가 없습니다.")
            return validate_history(json.loads(row[0]))
    def delete(self,ident):
        with closing(sqlite3.connect(self.path,timeout=5)) as con,con:
            return con.execute("DELETE FROM conversations WHERE id=?",(ident,)).rowcount==1
