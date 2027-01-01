"""User-initiated verified release lookup and download. Never launches updates."""
from __future__ import annotations
import json
import re
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from kimho_pc.knowledge import NoRedirect
from kimho_pc.runtime import public_tls_context, download_with_retry

REPO = "kph4827-commits/kimhorepo"
RELEASES_API = f"https://api.github.com/repos/{REPO}/releases?per_page=30"
MAX_BODY = 1024*1024
MAX_EXE = 250*1024*1024
TAG_RE = re.compile(r"kimho-ai-pc-v(\d{1,4})\.(\d{1,4})\.(\d{1,4})\Z")
SHA_RE = re.compile(r"sha256:([0-9a-f]{64})\Z")

@dataclass(frozen=True)
class Release:
    version: tuple[int,int,int]
    tag: str
    url: str
    size: int
    sha256: str

def open_metadata(req, timeout):
    opener = urllib.request.build_opener(NoRedirect(), urllib.request.HTTPSHandler(context=public_tls_context()))
    return opener.open(req, timeout=timeout)

def latest_release(current, opener=open_metadata):
    current=tuple(map(int,current.split(".")))
    if len(current)!=3:raise ValueError("Invalid local version")
    req=urllib.request.Request(RELEASES_API, headers={"User-Agent":"KimhoAI-PC/0.1.3","Accept":"application/vnd.github+json","Accept-Encoding":"identity"})
    with opener(req, 15) as resp:
        data=resp.read(MAX_BODY+1)
    if len(data)>MAX_BODY:raise ValueError("릴리스 응답 크기 초과")
    releases=json.loads(data)
    if not isinstance(releases,list):raise ValueError("릴리스 응답 형식 오류")
    candidates=[]
    for release in releases[:30]:
        if not isinstance(release,dict) or release.get("draft") is not False:continue
        tag=release.get("tag_name")
        match=TAG_RE.fullmatch(tag) if isinstance(tag,str) else None
        if not match:continue
        version=tuple(map(int,match.groups()))
        if version<=current:continue
        assets=release.get("assets")
        if not isinstance(assets,list):continue
        expected=f"https://github.com/{REPO}/releases/download/{tag}/Kimho_AI_PC.exe"
        for asset in assets[:20]:
            if not isinstance(asset,dict) or asset.get("name")!="Kimho_AI_PC.exe" or asset.get("browser_download_url")!=expected or asset.get("state")!="uploaded":continue
            digest=asset.get("digest")
            sh=SHA_RE.fullmatch(digest) if isinstance(digest,str) else None
            size=asset.get("size")
            if sh and type(size) is int and 0<size<=MAX_EXE:
                candidates.append(Release(version,tag,expected,size,sh.group(1)))
    return max(candidates,key=lambda x:x.version,default=None)

def download_release(release, destination, progress, downloader=download_with_retry):
    """Does not overwrite the running app, install, or execute the download."""
    import sys
    path=Path(destination)
    if path.suffix.lower()!=".exe":raise ValueError("EXE 경로를 선택하세요.")
    # Never replace this running application. Existing other files require user-selected overwrite confirmation.
    if path.resolve()==Path(sys.executable).resolve():raise ValueError("현재 실행 중인 프로그램 파일은 교체할 수 없습니다.")
    expected=f"https://github.com/{REPO}/releases/download/{release.tag}/Kimho_AI_PC.exe"
    tag_match=TAG_RE.fullmatch(release.tag)
    if (not tag_match or tuple(map(int,tag_match.groups()))!=release.version or release.url!=expected
        or not SHA_RE.fullmatch("sha256:"+release.sha256) or type(release.size) is not int or not 0<release.size<=MAX_EXE):
        raise ValueError("검증되지 않은 릴리스")
    downloader(release.url,path,release.size,release.sha256,progress)
    return path
