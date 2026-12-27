"""Local FFmpeg capability and output inspection."""
import json
import shutil
import subprocess

def capabilities():
    result = {}
    for name in ("ffmpeg", "ffprobe"):
        result[name] = shutil.which(name)
    if result["ffmpeg"]:
        p = subprocess.run([result["ffmpeg"], "-hide_banner", "-encoders"],
                           capture_output=True, text=True, check=True, timeout=20)
        result["encoders"] = [line.split()[1] for line in p.stdout.splitlines()
                              if len(line.split()) >= 2 and line.strip().startswith("V") and line.split()[1] != "="]
    return result

def inspect_video(path):
    p = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format",
                        "-of", "json", str(path)], capture_output=True, text=True,
                       check=True, timeout=30)
    data = json.loads(p.stdout)
    if not any(s.get("codec_type") == "video" for s in data.get("streams", [])):
        raise ValueError("No video stream")
    return data
