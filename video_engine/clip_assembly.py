"""Bounded assembly of verified silent CFR clip artifacts."""
from fractions import Fraction
from pathlib import Path
import json,os,subprocess,tempfile
from .stage_artifact import verify_stage_artifact,fingerprint_stage_artifact

def _check_copy_cadence(payload,fps,frames):
    rows=payload["frames"]
    if len(rows)!=frames:raise ValueError("Stream-copy cadence mismatch")
    origin=previous=None;limit=Fraction(1,1000)
    for i,row in enumerate(rows):
        t=Fraction(row["best_effort_timestamp_time"])
        if origin is None:origin=t
        if (previous is not None and t<=previous) or abs(t-origin-Fraction(i,fps))>limit:
            raise ValueError("Stream-copy cadence mismatch")
        previous=t

def _probe(path,timeout,*,cadence=None):
    entries="stream=codec_name,width,height,pix_fmt,avg_frame_rate,nb_read_frames"
    args=["ffprobe","-v","error","-count_frames","-select_streams","v:0"]
    if cadence is not None:
        args.append("-show_frames");entries+=":frame=best_effort_timestamp_time"
    payload=json.loads(subprocess.check_output(args+["-show_entries",entries,"-of","json",str(path)],timeout=timeout))
    if cadence is not None:_check_copy_cadence(payload,*cadence)
    s=payload["streams"][0]
    return (s["codec_name"],s["width"],s["height"],s["pix_fmt"],Fraction(s["avg_frame_rate"]),int(s["nb_read_frames"]))

def _validate_copy_cadence(path,fps,frames,timeout):
    """Standalone cadence validation for callers; assembly fuses it with the format probe."""
    payload=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_frames","-show_entries","frame=best_effort_timestamp_time","-of","json",str(path)],timeout=timeout))
    _check_copy_cadence(payload,fps,frames)

def assemble_verified_clips(clips,output,*,fps,width,height,timeout=60,copy_single=False):
    """Assemble verified clips; optionally remux one input without re-encoding.

    Each input is (path, content fingerprint, expected frames). Caller must
    coordinate concurrent writers. Output intentionally contains no audio.
    """
    from itertools import islice
    clips=list(islice(clips,33));output=Path(output)
    if not 1<=len(clips)<=32 or any(type(n) is not int or n<1 for n in (fps,width,height,timeout)) or fps>120 or timeout>180 or width%2 or height%2:
        raise ValueError("Invalid assembly settings")
    if type(copy_single) is not bool or (copy_single and len(clips)!=1):raise ValueError("Stream copy requires a single clip")
    if output.suffix.lower()!=".mp4":raise ValueError("MP4 output required")
    if output.exists() or output.is_symlink():raise FileExistsError(output)
    prefix=("h264",width,height,"yuv420p",Fraction(fps))
    args=["ffmpeg","-nostdin","-v","error","-threads","2"];total=0;verified={}
    for path,manifest,frames in clips:
        if type(frames) is not int or frames<1 or total+frames>2400:raise ValueError("Invalid frame budget")
        path=Path(path)
        if path in verified:
            if verified[path]!=(manifest,frames):raise ValueError("Conflicting repeated clip evidence")
        else:
            if not verify_stage_artifact(path,manifest) or _probe(path,timeout)!=(*prefix,frames):raise ValueError("Invalid clip artifact or format")
            verified[path]=(manifest,frames)
        args.extend(["-i",str(path.resolve())]);total+=frames
    with tempfile.TemporaryDirectory(dir=output.parent) as d:
        staged=Path(d)/"assembled.mp4"
        if copy_single:
            encode_args=["-map","0:v:0","-an","-sn","-dn","-c:v","copy","-movflags","+faststart"]
        else:
            filters=";".join(f"[{i}:v:0]setpts=PTS-STARTPTS[v{i}]" for i in range(len(clips)))
            filters+=";"+"".join(f"[v{i}]" for i in range(len(clips)))+f"concat=n={len(clips)}:v=1:a=0[v]"
            encode_args=["-filter_complex_threads","2","-filter_complex",filters,"-map","[v]","-an","-r",str(fps),
                "-c:v","libx264","-threads","2","-pix_fmt","yuv420p","-movflags","+faststart"]
        subprocess.run(args+encode_args+[str(staged)],check=True,timeout=timeout,capture_output=True)
        probe=_probe(staged,timeout,cadence=(fps,total)) if copy_single else _probe(staged,timeout)
        if probe!=(*prefix,total):raise ValueError("Assembled stream does not match plan")
        for path,(manifest,_) in verified.items():
            if not verify_stage_artifact(path,manifest):raise ValueError("Input changed during assembly")
        result=fingerprint_stage_artifact(staged)
        os.link(staged,output)
    return {"frames":total,"fps":fps,"width":width,"height":height,"artifact":result,"stream_copied":copy_single}
