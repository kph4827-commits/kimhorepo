"""Validate encoded video and audio streams using ffprobe."""
import json,subprocess,sys

def verify(path):
    data=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(path)],timeout=60))
    video=next(s for s in data["streams"] if s["codec_type"]=="video")
    audio=next(s for s in data["streams"] if s["codec_type"]=="audio")
    duration=float(data["format"]["duration"])
    if duration<=0 or min(video["width"],video["height"])<=0:raise ValueError("Invalid movie")
    return {"duration":duration,"width":video["width"],"height":video["height"],"video_codec":video["codec_name"],"audio_codec":audio["codec_name"]}

if __name__=="__main__":print(json.dumps(verify(sys.argv[1])))
