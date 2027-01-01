"""Local, explicitly saved notes and opt-in public encyclopedia lookup."""
from __future__ import annotations
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
import json
import re
import sqlite3
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

MAX_NOTES = 500
MAX_RESPONSE = 256 * 1024
WIKI_HOSTS = {"ko": "ko.wikipedia.org", "en": "en.wikipedia.org"}

def checked(value, label, limit):
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > limit:
        raise ValueError(f"{label}: 1~{limit}자로 입력하세요.")
    return value.strip()

@dataclass(frozen=True)
class Note:
    id: int
    title: str
    body: str

@dataclass(frozen=True)
class WikiResult:
    title: str
    excerpt: str
    url: str

class KnowledgeStore:
    """The note DB stays in the user's app directory; no automatic training."""
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self.connect()) as con, con:
            con.execute("CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY, title TEXT NOT NULL, body TEXT NOT NULL, UNIQUE(title, body))")

    def connect(self):
        return sqlite3.connect(self.path, timeout=5)

    def add(self, title, body):
        title = checked(title, "제목", 100)
        body = checked(body, "지식 내용", 1600)
        with closing(self.connect()) as con, con:
            con.execute("BEGIN IMMEDIATE")
            old = con.execute("SELECT id FROM notes WHERE title=? AND body=?", (title, body)).fetchone()
            if old:
                return old[0]
            if con.execute("SELECT count(*) FROM notes").fetchone()[0] >= MAX_NOTES:
                raise ValueError("저장 한도 500개에 도달했습니다. 기존 항목을 삭제하세요.")
            return con.execute("INSERT INTO notes(title,body) VALUES(?,?)", (title, body)).lastrowid

    def list(self):
        with closing(self.connect()) as con:
            return [Note(*row) for row in con.execute("SELECT id,title,body FROM notes ORDER BY id DESC LIMIT ?", (MAX_NOTES,))]

    def delete(self, ident):
        with closing(self.connect()) as con, con:
            return con.execute("DELETE FROM notes WHERE id=?", (ident,)).rowcount == 1

    def search(self, query):
        # Normalize spacing/case and compare meaningful words and Korean particles.
        def norm(value):
            return unicodedata.normalize("NFKC", value).casefold()
        ignored={"대해","알려줘","알려주세요","설명해","설명해주세요","정리해","정리해주세요","것은","어떤","무엇","무엇인가","what","about","please","tell","me","the","is"}
        tokens={t for t in re.findall(r"[\w]+",norm(checked(query,"질문",1000))) if len(t)>=2 and t not in ignored}
        suffixes=("입니다","에서는","으로는","이라면","에게는","에서","으로","에게","부터","까지","처럼","보다","은","는","이","가","을","를","에","의","와","과","도","만")
        variants=set(tokens)
        for t in tokens:
            if re.search(r"[가-힣]",t):
                for suffix in suffixes:
                    if len(t)-len(suffix)>=2 and t.endswith(suffix):
                        variants.add(t[:-len(suffix)])
                        break
        def score(note):
            title,body=norm(note.title),norm(note.body)
            title_words=set(re.findall(r"[\w]+",title))
            body_words=set(re.findall(r"[\w]+",body))
            return sum(7*(t in title_words)+4*(t in title and t not in title_words)+
                       3*(t in body_words)+1*(t in body and t not in body_words) for t in variants)
        # Keep only the latest entry for each normalized title, preserving all
        # older notes in the DB. A correction cannot conflict with the old text.
        newest={}
        for note in self.list():
            newest.setdefault(" ".join(norm(note.title).split()),note)
        ranked=[(score(n),n) for n in newest.values()]
        return [n for s,n in sorted(ranked,key=lambda a:(a[0],a[1].id),reverse=True) if s>0][:3]

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("위키백과의 예상하지 못한 리디렉션을 차단했습니다.")

def open_wiki(request, timeout):
    from kimho_pc.runtime import public_tls_context
    opener = urllib.request.build_opener(NoRedirect(), urllib.request.HTTPSHandler(context=public_tls_context()))
    return opener.open(request, timeout=timeout)

def lookup_wikipedia(query, language="ko", opener=open_wiki):
    """Send the explicit lookup query only; don't send conversation or notes."""
    query = checked(query, "검색어", 200)
    if language not in WIKI_HOSTS:
        raise ValueError("지원하지 않는 언어입니다.")
    host = WIKI_HOSTS[language]
    params = dict(action="query", generator="search", gsrsearch=query,
                  gsrnamespace="0", gsrlimit="3", prop="extracts",
                  exintro="1", explaintext="1", exchars="550", exlimit="3",
                  format="json", formatversion="2")
    url = "https://" + host + "/w/api.php?" + urllib.parse.urlencode(params)
    request = urllib.request.Request(url, headers={
        "User-Agent": "KimhoAI-PC/0.1.4 (https://github.com/kph4827-commits/kimhorepo)",
        "Accept": "application/json", "Accept-Encoding": "identity"})
    with opener(request, 15) as response:
        raw = response.read(MAX_RESPONSE + 1)
    if len(raw) > MAX_RESPONSE:
        raise ValueError("검색 응답이 너무 큽니다.")
    data = json.loads(raw)
    if not isinstance(data, dict) or "error" in data:
        raise ValueError("위키백과 검색 서비스에서 오류가 발생했습니다.")
    pages = data.get("query", {}).get("pages", [])
    if not isinstance(pages, list):
        raise ValueError("검색 결과 형식 오류")
    results = []
    for page in pages[:10]:
        if not isinstance(page, dict):
            continue
        pid, title, extract = page.get("pageid"), page.get("title"), page.get("extract")
        if type(pid) is not int or pid <= 0 or not isinstance(title, str) or not isinstance(extract, str) or not extract.strip():
            continue
        results.append((page.get("index") if type(page.get("index")) is int else 999,
                        WikiResult(title[:120], extract.strip()[:550], f"https://{host}/?curid={pid}")))
    return [r for _,r in sorted(results, key=lambda a: a[0])[:3]]

def references(notes=(), wiki=()):
    """Bound prompt material for the small local model; report actual sources separately."""
    context, sources = [], []
    for n in notes[:2]:
        context.append(f"[내 지식: {n.title[:60]}] {n.body[:220]}")
        sources.append("내 지식: " + n.title[:100])
    for r in wiki[:2]:
        context.append(f"[위키백과: {r.title[:60]}] {r.excerpt[:220]}")
        sources.append(f"위키백과: {r.title} — {r.url} (CC BY-SA)")
    return "\n".join(context)[:850], sources
