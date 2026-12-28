"""Compare profiles on a matched workload; MAD bands are diagnostic, not confidence intervals."""
from .benchmark_regression import _index,_number,_mode

def rank_benchmark_profiles(report,*,max_relative_mad=.1):
    _number(max_relative_mad)
    _mode(report)
    idx=_index(report);profiles=sorted({k[1:] for k in idx});scenes=sorted({k[0] for k in idx})
    if len(profiles)<2:raise ValueError("At least two profiles required")
    rows=[]
    for crf,preset in profiles:
        seconds=size=mad=weighted=pixels=0.;reliable=True
        for scene in scenes:
            key=(scene,crf,preset)
            if key not in idx:raise ValueError("Incomplete scene/profile matrix")
            identity,t,s,q,d=idx[key]
            if identity!=idx.get((scene,*profiles[0]),(None,))[0]:raise ValueError("Input identity mismatch")
            weight=identity[0]*identity[1]*identity[3]
            seconds+=t;size+=s;weighted+=q*weight;pixels+=weight
            reliable=reliable and d is not None and d/t<=max_relative_mad and identity[4]>=3
            if d is not None:mad+=d
        rows.append({"crf":crf,"preset":preset,"sum_median_seconds":seconds,"sum_median_bytes":size,
                     "pixel_weighted_mse":weighted/pixels,"timing_reliable":reliable,
                     "timing_band_seconds":[max(0.,seconds-mad),seconds+mad] if reliable else None})
    for row in rows:
        dominated=[]
        for other in rows:
            if other is row or not(row["timing_reliable"] and other["timing_reliable"]):continue
            a,b=other["timing_band_seconds"][1],row["timing_band_seconds"][0]
            c,d=other["sum_median_bytes"],row["sum_median_bytes"]
            e,f=other["pixel_weighted_mse"],row["pixel_weighted_mse"]
            if a<=b and c<=d and e<=f and (a<b or c<d or e<f):dominated.append({"crf":other["crf"],"preset":other["preset"]})
        row["dominated_by"]=dominated
    return {"schema_version":1,"scenes":len(scenes),"profiles":rows,
            "timing_inconclusive":not all(r["timing_reliable"] for r in rows),
            "frontier":[{"crf":r["crf"],"preset":r["preset"]} for r in rows if not r["dominated_by"]],
            "notes":"Undominated is not best; sums of per-scene medians and MAD bands are descriptive, not confidence intervals."}


def filter_benchmark_candidates(ranking,*,max_total_bytes=None,max_pixel_weighted_mse=None,max_seconds=None):
    """Filter measured candidates; do not infer timing from noisy medians.

    The byte budget is the sum of per-scene median file sizes, not a bound
    on any individual future encode. Time uses the descriptive upper MAD band.
    """
    budgets={"max_total_bytes":max_total_bytes,"max_pixel_weighted_mse":max_pixel_weighted_mse,"max_seconds":max_seconds}
    if all(v is None for v in budgets.values()):raise ValueError("At least one budget required")
    for k,v in budgets.items():
        if v is not None:_number(v,positive=k!="max_pixel_weighted_mse")
    rows=[]
    for p in ranking["profiles"]:
        reasons=[]
        for field,key in (("sum_median_bytes","max_total_bytes"),("pixel_weighted_mse","max_pixel_weighted_mse")):
            if budgets[key] is not None and p[field]>budgets[key]:reasons.append(key)
        band=p["timing_band_seconds"]
        if max_seconds is not None and p["timing_reliable"] and band[1]>max_seconds:reasons.append("max_seconds")
        status="rejected" if reasons else "unverified" if not p["timing_reliable"] else "eligible"
        rows.append({"crf":p["crf"],"preset":p["preset"],"status":status,"exceeded_budgets":reasons})
    eligible=[r for r in rows if r["status"]=="eligible"]
    pending=any(r["status"]=="unverified" for r in rows)
    return {"budgets":budgets,"profiles":rows,"eligible":eligible,"status":"inconclusive" if pending else "measured" if eligible else "no_match"}
