"""Carry only tracked project files and shallow Git objects, never local Git config."""
import subprocess,zipfile
from pathlib import Path

def git(*args):
    return subprocess.check_output(["git",*args])
with zipfile.ZipFile("source-seed.zip","w",zipfile.ZIP_DEFLATED) as z:
    head=git("rev-parse","HEAD").decode().strip()
    z.writestr("base",head)
    for entry in git("ls-tree","-rz",head).split(b"\0"):
        if not entry:continue
        info,name=entry.split(b"\t",1)
        if info.startswith(b"100") and name.startswith((b"kimho_pc/",b"video_engine/",b"kimho_android/bridge/",b"examples/",b"scripts/")) and name.endswith(b".py"):
            z.writestr("files/"+name.decode(),git("cat-file","blob",info.split()[2].decode()))
    for f in Path(".git/objects").rglob("*"):
        if f.is_file():z.write(f,f.relative_to(".git").as_posix())
