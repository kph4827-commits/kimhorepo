"""Local post-mux dialogue sample-level verification (not speech quality)."""
from math import isfinite,log10,sqrt
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import wave
import numpy as np
from .story_voice import VoiceTrackResult

def inspect_story_audio_levels(movie,voice_track,*,max_rms_delta_db=2.,max_peak_delta_db=3.,silence_peak_dbfs=-60.):
    """Decode first audio stream as mono PCM16 and compare measured cue levels.

    Cues use pre-mux sample coordinates on the decoded stream. Missing cue
    samples fail; quiet AAC leakage in originally silent cues is tolerated up
    to silence_peak_dbfs. This assumes the dialogue stream starts at zero;
    it does not verify speech intelligibility or independent A/V alignment.
    """
    if not isinstance(voice_track,VoiceTrackResult) or not voice_track.output_levels_measured:raise ValueError("Measured voice manifest required")
    rate=voice_track.sample_rate;total=voice_track.total_samples
    if type(rate) is not int or not 8000<=rate<=48000 or type(total) is not int or not 0<total<=rate*3600:raise ValueError("Invalid voice duration")
    if not all(isfinite(v) for v in (max_rms_delta_db,max_peak_delta_db,silence_peak_dbfs)) or min(max_rms_delta_db,max_peak_delta_db)<0 or not -96<=silence_peak_dbfs<=0:raise ValueError("Invalid level thresholds")
    cues=voice_track.cues
    if not 1<=len(cues)<=10000:raise ValueError("Invalid cue count")
    last=0
    for cue in cues:
        if not last<=cue.start_sample<cue.end_sample<=total:raise ValueError("Invalid cue coordinates")
        last=cue.end_sample
        for v in (cue.output_rms_dbfs,cue.output_peak_dbfs):
            if v is not None and (not isfinite(v) or v>0):raise ValueError("Invalid reference level")
        if (cue.output_rms_dbfs is None)!=(cue.output_peak_dbfs is None):raise ValueError("Incomplete reference levels")
    rows=[]
    with TemporaryDirectory() as d:
        wav=Path(d)/"decoded.wav"
        subprocess.run(["ffmpeg","-nostdin","-v","error","-i",str(movie),"-map","0:a:0","-ac","1","-ar",str(rate),
                        "-t",str(total/rate+.25),"-c:a","pcm_s16le",str(wav)],check=True,timeout=120)
        with wave.open(str(wav),"rb") as f:
            decoded=f.getnframes()
            for cue in cues:
                n=cue.end_sample-cue.start_sample
                row={"index":cue.index,"start_sample":cue.start_sample,"end_sample":cue.end_sample}
                if decoded<cue.end_sample:
                    rows.append(dict(row,passed=False,reason="missing_samples"));continue
                f.setpos(cue.start_sample);remaining=n;energy=0.;peak=0.
                while remaining:
                    chunk=np.frombuffer(f.readframes(min(8192,remaining)),dtype="<i2").astype(np.float64)
                    if not chunk.size:raise ValueError("Truncated decoded audio")
                    energy+=float(np.dot(chunk,chunk));peak=max(peak,float(np.max(np.abs(chunk))));remaining-=chunk.size
                rms=None if not energy else 20*log10(sqrt(energy/n)/32768)
                peak_db=None if not peak else 20*log10(peak/32768)
                if cue.output_peak_dbfs is None:
                    rd=pd=None;ok=peak_db is None or peak_db<=silence_peak_dbfs
                elif rms is None:
                    rd=pd=None;ok=False
                else:
                    rd=rms-cue.output_rms_dbfs;pd=peak_db-cue.output_peak_dbfs
                    ok=abs(rd)<=max_rms_delta_db and abs(pd)<=max_peak_delta_db
                rows.append(dict(row,passed=ok,reason="pass" if ok else "level_mismatch",
                    rms_dbfs=rms,peak_dbfs=peak_db,rms_delta_db=rd,peak_delta_db=pd))
    return {"passed":all(r["passed"] for r in rows),"decoded_samples":decoded,"sample_rate":rate,"cues":rows}
