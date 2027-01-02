"""Validate encoded video and audio streams using ffprobe."""
import json,subprocess,sys

def verify(path):
    import math
    try:
        data=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(path)],timeout=60))
    except FileNotFoundError as exc:raise ValueError("ffprobe 실행 파일을 찾을 수 없습니다.") from exc
    except subprocess.TimeoutExpired as exc:raise ValueError("MP4 검사 제한시간 60초 초과") from exc
    except (subprocess.CalledProcessError,json.JSONDecodeError) as exc:raise ValueError("MP4 파일의 경로나 손상 여부를 확인하세요.") from exc
    if not isinstance(data,dict):raise ValueError("ffprobe 응답 형식 오류")
    streams=data.get("streams",[])
    if not isinstance(streams,list) or not all(isinstance(s,dict) and isinstance(s.get("disposition",{}),dict) for s in streams):
        raise ValueError("MP4 트랙 정보를 읽을 수 없습니다.")
    video=next((s for s in streams if s.get("codec_type")=="video" and not s.get("disposition",{}).get("attached_pic")),None)
    audio=next((s for s in streams if s.get("codec_type")=="audio"),None)
    if not video:raise ValueError("MP4 영상 트랙이 없습니다.")
    if not audio:raise ValueError("MP4 오디오 트랙이 없습니다.")
    try:duration=float(data["format"]["duration"])
    except (ValueError,TypeError,KeyError) as exc:raise ValueError("MP4 재생 시간을 확인할 수 없습니다.") from exc
    if not math.isfinite(duration) or duration<=0:raise ValueError("MP4 재생 시간은 0초보다 커야 합니다.")
    if any(type(video.get(k))!=int or video[k]<=0 for k in ("width","height")):raise ValueError("MP4 영상 해상도가 올바르지 않습니다.")
    if not video.get("codec_name") or not audio.get("codec_name"):raise ValueError("MP4 코덱 정보를 확인할 수 없습니다.")
    return {"duration":duration,"width":video["width"],"height":video["height"],"video_codec":video["codec_name"],"audio_codec":audio["codec_name"]}

if __name__=="__main__":print(json.dumps(verify(sys.argv[1])))
