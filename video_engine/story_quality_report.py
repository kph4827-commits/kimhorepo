"""Atomic identity-bearing story audio and packet QA report export."""
import hashlib,json,os,inspect
from dataclasses import asdict
from pathlib import Path
from tempfile import NamedTemporaryFile
from .story_audio_quality import inspect_story_movie_audio_quality,inspect_story_audio_levels,story_audio_timing_report
from .story_packet_quality import inspect_story_packets
from .story_movie import StoryMovieResult

def _digest(path,max_bytes):
    h=hashlib.sha256();size=0
    with path.open("rb") as f:
        while True:
            data=f.read(1024*1024)
            if not data:break
            size+=len(data)
            if size>max_bytes:raise ValueError("Movie exceeds report hash limit")
            h.update(data)
    return h.hexdigest(),size

def _policy(fn,options,exclude):
    params=inspect.signature(fn).parameters
    return {k:options.get(k,v.default) for k,v in params.items() if k not in exclude}

def write_story_quality_report(movie,result,destination,*,timing_options=None,packet_options=None,level_options=None,max_source_bytes=512*1024**2):
    """Inspect and atomically publish, including failed/inconclusive verdicts.

    Packet gate enabled by default here. Input is hashed before and after
    inspection; nominal cue manifest and effective numeric settings are saved.
    No source paths, dialogue text or audio are included.
    """
    if not isinstance(result,StoryMovieResult) or result.voice_track is None or result.playback_duration_seconds is None:raise ValueError("Expected story movie result with voice manifest")
    if type(max_source_bytes) is not int or not 1<=max_source_bytes<=2*1024**3:raise ValueError("Invalid source limit")
    source=Path(movie).resolve(strict=True);dest=Path(destination)
    if source==dest.resolve():raise ValueError("Report output aliases source")
    before=_digest(source,max_source_bytes)
    timing=dict(timing_options or {});levels=dict(level_options or {});packets=dict(packet_options or {})
    quality=inspect_story_movie_audio_quality(source,result,timing_options=timing,packet_options=packets,**levels)
    if _digest(source,max_source_bytes)!=before:raise ValueError("Movie changed during QA")
    policy={"levels":_policy(inspect_story_audio_levels,levels,{"movie","voice_track"}),
            "timing":_policy(story_audio_timing_report,{**timing,"expected_playback_seconds":result.playback_duration_seconds},{"stream","voice_track","decoded_samples"}),
            "packets":_policy(inspect_story_packets,packets,{"movie"})}
    payload={"schema_version":1,"report_type":"story_quality","source_sha256":before[0],"source_bytes":before[1],
             "frames":result.frames,"playback_duration_seconds":result.playback_duration_seconds,
             "voice_manifest":asdict(result.voice_track),"policy":policy,"result":quality}
    data=json.dumps(payload,indent=2,ensure_ascii=False,allow_nan=False)+"\n";tmp=None
    try:
        with NamedTemporaryFile(dir=dest.parent,suffix=".json",delete=False,mode="w",encoding="utf-8") as f:
            tmp=Path(f.name);f.write(data)
        os.replace(tmp,dest)
    finally:
        if tmp is not None:tmp.unlink(missing_ok=True)
    return json.loads(data)

