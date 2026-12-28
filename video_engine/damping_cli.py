"""Run deterministic original custom duel cases and optional render smoke checks."""
import argparse,json,sys
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from .choreography import Beat
from .duel_contact import DuelPattern,DuelPair,RootBeat
from .damping_report import write_damping_suite_report,compare_damping_reports
from .planted_feet import evaluate_damping_suite
import os
from tempfile import NamedTemporaryFile

def _atomic_report(report,dest):
    tmp=None
    data=json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+"\n"
    try:
        with NamedTemporaryFile(dir=dest.parent,suffix=".json",delete=False,mode="w",encoding="utf-8") as f:
            tmp=Path(f.name);f.write(data)
        os.replace(tmp,dest)
    finally:
        if tmp is not None:tmp.unlink(missing_ok=True)


def original_cases():
    left=DuelPattern((Beat(0,25,0,1),Beat(.4,20,-.5,1),Beat(.85,64,.7,0),Beat(1.4,25,0,1),Beat(2,25,0,1)))
    right=DuelPattern((Beat(0,25,0,1),Beat(.4,20,.1,1),Beat(.92,61,.4,0),Beat(1.4,25,0,1),Beat(2,25,0,1)))
    wide=DuelPair(left,right,(RootBeat(0,0,0),RootBeat(.45,-18,24),RootBeat(.85,32,-20),RootBeat(1.4,-25,-5),RootBeat(2,0,0)),True)
    compact=replace(wide,root_beats=(RootBeat(0,0,0),RootBeat(.45,-10,15),RootBeat(.85,28,-18),RootBeat(1.4,-20,-3),RootBeat(2,0,0)))
    return (("wide",wide),("compact",compact))

def render_smoke(cases,*,seconds=2.,verify_pixels=False,contact_regions=False,min_contact_visible_fraction=None,max_sample_timestamp_error_ms=None,max_contact_gap_ms=None,verify_audio_sync=False):
    """Render baseline and selected original motion; inspect actual streams.

    Smoke verification checks export integrity, not perceptual quality or
    contact accuracy inside the decoded frames.
    """
    from math import ceil,isfinite
    from .duel_movie import make_duel
    from .probe import inspect_video
    if not isfinite(seconds) or not .25<=seconds<=2:raise ValueError("Invalid smoke length")
    if min_contact_visible_fraction is not None and not contact_regions:raise ValueError("Visibility gate requires contact regions")
    if max_contact_gap_ms is not None and not contact_regions:raise ValueError("Contact gap gate requires contact regions")
    if type(verify_audio_sync) is not bool or (verify_audio_sync and not contact_regions):raise ValueError("Audio sync requires contact regions")
    if verify_audio_sync and max_contact_gap_ms is None:max_contact_gap_ms=23.
    cases=tuple(cases)
    if not 1<=len(cases)<=2:raise ValueError("Smoke supports at most two cases")
    chosen,_=evaluate_damping_suite(cases,1280,720)
    results=[]
    with TemporaryDirectory() as d:
        for i,(name,style) in enumerate(cases):
            for variant,pattern in (("baseline",replace(style,root_damping=0.)),("selected",chosen[name])):
                p=Path(d)/f"{i}-{variant}.mp4"
                n=make_duel(p,seconds=seconds,preset="preview",ik=True,contact_vfx=True,style=pattern)
                streams=inspect_video(p)["streams"]
                v=next(s for s in streams if s["codec_type"]=="video");audio=next((s for s in streams if s["codec_type"]=="audio"),None)
                actual=int(v["nb_frames"]) if str(v.get("nb_frames","")).isdigit() else None
                ok=n==ceil(seconds*24)==actual and (v["width"],v["height"])==(640,360) and v["codec_name"]=="h264" and audio is not None and audio["codec_name"]=="aac"
                row={"case":name,"variant":variant,"frames":n,"container_frames":actual,"bytes":p.stat().st_size,"passed":ok}
                if (verify_pixels or contact_regions or max_sample_timestamp_error_ms is not None) and ok:
                    from .duel_render_fidelity import inspect_duel_fidelity
                    row["fidelity"]=inspect_duel_fidelity(p,pattern,n,contact_samples=contact_regions,regional_metrics=contact_regions,max_region_mae=15. if contact_regions else None,min_contact_visible_fraction=min_contact_visible_fraction,max_sample_timestamp_error_ms=max_sample_timestamp_error_ms,max_contact_gap_ms=max_contact_gap_ms)
                    row["passed"]=row["passed"] and row["fidelity"]["passed"]
                    if verify_audio_sync:
                        from .duel_audio_sync import inspect_duel_audio_sync
                        row["audio_sync"]=inspect_duel_audio_sync(p,row["fidelity"]["timestamp_verification"]["contacts"])
                        row["passed"]=row["passed"] and row["audio_sync"]["status"]=="pass"
                results.append(row)
    return {"passed":all(r["passed"] for r in results),"renders":results}

def main(argv=None):
    import subprocess
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("destination",type=Path);p.add_argument("--baseline",type=Path)
    p.add_argument("--render-smoke",action="store_true")
    p.add_argument("--verify-pixels",action="store_true")
    p.add_argument("--contact-regions",action="store_true")
    p.add_argument("--min-contact-visible-fraction",type=float)
    p.add_argument("--max-sample-timestamp-error-ms",type=float);p.add_argument("--max-contact-gap-ms",type=float)
    p.add_argument("--verify-audio-sync",action="store_true")
    a=p.parse_args(argv)
    try:
        baseline=None
        if a.baseline is not None:
            if a.destination.resolve()==a.baseline.resolve():raise ValueError("Output aliases baseline")
            if a.baseline.stat().st_size>4*1024**2:raise ValueError("Baseline too large")
            baseline=json.loads(a.baseline.read_text())
        cases=original_cases()
        with TemporaryDirectory(dir=a.destination.parent) as d:report=write_damping_suite_report(cases,1280,720,Path(d)/"report.json")
        if baseline is not None:report["regression"]=compare_damping_reports(baseline,report)
        if a.min_contact_visible_fraction is not None and not a.contact_regions:raise ValueError("Visibility gate requires --contact-regions")
        if a.render_smoke or a.verify_pixels or a.contact_regions or a.max_sample_timestamp_error_ms is not None or a.max_contact_gap_ms is not None or a.verify_audio_sync:report["render_smoke"]=render_smoke(cases,verify_pixels=a.verify_pixels,contact_regions=a.contact_regions,min_contact_visible_fraction=a.min_contact_visible_fraction,max_sample_timestamp_error_ms=a.max_sample_timestamp_error_ms,max_contact_gap_ms=a.max_contact_gap_ms,verify_audio_sync=a.verify_audio_sync)
        _atomic_report(report,a.destination)
        passed=report["evaluation"]["passed"] and report.get("regression",{}).get("passed",True) and report.get("render_smoke",{}).get("passed",True)
        print(json.dumps({"passed":passed,"case_count":len(cases)}))
        return 0 if passed else 3
    except (OSError,ValueError,KeyError,TypeError,RuntimeError,subprocess.SubprocessError) as exc:
        print(f"Damping error: {exc}",file=sys.stderr);return 2

if __name__=="__main__":raise SystemExit(main())
