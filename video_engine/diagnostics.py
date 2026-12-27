import shutil,sys,importlib.util,platform

def capabilities():
    return {"python":sys.version.split()[0],"platform":platform.system(),"ffmpeg":shutil.which("ffmpeg"),"ffprobe":shutil.which("ffprobe"),"pillow":importlib.util.find_spec("PIL") is not None,"numpy":importlib.util.find_spec("numpy") is not None}

def missing_dependencies():
    c=capabilities()
    return [k for k in ("ffmpeg","ffprobe","pillow","numpy") if not c[k]]