def compare_story_quality_reports(baseline,current,*,max_timing_drift_ms=None,max_level_drift_db=None,max_packet_drift_ms=None,cue_level_drift_db=None):
    """Compare repeated inspections of identical movie, cue manifest and policy.

    This is repeatability/regression evidence, not new-media comparison.
    Reports are observations, not authenticated measurements.
    """
    import re,math
    drift_policy={"timing":max_timing_drift_ms,"cue":max_level_drift_db,"packets":max_packet_drift_ms}
    if any(v is not None and (type(v) not in (int,float) or not math.isfinite(v) or v<0) for v in drift_policy.values()):raise ValueError("Invalid drift thresholds")
    overrides={} if cue_level_drift_db is None else cue_level_drift_db
    if not isinstance(overrides,dict) or len(overrides)>1000 or any(type(k) is not int or k<0 or type(v) not in (int,float) or not math.isfinite(v) or v<0 for k,v in overrides.items()):raise ValueError("Invalid cue overrides")
    identity=("source_sha256","source_bytes","frames","playback_duration_seconds","voice_manifest","policy")
    def validate(report):
        if report.get("schema_version")!=1 or report.get("report_type")!="story_quality" or not re.fullmatch("[0-9a-f]{64}",report.get("source_sha256","")):raise ValueError("Invalid story report identity")
        r=report["result"];timing=r["timing"];levels=r["levels"];packet=r["packets"]
        def check_bool(row):
            if type(row["passed"]) is not bool:raise ValueError("Invalid verdict")
        check_bool(timing);check_bool(packet);check_bool(r)
        if timing["passed"]!=(not timing["reasons"]):raise ValueError("Invalid timing verdict")
        if levels is not None:
            check_bool(levels)
            cues=levels["cues"];manifest=report["voice_manifest"]["cues"]
            fields=("index","start_sample","end_sample")
            if not cues or [tuple(c[k] for k in fields) for c in cues]!=[tuple(c[k] for k in fields) for c in manifest]:raise ValueError("Mismatched cue coverage")
            for c in cues:check_bool(c)
            if levels["passed"]!=all(c["passed"] for c in cues):raise ValueError("Invalid cue verdict")
        streams=packet["streams"]
        if set(streams)!={"video","audio"}:raise ValueError("Missing packet streams")
        statuses=[]
        for row in streams.values():
            check_bool(row);status=row["status"]
            if status not in ("pass","fail","inconclusive") or row["passed"]!=(status=="pass"):raise ValueError("Invalid packet verdict")
            statuses.append(status)
        expected="fail" if "fail" in statuses else "inconclusive" if "inconclusive" in statuses else "pass"
        if packet["status"]!=expected or packet["passed"]!=(expected=="pass"):raise ValueError("Invalid packet aggregate")
        final="fail" if not timing["passed"] or levels is None or not levels["passed"] else expected
        if r["status"]!=final or r["passed"]!=(final=="pass"):raise ValueError("Invalid overall verdict")
        return r
    try:
        a,b=validate(baseline),validate(current)
        if any(baseline[k]!=current[k] for k in identity):raise ValueError("Story source, voice or policy mismatch")
        cue_indices=[c["index"] for c in current["voice_manifest"]["cues"]]
        if any(type(i) is not int or i<0 for i in cue_indices) or len(set(cue_indices))!=len(cue_indices):raise ValueError("Invalid cue indices")
        if not set(overrides)<=set(cue_indices):raise ValueError("Unknown cue override")
        if overrides and max_level_drift_db is None and set(overrides)!=set(cue_indices):raise ValueError("Cue override coverage incomplete without default")
        changes=[]
        def compare_scope(scope,x,y,fields):
            deltas={}
            for key in fields:
                u,v=x.get(key),y.get(key)
                for n in (u,v):
                    if n is not None and (type(n) not in (int,float) or not math.isfinite(n)):raise ValueError("Invalid metric")
                deltas[key]=None if u is None or v is None else v-u
            return {"scope":scope,"before":x.get("status","pass" if x["passed"] else "fail"),
                    "after":y.get("status","pass" if y["passed"] else "fail"),"deltas":deltas}
        changes.append(compare_scope("timing",a["timing"],b["timing"],("start_offset_ms","duration_delta_ms","decoded_shortfall_ms")))
        if a["levels"] is not None and b["levels"] is not None:
            for x,y in zip(a["levels"]["cues"],b["levels"]["cues"]):
                changes.append(compare_scope("cue:"+str(y["index"]),x,y,("rms_dbfs","peak_dbfs","rms_delta_db","peak_delta_db")))
        for key in ("video","audio"):changes.append(compare_scope("packets:"+key,a["packets"]["streams"][key],b["packets"]["streams"][key],("head_shortfall_ms","tail_shortfall_ms","max_gap_ms")))
        drift=[];unknown=False;failed=False
        for row in changes:
            kind=row["scope"].split(":",1)[0];limit=drift_policy[kind]
            if kind=="cue":limit=overrides.get(int(row["scope"].split(":",1)[1]),limit)
            if limit is None:continue
            for key,delta in row["deltas"].items():
                status="inconclusive" if delta is None else "fail" if abs(delta)>limit+1e-9 else "pass"
                drift.append({"scope":row["scope"],"metric":key,"absolute_delta":None if delta is None else abs(delta),"maximum":limit,"status":status})
                failed|=status=="fail";unknown|=status=="inconclusive"
        if (max_level_drift_db is not None or overrides) and (a["levels"] is None or b["levels"] is None):
            drift.append({"scope":"levels","metric":"cue_coverage","absolute_delta":None,"maximum":max_level_drift_db,"status":"inconclusive"});unknown=True
        drift_status="fail" if failed else "inconclusive" if unknown else "pass" if (overrides or any(v is not None for v in drift_policy.values())) else "not_requested"
        status="fail" if b["status"]=="fail" or failed else "inconclusive" if b["status"]=="inconclusive" or unknown else "pass"
        # Compare dimensionless ratio rather than directly ranking ms against dB.
        def priority(r):
            if r["status"]=="inconclusive":return (2,0,r["scope"],r["metric"])
            ratio=r["absolute_delta"]/r["maximum"] if r["maximum"] else float("inf")
            return (0,-ratio,r["scope"],r["metric"])
        actionable=sorted((r for r in drift if r["status"]!="pass"),key=priority)
        return {"passed":status=="pass","baseline_status":a["status"],"current_report_status":b["status"],"status":status,
                "global_regression":a["passed"] and status!="pass","comparisons":changes,"drift_policy":drift_policy,"drift_status":drift_status,"drift_metrics":drift,"cue_level_drift_db":overrides,"actionable_drift":actionable}
    except (KeyError,TypeError,AttributeError) as exc:raise ValueError("Invalid story quality report") from exc
