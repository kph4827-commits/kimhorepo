"""Bounded packet presentation coverage inspection for completed story movies."""
import json,subprocess
from math import isfinite
from .av_alignment import _boundary

def packet_coverage(packets,stream,*,max_gap_ms=5.,boundary_tolerance_ms=40.):
    """Sort PTS intervals (B-frames may arrive out of order), clip codec padding.

    Metadata endpoints are required. Negative AAC priming and terminal padding
    are reported separately, not mistaken for dialogue timing or decoded audio.
    """
    if not all(type(x) in (int,float) and isfinite(x) and x>=0 for x in (max_gap_ms,boundary_tolerance_ms)):raise ValueError("Invalid packet tolerance")
    boundary=_boundary(stream)
    if boundary is None:return {"passed":False,"reasons":["unknown_stream_boundary"]}
    start,end,_=boundary;intervals=[]
    for packet in packets:
        try:p=float(packet["pts_time"]);d=float(packet["duration_time"])
        except (KeyError,ValueError,TypeError):return {"passed":False,"reasons":["unknown_packet_timing"]}
        if not isfinite(p) or not isfinite(d) or d<=0:return {"passed":False,"reasons":["invalid_packet_timing"]}
        intervals.append((p,p+d))
        if len(intervals)>200000:raise ValueError("Packet limit exceeded")
    if not intervals:return {"passed":False,"reasons":["no_packets"]}
    intervals.sort();raw_start=intervals[0][0];raw_end=max(b for _,b in intervals)
    clipped=[(max(a,start),min(b,end)) for a,b in intervals if b>start and a<end]
    if not clipped:return {"passed":False,"reasons":["no_packet_coverage"]}
    first=clipped[0][0];cursor=clipped[0][1];gap=0.
    for a,b in clipped[1:]:
        gap=max(gap,a-cursor);cursor=max(cursor,b)
    reasons=[];head=max(0.,first-start)*1000;tail=max(0.,end-cursor)*1000
    if head>boundary_tolerance_ms:reasons.append("head_shortfall")
    if tail>boundary_tolerance_ms:reasons.append("tail_shortfall")
    if gap*1000>max_gap_ms:reasons.append("packet_gap")
    return {"passed":not reasons,"reasons":reasons,"packets":len(intervals),"head_shortfall_ms":head,"tail_shortfall_ms":tail,
            "max_gap_ms":gap*1000,"leading_padding_ms":max(0.,start-raw_start)*1000,"trailing_padding_ms":max(0.,raw_end-end)*1000}

def inspect_story_packets(movie,*,max_packets=20000,max_gap_ms=5.,boundary_tolerance_ms=40.):
    """Read bounded ffprobe audio/video packets independently, no decode claim."""
    if type(max_packets) is not int or not 1<=max_packets<=200000:raise ValueError("Invalid packet limit")
    rows={}
    for name,selector in (("video","v:0"),("audio","a:0")):
        meta=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams",selector,
            "-read_intervals",f"%+#{max_packets+1}","-show_entries","stream=start_time,duration,nb_frames:packet=pts_time,duration_time",
            "-of","json",str(movie)],timeout=60))
        streams=meta.get("streams",[]);packets=meta.get("packets",[])
        # ffprobe interval packet limits may count other streams; coverage
        # checks fail closed if the truncated sample does not reach the end.
        if len(packets)>max_packets:
            rows[name]={"passed":False,"reasons":["packet_limit_inconclusive"],"packets_observed":len(packets)};continue
        if not streams:rows[name]={"passed":False,"reasons":["stream_missing"]};continue
        stream=streams[0];expected=stream.get("nb_frames")
        if str(expected).isdigit() and len(packets)!=int(expected):
            rows[name]={"passed":False,"reasons":["packet_count_mismatch"],"packets":len(packets),"expected_packets":int(expected)};continue
        if not str(expected).isdigit() and len(packets)>=max_packets:
            rows[name]={"passed":False,"reasons":["packet_limit_inconclusive"],"packets":len(packets)};continue
        rows[name]=packet_coverage(packets,stream,max_gap_ms=max_gap_ms,boundary_tolerance_ms=boundary_tolerance_ms)
    inconclusive_reasons={"packet_limit_inconclusive","packet_count_mismatch","unknown_stream_boundary","unknown_packet_timing"}
    for row in rows.values():
        row["status"]="pass" if row["passed"] else "inconclusive" if all(r in inconclusive_reasons for r in row["reasons"]) else "fail"
    status="fail" if any(r["status"]=="fail" for r in rows.values()) else "inconclusive" if any(r["status"]=="inconclusive" for r in rows.values()) else "pass"
    return {"passed":status=="pass","status":status,"streams":rows}
