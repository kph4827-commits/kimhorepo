"""Bounded, read-only batch QA comparisons from local report pairs."""
import json,os
from pathlib import Path
from tempfile import NamedTemporaryFile
from .quality_report import compare_quality_reports
from .quality_report_cli import read_report

def compare_quality_batch(manifest,destination,**gates):
    """Local manifest pairs, per-case pass/failure/inconclusive/missing/invalid.

    Invalid pairs are reported without preventing independent valid comparisons.
    Input paths are confined to the manifest directory and omitted from output.
    """
    source=Path(manifest).resolve(strict=True);root=source.parent;dest=Path(destination)
    with source.open("rb") as f:raw=f.read(65537)
    if len(raw)>65536:raise ValueError("Manifest too large")
    obj=json.loads(raw)
    if not isinstance(obj,dict) or not isinstance(obj.get("cases"),list) or not 1<=len(obj["cases"])<=12:raise ValueError("Expected 1–12 cases")
    names=set();pairs=[];protected={source}
    for row in obj["cases"]:
        if not isinstance(row,dict) or not isinstance(row.get("name"),str) or not row["name"].strip() or row["name"] in names:raise ValueError("Invalid case name")
        names.add(row["name"]);paths=[]
        for key in ("baseline","current"):
            value=row.get(key)
            if not isinstance(value,str) or Path(value).is_absolute():raise ValueError("Expected local relative input path")
            path=(root/value).resolve()
            if not path.is_relative_to(root):raise ValueError("Input escapes manifest directory")
            paths.append(path);protected.add(path)
        pairs.append((row["name"],*paths))
    if dest.resolve() in protected:raise ValueError("Output aliases input")
    rows=[];counts={k:0 for k in ("pass","failure","inconclusive","missing","invalid")}
    for name,a,b in pairs:
        if not a.is_file() or not b.is_file():row={"case":name,"status":"missing"}
        else:
            try:
                if a.resolve()!=a or b.resolve()!=b:raise ValueError("Input path changed")
                baseline,current=read_report(a),read_report(b)
                result=compare_quality_reports(baseline,current,**gates);c=current["comparison"]
                failed=bool(c["timing_bad_frames"] or c["pixel_bad_frames"] or c.get("structural_bad_frames",0) or c["reference_gaps"]["excess_intervals"] or any(r["regressions"] for r in result["metric_deltas"]))
                row={"case":name,"status":"pass" if result["passed"] else "failure" if failed else "inconclusive","result":result}
            except (OSError,ValueError,KeyError,TypeError,AttributeError):row={"case":name,"status":"invalid"}
        counts[row["status"]]+=1;rows.append(row)
    payload={"schema_version":1,"report_type":"quality_batch","passed":counts["pass"]==len(rows),"gates":gates,"counts":counts,"cases":rows}
    data=json.dumps(payload,allow_nan=False,ensure_ascii=False,indent=2)+"\n";tmp=None
    try:
        with NamedTemporaryFile(dir=dest.parent,suffix=".json",delete=False,mode="w",encoding="utf-8") as f:
            tmp=Path(f.name);f.write(data)
        os.replace(tmp,dest)
    finally:
        if tmp is not None:tmp.unlink(missing_ok=True)
    return json.loads(data)
