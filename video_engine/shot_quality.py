"""Small bounded accumulator for caller-defined reference-time shot windows."""
from math import isfinite

class ShotQualityAccumulator:
    def __init__(self,windows):
        windows=tuple(windows)
        if not 1<=len(windows)<=10000:raise ValueError("Invalid shot window count")
        names=set();last=0.;self.rows=[]
        for name,start,end in windows:
            if not isinstance(name,str) or not name.strip() or name in names or not all(isfinite(x) for x in (start,end)) or not last<=start<end:
                raise ValueError("Invalid or overlapping shot windows")
            names.add(name);last=end
            self.rows.append({"name":name,"start_seconds":start,"end_seconds":end,"frames":0,
                              "timing_bad_frames":0,"pixel_bad_frames":0,"joint_bad_frames":0,
                              "max_timing_error_ms":0.,"max_frame_mae":0.,"sum_mae":0.})
        self.index=0;self.unassigned=0
    def add(self,t,dt,mae,tbad,pbad):
        while self.index<len(self.rows) and t>=self.rows[self.index]["end_seconds"]-1e-9:self.index+=1
        if self.index>=len(self.rows) or t+1e-9<self.rows[self.index]["start_seconds"]:
            self.unassigned+=1;return
        r=self.rows[self.index];r["frames"]+=1;r["timing_bad_frames"]+=tbad;r["pixel_bad_frames"]+=pbad
        r["joint_bad_frames"]+=tbad and pbad;r["max_timing_error_ms"]=max(r["max_timing_error_ms"],dt)
        r["max_frame_mae"]=max(r["max_frame_mae"],mae);r["sum_mae"]+=mae
    def report(self):
        rows=[]
        for r in self.rows:
            row=dict(r);total=row.pop("sum_mae")
            row["mean_mae"]=total/row["frames"] if row["frames"] else None
            row["passed"]=None if not row["frames"] else not(row["timing_bad_frames"] or row["pixel_bad_frames"])
            rows.append(row)
        return {"shots":rows,"unassigned_frames":self.unassigned}
