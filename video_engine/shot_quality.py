"""Small bounded accumulator for caller-defined reference-time shot windows."""
from math import isfinite

class ShotQualityAccumulator:
    def __init__(self,windows,*,min_block_ssim=None,max_unassigned_fraction=None,require_all_shots=False,high_failure_fraction=.25):
        if min_block_ssim is not None and (not isfinite(min_block_ssim) or not -1<=min_block_ssim<=1):raise ValueError("Invalid structural threshold")
        if max_unassigned_fraction is not None and (not isfinite(max_unassigned_fraction) or not 0<=max_unassigned_fraction<=1):raise ValueError("Invalid coverage threshold")
        if type(require_all_shots) is not bool:raise ValueError("Invalid shot coverage option")
        if not isfinite(high_failure_fraction) or not 0<high_failure_fraction<=1:raise ValueError("Invalid severity threshold")
        self.high_failure_fraction=high_failure_fraction
        self.max_unassigned_fraction=max_unassigned_fraction;self.require_all_shots=require_all_shots
        self.min_block_ssim=min_block_ssim
        windows=tuple(windows)
        if not 1<=len(windows)<=10000:raise ValueError("Invalid shot window count")
        names=set();last=0.;self.rows=[]
        for name,start,end in windows:
            if not isinstance(name,str) or not name.strip() or name in names or not all(isfinite(x) for x in (start,end)) or not last<=start<end:
                raise ValueError("Invalid or overlapping shot windows")
            names.add(name);last=end
            self.rows.append({"name":name,"start_seconds":start,"end_seconds":end,"frames":0,
                              "timing_bad_frames":0,"pixel_bad_frames":0,"joint_bad_frames":0,
                              "gap_intervals":0,"gap_excess_ms":0.,"failed_frames":0,"max_timing_error_ms":0.,"max_frame_mae":0.,"sum_mae":0.})
        if min_block_ssim is not None:
            for row in self.rows:row.update(structural_bad_frames=0,min_block_ssim=1.,sum_ssim=0.)
        self.index=0;self.unassigned=0;self.gap_index=0;self.unassigned_gap_ms=0.
    def add(self,t,dt,mae,tbad,pbad,ssim=None):
        if self.min_block_ssim is not None and (ssim is None or not isfinite(ssim) or not -1<=ssim<=1):raise ValueError("Expected structural score")
        while self.index<len(self.rows) and t>=self.rows[self.index]["end_seconds"]-1e-9:self.index+=1
        if self.index>=len(self.rows) or t+1e-9<self.rows[self.index]["start_seconds"]:
            self.unassigned+=1;return
        r=self.rows[self.index];r["frames"]+=1;r["timing_bad_frames"]+=tbad;r["pixel_bad_frames"]+=pbad
        r["failed_frames"]+=bool(tbad or pbad or (self.min_block_ssim is not None and ssim<self.min_block_ssim))
        r["joint_bad_frames"]+=tbad and pbad;r["max_timing_error_ms"]=max(r["max_timing_error_ms"],dt)
        r["max_frame_mae"]=max(r["max_frame_mae"],mae);r["sum_mae"]+=mae
        if self.min_block_ssim is not None:
            r["structural_bad_frames"]+=ssim<self.min_block_ssim;r["min_block_ssim"]=min(r["min_block_ssim"],ssim);r["sum_ssim"]+=ssim
    def add_gap(self,start,end,threshold_ms,*,detail_limit=0):
        """Allocate the excess part of an ordered reference gap to shot windows."""
        if not all(isfinite(v) for v in (start,end,threshold_ms)) or start<0 or end<=start or threshold_ms<=0:raise ValueError("Invalid reference gap")
        start+=threshold_ms/1000
        if start>=end:return {"segments":[],"omitted_segments":0}
        while self.gap_index<len(self.rows) and self.rows[self.gap_index]["end_seconds"]<=start:self.gap_index+=1
        if type(detail_limit) is not int or not 0<=detail_limit<=64:raise ValueError("Invalid gap detail limit")
        assigned=0.;cursor=start;segments=[];count=0
        def segment(a,b,name):
            nonlocal count
            if b-a<=1e-12:return
            count+=1
            if len(segments)<detail_limit:segments.append({"start_seconds":a,"end_seconds":b,"shot":name})
        for i in range(self.gap_index,len(self.rows)):
            r=self.rows[i]
            if r["start_seconds"]>=end:break
            overlap=max(0.,min(end,r["end_seconds"])-max(start,r["start_seconds"]))*1000
            if overlap>1e-9:
                a=max(start,r["start_seconds"]);b=min(end,r["end_seconds"])
                segment(cursor,a,None);segment(a,b,r["name"]);cursor=b
                r["gap_intervals"]+=1;r["gap_excess_ms"]+=overlap;assigned+=overlap
        segment(cursor,end,None)
        self.unassigned_gap_ms+=max(0.,(end-start)*1000-assigned)
        return {"segments":segments,"omitted_segments":count-len(segments)}

    def report(self):
        rows=[]
        for r in self.rows:
            row=dict(r);total=row.pop("sum_mae")
            row["mean_mae"]=total/row["frames"] if row["frames"] else None
            row["passed"]=None if not row["frames"] else not(row["timing_bad_frames"] or row["pixel_bad_frames"])
            if self.min_block_ssim is not None:
                total_ssim=row.pop("sum_ssim");row["mean_block_ssim"]=total_ssim/row["frames"] if row["frames"] else None
                if not row["frames"]:row["min_block_ssim"]=None
                elif row["structural_bad_frames"]:row["passed"]=False
            fraction=row["failed_frames"]/row["frames"] if row["frames"] else None
            row["failed_fraction"]=fraction
            row["severity"]="unverified" if fraction is None else "pass" if fraction==0 else "high" if fraction>=self.high_failure_fraction else "low"
            if row["gap_intervals"] and row["frames"]:
                row["passed"]=False;row["severity"]="high"
            rows.append(row)
        assigned=sum(row["frames"] for row in rows);total=assigned+self.unassigned
        fraction=self.unassigned/total if total else None
        empty=sum(row["frames"]==0 for row in rows)
        reasons=[]
        if self.max_unassigned_fraction is not None and (fraction is None or fraction>self.max_unassigned_fraction):reasons.append("unassigned_frame_limit")
        if self.require_all_shots and empty:reasons.append("empty_shot")
        coverage={"assigned_frames":assigned,"unassigned_fraction":fraction,"empty_shots":empty,"failed_shots":sum(row["passed"] is False for row in rows),
                  "failed_assigned_frames":sum(row["failed_frames"] for row in rows),"unassigned_gap_excess_ms":self.unassigned_gap_ms,"coverage_passed":not reasons,"reasons":reasons}
        return {"shots":rows,"unassigned_frames":self.unassigned,"shot_coverage":coverage}
