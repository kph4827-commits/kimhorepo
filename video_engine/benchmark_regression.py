"""Compare repeatable CPU scene benchmark reports, not isolated encoder speeds."""
from math import isfinite

def _number(value,*,positive=False):
    if type(value) not in (int,float) or not isfinite(value) or value<0 or (positive and value==0):
        raise ValueError("Invalid benchmark value")
    return value

def _index(report):
    if report.get("schema_version")!=1:raise ValueError("Unknown benchmark schema")
    results={}
    for scene in report["scenes"]:
        name=scene["name"]
        if not isinstance(name,str) or not name.strip():raise ValueError("Invalid scene name")
        for m in scene["measurements"]:
            p=m["profile"];key=(name,p["crf"],p["preset"])
            if key in results:raise ValueError("Duplicate scene/profile measurement")
            identity=tuple(_number(v,positive=True) for v in (scene["width"],scene["height"],scene["fps"],m["frames"],m["repetitions"]))+(m["input_sha256"],)
            if not isinstance(identity[-1],str) or not identity[-1]:raise ValueError("Missing input digest")
            mad=m.get("median_absolute_deviation_seconds")
            results[key]=(identity,_number(m["median_seconds"],positive=True),_number(m["median_output_bytes"],positive=True),_number(m["rgb_quality"]["median_mse"]),None if mad is None else _number(mad))
    if not results:raise ValueError("Empty benchmark")
    return results

def _mode(report):
    mode=report.get("manifest_provenance",{}).get("input_mode","stream")
    if mode not in ("stream","cached_preflight"):raise ValueError("Unknown benchmark input mode")
    return mode

def compare_benchmark_reports(baseline,current,*,max_time_increase=.20,max_size_increase=.10,max_mse_increase=1.,time_noise_seconds=0.,max_relative_mad=None):
    """Reject changes to host metadata, per-scene geometry, frame hash or trials.

    Time and size thresholds are fractional increases; MSE threshold is absolute
    RGB squared-error delta. Matching metadata is necessary, not a guarantee of
    identical CPU load or hardware. Each scene/profile pair is gated separately.
    Optional absolute time noise floor ignores tiny time increases; other gates remain active.
    Optional maximum relative MAD makes timing inconclusive for missing or noisy
    measurements; size and MSE gates remain decisive. Historical medians lack
    a pooled MAD and are intentionally inconclusive under this policy.
    """
    for v in (max_time_increase,max_size_increase,max_mse_increase,time_noise_seconds):_number(v)
    if max_relative_mad is not None:_number(max_relative_mad)
    if not baseline.get("environment") or baseline["environment"]!=current.get("environment"):
        raise ValueError("Benchmark environment mismatch")
    if _mode(baseline)!=_mode(current):raise ValueError("Benchmark input mode mismatch")
    a,b=_index(baseline),_index(current)
    if a.keys()!=b.keys():raise ValueError("Scene/profile set mismatch")
    rows=[]
    for key in sorted(a):
        ai,t0,s0,q0,m0=a[key];bi,t1,s1,q1,m1=b[key]
        if ai!=bi:raise ValueError("Input identity mismatch: "+key[0])
        dt=t1/t0-1;ds=s1/s0-1;dq=q1-q0
        reasons=tuple(name for name,delta,limit in (("time",dt,max_time_increase),("size",ds,max_size_increase),("mse",dq,max_mse_increase)) if delta>limit+1e-12 and (name!="time" or t1-t0>time_noise_seconds+1e-12))
        timing_unverified=max_relative_mad is not None and (m0 is None or m1 is None or m0/t0>max_relative_mad or m1/t1>max_relative_mad)
        # Do not assert a time regression from an explicitly noisy comparison.
        # Independent size/quality regressions remain decisive.
        if timing_unverified:reasons=tuple(r for r in reasons if r!="time")
        status="regression" if reasons else "inconclusive" if timing_unverified else "pass"
        rows.append({"baseline_relative_mad":None if m0 is None else m0/t0,"current_relative_mad":None if m1 is None else m1/t1,"status":status,"timing_inconclusive":timing_unverified,"scene":key[0],"profile":{"crf":key[1],"preset":key[2]},"time_change":dt,"time_change_seconds":t1-t0,"size_change":ds,"mse_change":dq,"regressions":reasons,"passed":status=="pass"})
    return {"passed":all(row["passed"] for row in rows),"comparisons":rows,"inconclusive":any(row["status"]=="inconclusive" for row in rows)}

def historical_benchmark_baseline(reports):
    """Median of compatible historical run medians, with explicit sample count.

    Returns only fields consumed by compare_benchmark_reports; no fabricated
    per-run or aggregate measurements. Reports must share exact input IDs and
    recorded environment. CPU load variation can still affect wall time.
    """
    from statistics import median
    reports=tuple(reports)
    if not 3<=len(reports)<=100:raise ValueError("Expected 3–100 historical reports")
    env=reports[0].get("environment")
    if not env or any(r.get("environment")!=env for r in reports):raise ValueError("Benchmark environment mismatch")
    mode=_mode(reports[0])
    if any(_mode(r)!=mode for r in reports):raise ValueError("Benchmark input mode mismatch")
    indices=[_index(r) for r in reports];first=indices[0]
    if any(idx.keys()!=first.keys() for idx in indices):raise ValueError("Scene/profile set mismatch")
    scenes={}
    for key in sorted(first):
        rows=[idx[key] for idx in indices];ident=rows[0][0]
        if any(row[0]!=ident for row in rows):raise ValueError("Input identity mismatch: "+key[0])
        width,height,fps,frames,repetitions,digest=ident
        name,crf,preset=key
        scene=scenes.setdefault(name,{"name":name,"width":width,"height":height,"fps":fps,"measurements":[]})
        if (scene["width"],scene["height"],scene["fps"])!=(width,height,fps):raise ValueError("Inconsistent scene geometry")
        scene["measurements"].append({"profile":{"crf":crf,"preset":preset},"frames":frames,"repetitions":repetitions,
            "input_sha256":digest,"median_seconds":median(row[1] for row in rows),
            "median_output_bytes":median(row[2] for row in rows),"rgb_quality":{"median_mse":median(row[3] for row in rows)}})
    return {"schema_version":1,"environment":dict(env),"scenes":list(scenes.values()),"historical_runs":len(reports),"manifest_provenance":{"input_mode":mode},
            "notes":"Median of compatible historical run medians, not a single encoding run."}
