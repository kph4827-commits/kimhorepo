"""Inspect or compare actual locally encoded video frames using FFmpeg."""
import json
import subprocess
from contextlib import closing
from itertools import zip_longest
from pathlib import Path
from math import log10,isfinite
import numpy as np
from PIL import Image
from .temporal_quality import TemporalAccumulator,LuminanceAccumulator,rgb_difference
from .structural_quality import block_luma_ssim
from .frame_timing import inspect_frame_timing,inspect_vfr_timing,inspect_timestamp_alignment,_video_pts
from .av_alignment import inspect_av_alignment

def _metadata(path,max_pixels):
    path=Path(path).resolve(strict=True)
    if type(max_pixels) is not int or max_pixels<1:raise ValueError("Invalid pixel limit")
    meta=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0",
      "-show_entries","stream=width,height,codec_name","-of","json",str(path)]))
    streams=meta.get("streams",[])
    if not streams:raise ValueError("No video stream")
    w,h=streams[0]["width"],streams[0]["height"]
    if w<1 or h<1 or w*h>max_pixels:raise ValueError("Decoded frame exceeds configured pixel limit")
    return path,w,h,streams[0]["codec_name"]

def _decode_rgb(path,w,h):
    expected=w*h*3
    args=["ffmpeg","-nostdin","-v","error","-noautorotate","-i",str(path),"-map","0:v:0",
          "-vsync","0","-f","rawvideo","-pix_fmt","rgb24","pipe:1"]
    with subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL) as proc:
        try:
            while True:
                data=proc.stdout.read(expected)
                if not data:break
                if len(data)!=expected:raise RuntimeError("Partial decoded frame")
                yield Image.frombytes("RGB",(w,h),data)
            if proc.wait()!=0:raise RuntimeError("Video decode failed")
        except BaseException:
            if proc.poll() is None:proc.kill()
            raise

def _record_action_static_span(window,end_exclusive,cap):
    run=window["current_static_run"]
    if cap is None or run<=window["max_static_run_limit"]:return
    window["static_repair_span_count"]+=1
    if len(window["static_repair_spans"])<cap:
        window["static_repair_spans"].append([end_exclusive-1-run,end_exclusive])


def inspect_mp4(path,*,static_threshold=.003,cut_threshold=.32,max_pixels=3840*2160,expected_fps=None,tolerance_ms=1.,av_tolerance_ms=None,require_audio=True,vfr_gap_limits=None,reference_timestamps=None,relative_timestamps=True,luminance=False,regions=None,region_active_thresholds=None,region_motion_windows=None,hold_ranges=None,max_hold_change=.003,max_frames=None,max_decoded_rgb_bytes=None,seam_boundaries=None,max_seam_change=.08,seam_boundary_limits=None,seam_context_pairs=0,max_seam_context_ratio=None,seam_boundary_context_limits=None,scene_motion_windows=None,scene_static_thresholds=None,scene_action_windows=None,include_static_span=False,static_span_limit=None,action_static_span_limit=None,include_highlights=False,highlight_fraction_limit=None,include_dark_span=False,dark_span_limit=None):
    """Inspect a full video; optional budget limits RGB payload processed by metrics.
    include_static_span returns inclusive zero-based global freeze bounds in the
    existing one-pass report (earliest tie); no second decode is needed.
    """
    if type(include_static_span) is not bool:raise ValueError("Invalid static span setting")
    if dark_span_limit is not None and (not luminance or type(dark_span_limit) is not int or not 1<=dark_span_limit<=256):raise ValueError("Invalid dark span limit")
    if static_span_limit is not None and (type(static_span_limit) is not int or not 1<=static_span_limit<=256):raise ValueError("Invalid static span limit")
    if action_static_span_limit is not None and (type(action_static_span_limit) is not int or not 1<=action_static_span_limit<=32 or scene_action_windows is None):raise ValueError("Invalid action static span limit")
    if max_frames is not None and (type(max_frames) is not int or max_frames<2):raise ValueError("Invalid inspection frame limit")
    if max_decoded_rgb_bytes is not None and (type(max_decoded_rgb_bytes) is not int or max_decoded_rgb_bytes<1):raise ValueError("Invalid decoded RGB budget")
    if expected_fps is not None and vfr_gap_limits is not None:raise ValueError("Choose CFR or VFR timing policy")
    points=None
    if seam_boundaries is not None:
        if not isinstance(seam_boundaries,(list,tuple)) or len(seam_boundaries)>256 or any(type(i) is not int or i<1 for i in seam_boundaries) or len(set(seam_boundaries))!=len(seam_boundaries):raise ValueError("Invalid seam boundaries")
        if type(max_seam_change) not in (int,float) or not isfinite(max_seam_change) or not 0<=max_seam_change<=1:raise ValueError("Invalid seam limit")
        points=set(seam_boundaries)
        if max_frames is not None and points and max(points)>=max_frames:raise ValueError("Seam frame limit exceeded")
    limits=_seam_boundary_limits(points,seam_boundary_limits)
    _validate_seam_context(seam_context_pairs,max_seam_context_ratio)
    if seam_context_pairs and points is None:raise ValueError("Seam context requires boundaries")
    _validate_boundary_context_limits(points,seam_context_pairs,seam_boundary_context_limits)
    context_indices=_seam_pair_indices(points,seam_context_pairs) if seam_context_pairs else set()
    changes={};seams=[];motion_rows=[];motion_index=0
    if scene_static_thresholds is not None and (not isinstance(scene_motion_windows,(list,tuple)) or not isinstance(scene_static_thresholds,(list,tuple)) or len(scene_static_thresholds)!=len(scene_motion_windows) or any(type(v) not in (int,float) or not isfinite(v) or not 0<=v<=1 for v in scene_static_thresholds)):
        raise ValueError("Invalid scene static thresholds")
    if scene_motion_windows is not None:
        if not isinstance(scene_motion_windows,(list,tuple)) or not 1<=len(scene_motion_windows)<=257:
            raise ValueError("Invalid scene motion windows")
        cursor=0
        for j,row in enumerate(scene_motion_windows):
            if (not isinstance(row,(list,tuple)) or len(row)!=2 or any(type(i) is not int for i in row) or
                row[0]!=cursor or not cursor<row[1]<=1000000):
                raise ValueError("Invalid scene motion window")
            start,end=row;cursor=end
            motion_rows.append({"start_frame":start,"end_frame_exclusive":end,"pairs":0,"sum_change":0.,"peak_change":None,"peak_frame":None,"static_pairs":0,"max_static_run":0,"current_static_run":0,"max_active_run":0,"current_active_run":0,"max_active_run_start_frame":None,"max_static_run_start_frame":None})
            if scene_static_thresholds is not None:motion_rows[-1]["static_threshold"]=scene_static_thresholds[j]
    if scene_action_windows is not None:
        if not isinstance(scene_action_windows,(list,tuple)) or not motion_rows or len(scene_action_windows)!=len(motion_rows):raise ValueError("Invalid scene action windows")
        total_windows=0
        for scene,windows in zip(motion_rows,scene_action_windows):
            if not isinstance(windows,(list,tuple)) or len(windows)>128:raise ValueError("Invalid scene action windows")
            total_windows+=len(windows)
            if total_windows>1024:raise ValueError("Scene action window budget exceeded")
            cursor=0;length=scene["end_frame_exclusive"]-scene["start_frame"];prepared=[]
            for window in windows:
                if not isinstance(window,dict) or not {"start_frame","end_frame_exclusive"}<=set(window) or set(window)-{"start_frame","end_frame_exclusive","min_active_pairs","max_active_pairs","max_static_run"} or not ({"min_active_pairs","max_active_pairs","max_static_run"}&set(window)):raise ValueError("Invalid scene action window")
                a,b=window["start_frame"],window["end_frame_exclusive"]
                if type(a) is not int or type(b) is not int or not cursor<=a<b<=length or b-a<2:raise ValueError("Invalid scene action window range")
                low=window.get("min_active_pairs",0);high=window.get("max_active_pairs",b-a-1)
                if type(low) is not int or type(high) is not int or not 0<=low<=high<=b-a-1:raise ValueError("Invalid scene action pair limit")
                cursor=b;prepared.append({"start_frame":scene["start_frame"]+a,"end_frame_exclusive":scene["start_frame"]+b,"min_active_pairs":low,"max_active_pairs":high,"pairs":0,"active_pairs":0})
                if "max_static_run" in window:
                    limit=window["max_static_run"]
                    if type(limit) is not int or not 0<=limit<=b-a-1:raise ValueError("Invalid scene action static run limit")
                    prepared[-1].update(max_static_run_limit=limit,max_static_run=0,max_static_run_start_frame=None,current_static_run=0)
                    if action_static_span_limit is not None:prepared[-1].update(static_repair_spans=[],static_repair_span_count=0)
            scene["action_windows"]=prepared;scene["action_index"]=0
    path,w,h,codec=_metadata(path,max_pixels)
    frame_bytes=w*h*3
    rgb_frame_limit=None if max_decoded_rgb_bytes is None else max_decoded_rgb_bytes//frame_bytes
    if rgb_frame_limit is not None and rgb_frame_limit<2:raise ValueError("Decoded RGB budget exceeded")
    acc=TemporalAccumulator(static_threshold=static_threshold,cut_threshold=cut_threshold,reuse_difference_buffer=True,static_span_limit=static_span_limit)
    if type(luminance) is not bool:raise ValueError("Invalid luminance option")
    if type(include_highlights) is not bool or (include_highlights and not luminance):raise ValueError("Highlight metrics require luminance inspection")
    if highlight_fraction_limit is not None and not (luminance and include_highlights):raise ValueError("Highlight fraction limit requires highlight inspection")
    if type(include_dark_span) is not bool or (include_dark_span and not luminance):raise ValueError("Dark span requires luminance diagnostics")
    luma=LuminanceAccumulator(include_highlights=include_highlights,highlight_fraction_limit=highlight_fraction_limit,include_dark_span=include_dark_span,dark_span_limit=dark_span_limit) if luminance else None
    _validate_region_thresholds(regions,region_active_thresholds)
    _validate_region_motion_windows(regions,region_motion_windows,max_frames)
    regional=RegionDifferenceAccumulator(regions,active_thresholds=region_active_thresholds,windows=region_motion_windows) if regions is not None else None
    holds=HoldDifferenceAccumulator(hold_ranges,max_change=max_hold_change) if hold_ranges is not None else None
    with closing(_decode_rgb(path,w,h)) as frames:
        for frame in frames:
            if max_frames is not None and acc.count>=max_frames:raise ValueError("Inspection frame limit exceeded")
            if rgb_frame_limit is not None and acc.count>=rgb_frame_limit:raise ValueError("Decoded RGB budget exceeded")
            difference=acc.add(frame)
            if motion_rows:
                index=acc.count-1
                while motion_index<len(motion_rows) and index>=motion_rows[motion_index]["end_frame_exclusive"]:motion_index+=1
                if motion_index<len(motion_rows):
                    row=motion_rows[motion_index]
                    if index>row["start_frame"]:
                        row["pairs"]+=1;row["sum_change"]+=acc.last_change
                        if row["peak_change"] is None or acc.last_change>row["peak_change"]:
                            row["peak_change"]=acc.last_change;row["peak_frame"]=index
                        active=acc.last_change>row.get("static_threshold",static_threshold)
                        if "action_windows" in row:
                            windows=row["action_windows"];j=row["action_index"]
                            while j<len(windows) and index>=windows[j]["end_frame_exclusive"]:j+=1
                            row["action_index"]=j
                            if j<len(windows) and index>windows[j]["start_frame"]:
                                window=windows[j];window["pairs"]+=1;window["active_pairs"]+=int(active)
                                if "max_static_run_limit" in window:
                                    if active:
                                        _record_action_static_span(window,index,action_static_span_limit)
                                        window["current_static_run"]=0
                                    else:window["current_static_run"]+=1
                                    if window["current_static_run"]>window["max_static_run"]:
                                        window["max_static_run"]=window["current_static_run"];window["max_static_run_start_frame"]=index-window["max_static_run"]+1
                        if not active:
                            row["static_pairs"]+=1;row["current_static_run"]+=1;row["current_active_run"]=0
                            if row["current_static_run"]>row["max_static_run"]:
                                row["max_static_run"]=row["current_static_run"];row["max_static_run_start_frame"]=index-row["max_static_run"]+1
                        else:
                            row["current_static_run"]=0;row["current_active_run"]+=1
                            if row["current_active_run"]>row["max_active_run"]:
                                row["max_active_run"]=row["current_active_run"];row["max_active_run_start_frame"]=index-row["max_active_run"]+1
            if acc.count-1 in context_indices:changes[acc.count-1]=acc.last_change
            if points is not None and acc.count-1 in points:
                limit=limits.get(acc.count-1,max_seam_change)
                row={"frame":acc.count-1,"change":acc.last_change,"passed":acc.last_change<=limit}
                if seam_boundary_limits is not None:row["limit"]=limit
                seams.append(row)
            if luma is not None:luma.add_rgb(acc.previous)
            if regional is not None:regional.add(difference,frame.size)
            if holds is not None:holds.add(difference,change=acc.last_change)
    result={"width":w,"height":h,"codec":codec,"quality":acc.report(include_static_span=include_static_span)}
    if max_decoded_rgb_bytes is not None:result["processed_rgb_bytes"]=acc.count*frame_bytes
    if scene_motion_windows is not None:
        for row in motion_rows:
            total=row.pop("sum_change");row.pop("current_static_run");row.pop("current_active_run")
            row["mean_change"]=total/row["pairs"] if row["pairs"] else None
            row["static_fraction"]=row["static_pairs"]/row["pairs"] if row["pairs"] else None
            if "action_windows" in row:
                row.pop("action_index")
                for window in row["action_windows"]:
                    window["passed"]=window["pairs"]==window["end_frame_exclusive"]-window["start_frame"]-1 and window["min_active_pairs"]<=window["active_pairs"]<=window["max_active_pairs"]
                    if "max_static_run_limit" in window:
                        if action_static_span_limit is not None:
                            _record_action_static_span(window,window["start_frame"]+window["pairs"]+1,action_static_span_limit)
                            window["static_repair_spans_truncated"]=window["static_repair_span_count"]>len(window["static_repair_spans"])
                        window.pop("current_static_run");window["passed"] &= window["max_static_run"]<=window["max_static_run_limit"]
        result["scene_motion"]=motion_rows
    if luma is not None:result["luminance"]=luma.report()
    if regional is not None:result["regions"]=regional.report()
    if region_motion_windows is not None:result["region_motion_windows"]=regional.report_windows()
    if holds is not None:result["holds"]=holds.report()
    if points is not None:
        if len(seams)!=len(points):raise ValueError("Boundary outside decoded video")
        if seam_context_pairs:_apply_seam_context(seams,points,changes,seam_context_pairs,max_seam_context_ratio,seam_boundary_context_limits)
        result["seams"]={"passed":all(s["passed"] for s in seams),"measurements":seams,"limit":max_seam_change}
    if expected_fps is not None:
        result["timing"]=inspect_frame_timing(path,expected_fps=expected_fps,tolerance_ms=tolerance_ms,
                                               expected_frames=result["quality"]["frames"])
    if vfr_gap_limits is not None:
        lo,hi=vfr_gap_limits
        result["timing"]=inspect_vfr_timing(path,min_gap_ms=lo,max_gap_ms=hi,expected_frames=result["quality"]["frames"])
    if reference_timestamps is not None:
        result["timestamp_alignment"]=inspect_timestamp_alignment(path,reference_timestamps,tolerance_ms=tolerance_ms,relative=relative_timestamps)
    if av_tolerance_ms is not None:
        result["av_alignment"]=inspect_av_alignment(path,tolerance_ms=av_tolerance_ms,require_audio=require_audio)
    return result

def compare_mp4(path,reference_frames,*,max_pixels=3840*2160,structural=False,block=8,max_frames=None,max_mean_mae=None,max_frame_mae=None,max_bad_frame_fraction=None,max_consecutive_bad_frames=None,min_psnr_db=None,min_frame_psnr_db=None,region_px=None,pixel_error_threshold=None,max_error_pixel_fraction=None,max_worst_error_pixel_fraction=None,min_worst_block_ssim=None,min_exact_frame_fraction=None,exact_prefilter=False,max_compared_rgb_bytes=None):
    """Compare decoded RGB to exact, ordered reference images. One frame at a time.

    MSE/MAE and aggregate PSNR measure pixel error, not perceived quality.
    Reference frame count and dimensions must match the decoded stream.
    """
    if max_frames is not None and (type(max_frames) is not int or max_frames<1):raise ValueError("Invalid comparison frame limit")
    if max_compared_rgb_bytes is not None and (type(max_compared_rgb_bytes) is not int or max_compared_rgb_bytes<1):raise ValueError("Invalid compared RGB budget")
    from math import isfinite
    if type(exact_prefilter) is not bool:raise ValueError("Invalid exact prefilter policy")
    if min_exact_frame_fraction is not None and (type(min_exact_frame_fraction) not in (int,float) or not isfinite(min_exact_frame_fraction) or not 0<=min_exact_frame_fraction<=1):raise ValueError("Invalid exact frame fraction")
    if structural and (type(block) is not int or block<1):raise ValueError("Invalid block size")
    if min_worst_block_ssim is not None and (not structural or type(min_worst_block_ssim) not in (int,float) or not isfinite(min_worst_block_ssim) or not -1<=min_worst_block_ssim<=1):raise ValueError("Invalid structural quality limit")
    for limit in (min_psnr_db,min_frame_psnr_db):
        if limit is not None and (type(limit) not in (int,float) or not isfinite(limit) or limit<0):raise ValueError("Invalid PSNR limit")
    for name,limit in (("mean",max_mean_mae),("frame",max_frame_mae)):
        if limit is not None and (type(limit) not in (int,float) or not isfinite(limit) or not 0<=limit<=255):raise ValueError("Invalid "+name+" MAE limit")
    if max_bad_frame_fraction is not None and (max_frame_mae is None or type(max_bad_frame_fraction) not in (int,float) or not isfinite(max_bad_frame_fraction) or not 0<=max_bad_frame_fraction<=1):raise ValueError("Invalid bad frame fraction limit")
    if max_consecutive_bad_frames is not None and (max_bad_frame_fraction is None or type(max_consecutive_bad_frames) is not int or max_consecutive_bad_frames<0):raise ValueError("Invalid consecutive bad frame limit (requires fraction policy)")
    if (pixel_error_threshold is None)!=(max_error_pixel_fraction is None):raise ValueError("Pixel error threshold and fraction required together")
    if pixel_error_threshold is not None and (type(pixel_error_threshold) is not int or not 0<=pixel_error_threshold<=255 or type(max_error_pixel_fraction) not in (int,float) or not isfinite(max_error_pixel_fraction) or not 0<=max_error_pixel_fraction<=1):raise ValueError("Invalid pixel error limits")
    if max_worst_error_pixel_fraction is not None and (pixel_error_threshold is None or type(max_worst_error_pixel_fraction) not in (int,float) or not isfinite(max_worst_error_pixel_fraction) or not 0<=max_worst_error_pixel_fraction<=1):raise ValueError("Invalid worst pixel fraction limit")
    path,w,h,codec=_metadata(path,max_pixels)
    pixels=w*h*3
    if region_px is not None:
        if not isinstance(region_px,(tuple,list)) or len(region_px)!=4 or any(type(x) is not int for x in region_px):raise ValueError("Invalid pixel region")
        l,t,r,b=region_px
        if not 0<=l<r<=w or not 0<=t<b<=h:raise ValueError("Invalid pixel region")
        region_px=tuple(region_px);pixels=(r-l)*(b-t)*3
    pair_bytes=2*pixels
    pair_limit=None if max_compared_rgb_bytes is None else max_compared_rgb_bytes//pair_bytes
    if pair_limit is not None and pair_limit<1:raise ValueError("Compared RGB budget exceeded")
    count=bad_frames=bad_run=longest_bad_run=error_pixels=exact_frames=0;squared=absolute=similarity=0.;error=pixel_max=pixel_mask=None
    worst_error_count=-1;worst_error_pixel_frame=0
    worst_squared=-1.;worst_squared_frame=0
    worst_mae=-1.;worst_mae_frame=0;worst_ssim=1.;worst_ssim_frame=0
    missing=object()
    with closing(_decode_rgb(path,w,h)) as decoded:
        for ref,actual in zip_longest(reference_frames,decoded,fillvalue=missing):
            if ref is missing or actual is missing:raise ValueError("Reference/decoded frame count mismatch")
            if ref.size!=(w,h):raise ValueError("Reference size mismatch")
            if max_frames is not None and count>=max_frames:raise ValueError("Comparison frame limit exceeded")
            if pair_limit is not None and count>=pair_limit:raise ValueError("Compared RGB budget exceeded")
            if region_px is not None:ref,actual=ref.crop(region_px),actual.crop(region_px)
            rgb=ref if ref.mode=="RGB" else ref.convert("RGB")
            lhs,rhs=np.asarray(rgb,dtype=np.uint8),np.asarray(actual,dtype=np.uint8)
            if exact_prefilter and np.array_equal(lhs,rhs):
                frame_abs=0.
            else:
                error=rgb_difference(lhs,rhs,out=error)
                frame_abs=float(error.sum(dtype=np.float64))
            exact_frames+=frame_abs==0
            if pixel_error_threshold is not None:
                frame_errors=0
                if frame_abs and pixel_error_threshold<255:
                    if pixel_max is None:
                        pixel_max=np.empty(error.shape[:2],dtype=np.int16);pixel_mask=np.empty(error.shape[:2],dtype=bool)
                    np.max(error,axis=2,out=pixel_max)
                    np.greater(pixel_max,pixel_error_threshold,out=pixel_mask)
                    frame_errors=int(np.count_nonzero(pixel_mask))
                error_pixels+=frame_errors
                if frame_errors>worst_error_count:worst_error_count,worst_error_pixel_frame=frame_errors,count
            frame_squared=float(np.einsum("ijk,ijk->",error,error,dtype=np.int64)) if frame_abs else 0.
            squared+=frame_squared
            if min_frame_psnr_db is not None and frame_squared>worst_squared:worst_squared,worst_squared_frame=frame_squared,count
            absolute+=frame_abs
            frame_mae=frame_abs/pixels
            if max_bad_frame_fraction is not None:
                bad=frame_mae>max_frame_mae;bad_frames+=bad
                if max_consecutive_bad_frames is not None:
                    bad_run=bad_run+1 if bad else 0
                    longest_bad_run=max(longest_bad_run,bad_run)
            if frame_mae>worst_mae:
                worst_mae,worst_mae_frame=frame_mae,count
            if structural:
                score=1. if ref.mode=="RGB" and frame_squared==0 else block_luma_ssim(ref,actual,block)
                similarity+=score
                if score<worst_ssim:worst_ssim,worst_ssim_frame=score,count
            count+=1
    if count<1:raise ValueError("No frames")
    values=count*pixels;mse=squared/values
    result={"width":w,"height":h,"codec":codec,"frames":count,"mse":mse,"mae":absolute/values,
            "psnr_db":10*log10(255**2/mse) if mse else None,"exact":mse==0}
    if region_px is not None:result["region_px"]=list(region_px)
    if max_compared_rgb_bytes is not None:result["compared_rgb_bytes"]=count*pair_bytes
    result.update(worst_frame_mae=worst_mae,worst_mae_frame=worst_mae_frame)
    if structural:
        result.update(block_luma_ssim=similarity/count,worst_frame_block_ssim=worst_ssim,
                      worst_ssim_frame=worst_ssim_frame)
    if min_worst_block_ssim is not None:result.update(structural_passed=worst_ssim>=min_worst_block_ssim,passed=worst_ssim>=min_worst_block_ssim)
    if min_exact_frame_fraction is not None:
        fraction=exact_frames/count;gate=fraction>=min_exact_frame_fraction
        result.update(exact_frames=exact_frames,exact_frame_fraction=fraction,exact_fraction_passed=gate,passed=result.get("passed",True) and gate)
    if max_mean_mae is not None:result.update(mean_mae_passed=result["mae"]<=max_mean_mae,passed=result.get("passed",True) and result["mae"]<=max_mean_mae)
    if max_frame_mae is not None:
        strict_pass=worst_mae<=max_frame_mae
        result["frame_mae_passed"]=strict_pass
        gate=strict_pass
        if max_bad_frame_fraction is not None:
            fraction=bad_frames/count;gate=fraction<=max_bad_frame_fraction
            result.update(bad_frames=bad_frames,bad_frame_fraction=fraction,bad_frame_fraction_passed=gate)
        if max_consecutive_bad_frames is not None:
            run_passed=longest_bad_run<=max_consecutive_bad_frames
            result.update(longest_bad_run=longest_bad_run,bad_run_passed=run_passed)
            gate=gate and run_passed
        result["passed"]=result.get("passed",True) and gate
    if min_psnr_db is not None:
        psnr_passed=result["exact"] or result["psnr_db"]>=min_psnr_db
        result.update(psnr_passed=psnr_passed,passed=result.get("passed",True) and psnr_passed)
    if min_frame_psnr_db is not None:
        worst=10*log10(255**2/(worst_squared/pixels)) if worst_squared else None
        frame_passed=worst is None or worst>=min_frame_psnr_db
        result.update(worst_frame_psnr_db=worst,worst_psnr_frame=worst_squared_frame,frame_psnr_passed=frame_passed,passed=result.get("passed",True) and frame_passed)
    if pixel_error_threshold is not None:
        fraction=error_pixels/(values//3);pixel_passed=fraction<=max_error_pixel_fraction
        result.update(error_pixels=error_pixels,error_pixel_fraction=fraction,worst_error_pixel_fraction=worst_error_count/(pixels//3),worst_error_pixel_frame=worst_error_pixel_frame,pixel_fraction_passed=pixel_passed,passed=result.get("passed",True) and pixel_passed)
    if max_worst_error_pixel_fraction is not None:
        worst_passed=result["worst_error_pixel_fraction"]<=max_worst_error_pixel_fraction
        result.update(worst_pixel_fraction_passed=worst_passed,passed=result["passed"] and worst_passed)
    return result

def compare_encoded_mp4(path,reference_path,*,max_pixels=3840*2160,max_frames=None,max_decoded_rgb_bytes=None,require_timing_match=False,timestamp_tolerance_ms=1.,relative_timestamps=True,**options):
    """Stream two encoded videos by frame index; optional full RGB metric workload cap.

    This measures agreement with a chosen reference, not perceptual quality.
    Optional timing gate compares actual decoded PTS; both streams must have equal frame count/size.
    The full-frame budget is distinct from compare_mp4's optional cropped budget.
    """
    if max_frames is not None and (type(max_frames) is not int or max_frames<1):raise ValueError("Invalid comparison frame limit")
    if max_decoded_rgb_bytes is not None and (type(max_decoded_rgb_bytes) is not int or max_decoded_rgb_bytes<1):raise ValueError("Invalid decoded pair RGB budget")
    from math import isfinite
    if type(require_timing_match) is not bool or type(relative_timestamps) is not bool or type(timestamp_tolerance_ms) not in (int,float) or not isfinite(timestamp_tolerance_ms) or timestamp_tolerance_ms<0:raise ValueError("Invalid encoded comparison timing policy")
    path,w,h,_=_metadata(path,max_pixels)
    reference,rw,rh,codec=_metadata(reference_path,max_pixels)
    if (w,h)!=(rw,rh):raise ValueError("Reference size mismatch")
    pair_bytes=w*h*6
    cap=max_frames
    if max_decoded_rgb_bytes is not None:
        limit=max_decoded_rgb_bytes//pair_bytes
        if limit<1:raise ValueError("Decoded pair RGB budget exceeded")
        cap=limit if cap is None else min(cap,limit)
    with closing(_decode_rgb(reference,w,h)) as frames:
        result=compare_mp4(path,frames,max_pixels=max_pixels,max_frames=cap,**options)
    result["reference_codec"]=codec
    if require_timing_match:
        with closing(_video_pts(reference)) as stamps:
            alignment=inspect_timestamp_alignment(path,stamps,tolerance_ms=timestamp_tolerance_ms,relative=relative_timestamps,max_frames=cap if cap is not None else 100000)
        timing_ok=alignment["passed"] and alignment["reference_frames"]==alignment["decoded_frames"]==result["frames"]
        result["timestamp_alignment"]=alignment
        result["timing_passed"]=timing_ok
        result["passed"]=result.get("passed",True) and timing_ok
    if max_decoded_rgb_bytes is not None:result["processed_decoded_rgb_bytes"]=result["frames"]*pair_bytes
    return result


def compare_timed_mp4(path,reference,*,tolerance_ms=1.,max_frame_mae=8.,relative=True,max_pixels=3840*2160,max_frames=100000,shot_windows=None,min_frame_block_ssim=None,block=8,max_unassigned_fraction=None,require_all_shots=False,max_reference_gap_ms=None,high_failure_fraction=.25,max_gap_events=100,max_mean_mae=None,max_mean_timing_error_ms=None,max_failed_frame_fraction=None,exact_prefilter=False):
    """Stream ordered (PTS, Pillow image) references and decoded frames/PTS.

    Flag timing and pixel errors separately and together. No frame matching by
    nearest time or interpolation; missing frames fail rather than shifting.
    Optional min_frame_block_ssim adds a local luma structure gate globally
    and to each shot; it is not standardized perceptual SSIM.
    Optional max_failed_frame_fraction replaces strict frame gates with a union
    fraction budget; mean, gap and coverage gates still apply independently.
    Optional max_reference_gap_ms gates consecutive reference PTS intervals;
    no terminal frame duration is inferred. The excess portion beyond the
    threshold is allocated to overlapping shot windows; one interval may affect
    multiple shots. High frame-failure fraction is configurable.
    """
    if type(exact_prefilter) is not bool:raise ValueError("Invalid exact prefilter policy")
    from math import isfinite
    from .frame_timing import _video_pts
    from .shot_quality import ShotQualityAccumulator
    if max_failed_frame_fraction is not None and (type(max_failed_frame_fraction) not in (int,float) or not isfinite(max_failed_frame_fraction) or not 0<=max_failed_frame_fraction<=1):raise ValueError("Invalid failed frame fraction")
    if min_frame_block_ssim is not None and (not isfinite(min_frame_block_ssim) or not -1<=min_frame_block_ssim<=1 or type(block) is not int or block<1):
        raise ValueError("Invalid structural settings")
    if max_mean_mae is not None and (type(max_mean_mae) not in (int,float) or not isfinite(max_mean_mae) or not 0<=max_mean_mae<=255):raise ValueError("Invalid mean MAE threshold")
    if max_mean_timing_error_ms is not None and (type(max_mean_timing_error_ms) not in (int,float) or not isfinite(max_mean_timing_error_ms) or max_mean_timing_error_ms<0):raise ValueError("Invalid mean timing limit")
    if type(max_gap_events) is not int or not 0<=max_gap_events<=1000:raise ValueError("Invalid gap event limit")
    if max_reference_gap_ms is not None and (not isfinite(max_reference_gap_ms) or max_reference_gap_ms<=0):raise ValueError("Invalid reference gap threshold")
    if shot_windows is None and (max_unassigned_fraction is not None or require_all_shots):raise ValueError("Coverage policy requires shot windows")
    shots=ShotQualityAccumulator(shot_windows,min_block_ssim=min_frame_block_ssim,max_unassigned_fraction=max_unassigned_fraction,require_all_shots=require_all_shots,high_failure_fraction=high_failure_fraction) if shot_windows is not None else None
    if not all(isfinite(v) for v in (tolerance_ms,max_frame_mae)) or tolerance_ms<0 or not 0<=max_frame_mae<=255:
        raise ValueError("Invalid comparison thresholds")
    if type(relative) is not bool or type(max_frames) is not int or max_frames<1:raise ValueError("Invalid comparison settings")
    path,w,h,codec=_metadata(path,max_pixels)
    count=timing_bad=pixel_bad=joint_bad=structural_bad=failed_frames=0;max_time=max_mae=0.;total_mae=total_ssim=total_time=0.;min_ssim=1.;error=None
    first_ref=first_actual=prev_ref=prev_actual=None
    largest_gap=0.;gap_bad=0;gap_excess=0.;gap_events=[]
    missing=object()
    with closing(_decode_rgb(path,w,h)) as decoded,closing(_video_pts(path)) as timestamps:
        for ref,actual,pts in zip_longest(reference,decoded,timestamps,fillvalue=missing):
            if count>=max_frames:raise ValueError("Timed comparison frame limit exceeded")
            if ref is missing or actual is missing or pts is missing:
                raise ValueError("Reference/image/timestamp count mismatch")
            ref_pts,im=ref
            if not isfinite(ref_pts) or not isfinite(pts):raise ValueError("Invalid timestamp")
            if count and (ref_pts<=prev_ref or pts<=prev_actual):raise ValueError("Nonincreasing timestamps")
            if im.size!=(w,h):raise ValueError("Reference size mismatch")
            if not count:first_ref,first_actual=ref_pts,pts
            else:
                gap=(ref_pts-prev_ref)*1000;largest_gap=max(largest_gap,gap)
                if max_reference_gap_ms is not None and gap>max_reference_gap_ms+1e-9:
                    gap_bad+=1;gap_excess+=gap-max_reference_gap_ms
                    start=prev_ref-first_ref;end=ref_pts-first_ref;keep=len(gap_events)<max_gap_events
                    detail=shots.add_gap(start,end,max_reference_gap_ms,detail_limit=32 if keep else 0) if shots is not None else None
                    if keep:
                        gap_events.append({"start_seconds":start,"end_seconds":end,"excess_start_seconds":start+max_reference_gap_ms/1000,
                            "excess_ms":gap-max_reference_gap_ms,"shot_segments":detail})
            dt=abs((pts-first_actual)-(ref_pts-first_ref) if relative else pts-ref_pts)*1000
            rgb=im if im.mode=="RGB" else im.convert("RGB")
            lhs,rhs=np.asarray(rgb,dtype=np.uint8),np.asarray(actual,dtype=np.uint8)
            if exact_prefilter and np.array_equal(lhs,rhs):mae=0.
            else:
                error=rgb_difference(lhs,rhs,out=error)
                mae=float(error.mean(dtype=np.float64))
            tbad=dt>tolerance_ms;pbad=mae>max_frame_mae
            timing_bad+=tbad;pixel_bad+=pbad;joint_bad+=tbad and pbad
            score=None
            if min_frame_block_ssim is not None:
                score=1. if im.mode=="RGB" and mae==0 else block_luma_ssim(im,actual,block)
                structural_bad+=score<min_frame_block_ssim;total_ssim+=score;min_ssim=min(min_ssim,score)
            if max_failed_frame_fraction is not None:failed_frames+=bool(tbad or pbad or (score is not None and score<min_frame_block_ssim))
            if shots is not None:shots.add(ref_pts-first_ref,dt,mae,tbad,pbad,score)
            max_time=max(max_time,dt);max_mae=max(max_mae,mae);total_mae+=mae;total_time+=dt
            prev_ref,prev_actual=ref_pts,pts;count+=1
    if not count:raise ValueError("No frames")
    result={"frames":count,"codec":codec,"timing_bad_frames":timing_bad,"pixel_bad_frames":pixel_bad,
            "joint_bad_frames":joint_bad,"max_timing_error_ms":max_time,"max_frame_mae":max_mae,
            "mean_mae":total_mae/count,"passed":not(timing_bad or pixel_bad)}
    if max_failed_frame_fraction is not None:
        fraction=failed_frames/count
        result.update(failed_frames=failed_frames,failed_frame_fraction=fraction,failed_fraction_passed=fraction<=max_failed_frame_fraction,passed=fraction<=max_failed_frame_fraction)
    if max_mean_mae is not None:
        result["mean_mae_passed"]=result["mean_mae"]<=max_mean_mae
        result["passed"]=result["passed"] and result["mean_mae_passed"]
    if max_mean_timing_error_ms is not None:
        result.update(mean_timing_error_ms=total_time/count,mean_timing_passed=total_time/count<=max_mean_timing_error_ms)
        result["passed"]=result["passed"] and result["mean_timing_passed"]
    if min_frame_block_ssim is not None:result.update(structural_bad_frames=structural_bad,mean_block_ssim=total_ssim/count,min_block_ssim=min_ssim,passed=result["passed"] and (max_failed_frame_fraction is not None or not structural_bad))
    result["reference_gaps"]={"intervals":count-1,"largest_gap_ms":largest_gap if count>1 else None,"threshold_ms":max_reference_gap_ms,"excess_intervals":gap_bad,"total_excess_ms":gap_excess,"events":gap_events,"omitted_events":gap_bad-len(gap_events)}
    if gap_bad:result["passed"]=False
    if shots is not None:
        result.update(shots.report());result["passed"]=result["passed"] and result["shot_coverage"]["coverage_passed"]
    return result

def _delivery_scene_cuts(review,frames,fps):
    """Validate the shared story scene_review_windows contract before decoding."""
    if (not isinstance(review,dict) or type(review.get("frames")) is not int or review["frames"]!=frames or
        type(review.get("fps")) is not int or review["fps"]!=fps or
        type(review.get("sample_rate")) is not int or not 8000<=review["sample_rate"]<=48000 or
        not isinstance(review.get("windows"),list) or not 1<=len(review["windows"])<=257):
        raise ValueError("Invalid delivery scene review")
    rate=review["sample_rate"];cursor=0;cuts=[]
    def sample(frame):return (frame*rate+fps//2)//fps
    if type(review.get("total_samples")) is not int or review["total_samples"]!=sample(frames):
        raise ValueError("Invalid delivery scene sample timeline")
    for row in review["windows"]:
        if (not isinstance(row,dict) or not isinstance(row.get("scene_id"),str) or not 1<=len(row["scene_id"])<=128 or
            any(type(row.get(k)) is not int for k in ("start_frame","end_frame_exclusive","start_sample","end_sample_exclusive")) or
            row["start_frame"]!=cursor or not cursor<row["end_frame_exclusive"]<=frames or
            row["start_sample"]!=sample(cursor) or row["end_sample_exclusive"]!=sample(row["end_frame_exclusive"])):
            raise ValueError("Invalid delivery scene window")
        if cursor:cuts.append(cursor)
        cursor=row["end_frame_exclusive"]
    if cursor!=frames:raise ValueError("Incomplete delivery scene review")
    return cuts

def validate_render_delivery(path,*,width,height,frames,fps,max_dark_fraction=0.,max_flicker_candidates=0,regions=None,region_active_thresholds=None,region_motion_windows=None,hold_ranges=None,max_hold_change=.003,max_longest_static_pairs=None,max_decoded_rgb_bytes=None,min_region_active_fraction=None,max_region_active_fraction=None,max_candidate_cut_fraction=None,seam_boundaries=None,max_seam_change=.08,av_tolerance_ms=None,seam_boundary_limits=None,seam_context_pairs=0,max_seam_context_ratio=None,seam_boundary_context_limits=None,scene_review=None,scene_motion_limits=None,include_static_span=False,static_span_limit=None,action_static_span_limit=None,max_highlight_fraction=None,max_highlight_run_frames=0,max_highlight_total_frames=None,max_dark_run_frames=None,dark_span_limit=None):
    """Check actual decoded delivery against a requested CFR video format."""
    if type(include_static_span) is not bool:raise ValueError("Invalid static span setting")
    from math import isfinite
    if any(type(v) is not int or v<1 for v in (width,height,frames,fps)) or frames<2 or fps>120:
        raise ValueError("Invalid delivery target")
    if not isfinite(max_dark_fraction) or not 0<=max_dark_fraction<=1 or type(max_flicker_candidates) is not int or max_flicker_candidates<0:
        raise ValueError("Invalid quality limits")
    if max_dark_run_frames is not None and (type(max_dark_run_frames) is not int or not 0<=max_dark_run_frames<=frames):raise ValueError("Invalid dark run limit")
    if max_highlight_fraction is not None and (type(max_highlight_fraction) not in (int,float) or not isfinite(max_highlight_fraction) or not 0<=max_highlight_fraction<=1):raise ValueError("Invalid highlight fraction limit")
    if type(max_highlight_run_frames) is not int or not 0<=max_highlight_run_frames<=frames or (max_highlight_run_frames and max_highlight_fraction is None):raise ValueError("Invalid highlight run limit")
    if max_highlight_total_frames is not None and (max_highlight_fraction is None or type(max_highlight_total_frames) is not int or not 0<=max_highlight_total_frames<=frames):raise ValueError("Invalid highlight total limit")
    if max_longest_static_pairs is not None and (type(max_longest_static_pairs) is not int or max_longest_static_pairs<0):raise ValueError("Invalid static run limit")
    _validate_region_activity_limits(regions,min_region_active_fraction,max_region_active_fraction)
    _validate_region_thresholds(regions,region_active_thresholds)
    _validate_region_motion_windows(regions,region_motion_windows,frames)
    if max_candidate_cut_fraction is not None and (type(max_candidate_cut_fraction) not in (int,float) or not isfinite(max_candidate_cut_fraction) or not 0<=max_candidate_cut_fraction<=1):raise ValueError("Invalid cut fraction limit")
    options={} if max_decoded_rgb_bytes is None else {"max_decoded_rgb_bytes":max_decoded_rgb_bytes}
    if max_dark_run_frames is not None:options["include_dark_span"]=True
    if dark_span_limit is not None:
        if type(dark_span_limit) is not int or not 1<=dark_span_limit<=256:raise ValueError("Invalid dark span limit")
        options["dark_span_limit"]=dark_span_limit
    if max_highlight_fraction is not None:options.update(include_highlights=True,highlight_fraction_limit=max_highlight_fraction)
    if av_tolerance_ms is not None:
        if type(av_tolerance_ms) not in (int,float) or not isfinite(av_tolerance_ms) or av_tolerance_ms<0:raise ValueError("Invalid AV boundary tolerance")
        options.update(av_tolerance_ms=av_tolerance_ms,require_audio=True)
    if scene_motion_limits is not None and scene_review is None:raise ValueError("Scene motion limits require scene review")
    if scene_review is not None:
        authored=_delivery_scene_cuts(scene_review,frames,fps)
        options["scene_motion_windows"]=[(r["start_frame"],r["end_frame_exclusive"]) for r in scene_review["windows"]]
        if scene_motion_limits is not None:
            ids={r["scene_id"] for r in scene_review["windows"]}
            if not isinstance(scene_motion_limits,dict) or not set(scene_motion_limits)<=ids:raise ValueError("Invalid scene motion limits")
            for limits in scene_motion_limits.values():
                if (not isinstance(limits,dict) or not limits or set(limits)-{"min_mean_change","max_mean_change","max_static_fraction","max_static_run","static_threshold","min_peak_change","max_peak_change","min_active_run","max_active_run","action_windows"} or
                    any(type(v) not in (int,float) or not isfinite(v) or not 0<=v<=1 for k,v in limits.items() if k not in ("max_static_run","min_active_run","max_active_run","action_windows")) or
                    any(type(limits[k]) is not int or limits[k]<0 for k in ("max_static_run","min_active_run","max_active_run") if k in limits) or
                    limits.get("min_mean_change",0)>limits.get("max_mean_change",1) or limits.get("min_peak_change",0)>limits.get("max_peak_change",1) or ("max_active_run" in limits and limits.get("min_active_run",0)>limits["max_active_run"])):
                    raise ValueError("Invalid scene motion limits")
            if any("action_windows" in limits for limits in scene_motion_limits.values()):
                options["scene_action_windows"]=[scene_motion_limits.get(r["scene_id"],{}).get("action_windows",[]) for r in scene_review["windows"]]
            if any("static_threshold" in limits for limits in scene_motion_limits.values()):
                options["scene_static_thresholds"]=[scene_motion_limits.get(r["scene_id"],{}).get("static_threshold",.003) for r in scene_review["windows"]]
        if seam_boundaries is not None and (not isinstance(seam_boundaries,(list,tuple)) or list(seam_boundaries)!=authored):
            raise ValueError("Delivery seams disagree with scene review")
        seam_boundaries=authored
    if seam_boundaries is not None:
        if not isinstance(seam_boundaries,(list,tuple)) or any(type(i) is not int or not 1<=i<frames for i in seam_boundaries):raise ValueError("Invalid delivery seam boundaries")
        options.update(seam_boundaries=seam_boundaries,max_seam_change=max_seam_change)
    if seam_boundary_limits is not None:options["seam_boundary_limits"]=seam_boundary_limits
    options.update(seam_context_pairs=seam_context_pairs,max_seam_context_ratio=max_seam_context_ratio,seam_boundary_context_limits=seam_boundary_context_limits)
    if include_static_span:options["include_static_span"]=True
    if static_span_limit is not None:options["static_span_limit"]=static_span_limit
    if action_static_span_limit is not None:options["action_static_span_limit"]=action_static_span_limit
    r=inspect_mp4(path,expected_fps=fps,luminance=True,regions=regions,region_active_thresholds=region_active_thresholds,region_motion_windows=region_motion_windows,hold_ranges=hold_ranges,max_hold_change=max_hold_change,**options)
    reasons=[];action_repairs=[];localized=[]
    if (r["width"],r["height"])!=(width,height):reasons.append("resolution")
    if r["codec"]!="h264":reasons.append("codec")
    if r["quality"]["frames"]!=frames:reasons.append("frame_count")
    if not r["timing"]["passed"]:reasons.append("cadence")
    if r["luminance"]["dark_fraction"]>max_dark_fraction:reasons.append("dark_frames")
    if max_dark_run_frames is not None and r["luminance"]["longest_dark_run"]>max_dark_run_frames:reasons.append("dark_run")
    if max_highlight_fraction is not None and r["luminance"]["longest_highlight_run"]>max_highlight_run_frames:reasons.append("overexposed_frame")
    if max_highlight_total_frames is not None and r["luminance"]["highlight_frames"]>max_highlight_total_frames:reasons.append("overexposed_total")
    if r["luminance"]["alternating_brightness_candidates"]>max_flicker_candidates:reasons.append("flicker_candidates")
    if hold_ranges is not None and not r["holds"]["passed"]:reasons.append("hold_motion")
    if seam_boundaries is not None and not r["seams"]["passed"]:reasons.append("seam_change")
    if av_tolerance_ms is not None and not r["av_alignment"]["passed"]:reasons.append("av_alignment")
    if scene_review is not None:
        for authored,measured in zip(scene_review["windows"],r["scene_motion"]):
            sid=authored["scene_id"];measured["scene_id"]=sid
            if scene_motion_limits is not None and sid in scene_motion_limits:
                limit=scene_motion_limits[sid];value=measured["mean_change"]
                for window in measured.get("action_windows",[]):
                    if not window["passed"]:
                        reasons.append("scene_action_window:"+sid+":"+str(window["start_frame"]))
                        causes=[]
                        if window["pairs"]!=window["end_frame_exclusive"]-window["start_frame"]-1:causes.append("incomplete_pairs")
                        if window["active_pairs"]<window["min_active_pairs"]:causes.append("insufficient_motion")
                        if window["active_pairs"]>window["max_active_pairs"]:causes.append("excess_motion")
                        if "max_static_run_limit" in window and window["max_static_run"]>window["max_static_run_limit"]:causes.append("static_run")
                        # Retain the entire failed window for repair, since a
                        # longest-run locator alone may miss additional freezes.
                        action_repairs.append({"scene_id":sid,"start_frame":window["start_frame"],"end_frame_exclusive":window["end_frame_exclusive"],"causes":causes})
                        spans=window.get("static_repair_spans")
                        # A simultaneous motion deficit can be localized only
                        # if the complete violating static spans contain enough
                        # candidate pairs to cover that deficit. Final actual
                        # delivery verification remains mandatory.
                        deficit=max(0,window["min_active_pairs"]-window["active_pairs"])
                        if causes in (["static_run"],["insufficient_motion","static_run"]) and spans and not window.get("static_repair_spans_truncated",True) and sum(b-a-1 for a,b in spans)>=deficit:
                            localized.append({"scene_id":sid,"source_start_frame":window["start_frame"],"source_end_frame_exclusive":window["end_frame_exclusive"],"spans":spans})
                if set(limit)<={"static_threshold","action_windows"}:continue
                if value is None or measured["pairs"]!=measured["end_frame_exclusive"]-measured["start_frame"]-1 or not limit.get("min_mean_change",0)<=value<=limit.get("max_mean_change",1) or not limit.get("min_peak_change",0)<=measured["peak_change"]<=limit.get("max_peak_change",1) or measured["static_fraction"]>limit.get("max_static_fraction",1) or measured["max_static_run"]>limit.get("max_static_run",frames) or not limit.get("min_active_run",0)<=measured["max_active_run"]<=limit.get("max_active_run",frames):
                    reasons.append("scene_motion:"+sid)
    # Opt-in global freeze limit; intentional holds count toward the run.
    if max_longest_static_pairs is not None and r["quality"]["longest_static_pairs"]>max_longest_static_pairs:reasons.append("static_run")
    if max_candidate_cut_fraction is not None and r["quality"]["candidate_cuts"]/(r["quality"]["frames"]-1)>max_candidate_cut_fraction:reasons.append("candidate_cut_fraction")
    if min_region_active_fraction is not None:
        for name,limit in min_region_active_fraction.items():
            if r["regions"][name]["active_fraction"]<limit:reasons.append("region_motion:"+name)
    if max_region_active_fraction is not None:
        for name,limit in max_region_active_fraction.items():
            if r["regions"][name]["active_fraction"]>limit:reasons.append("region_excess_motion:"+name)
    if region_motion_windows is not None:
        for window in r["region_motion_windows"]:
            reasons.extend(f"region_window_motion:{window['start_frame']}:{name}" for name in window["failed_regions"])
    result={"passed":not reasons,"reasons":reasons,"inspection":r}
    if scene_motion_limits is not None and any("action_windows" in limit for limit in scene_motion_limits.values()):
        result["action_repair_windows"]=action_repairs
        if action_static_span_limit is not None:result["localized_action_repair_windows"]=localized
    return result

def _seam_boundary_limits(wanted,limits):
    from math import isfinite
    if limits is not None and (wanted is None or not isinstance(limits,dict) or len(limits)>len(wanted) or
        any(type(k) is not int or k not in wanted or type(v) not in (int,float) or not isfinite(v) or not 0<=v<=1 for k,v in limits.items())):
        raise ValueError("Invalid per-boundary seam limits")
    return limits or {}

def _validate_seam_context(context_pairs,max_context_ratio):
    from math import isfinite
    if type(context_pairs) is not int or not 0<=context_pairs<=8:raise ValueError("Invalid seam context count")
    if max_context_ratio is not None and (not context_pairs or type(max_context_ratio) not in (int,float) or not isfinite(max_context_ratio) or max_context_ratio<1):raise ValueError("Invalid seam context ratio limit")

def _seam_pair_indices(wanted,radius):
    return {q for p in wanted for q in range(max(1,p-radius),p+radius+1)}

def _validate_boundary_context_limits(wanted,radius,limits):
    from math import isfinite
    if limits is not None and (not radius or wanted is None or not isinstance(limits,dict) or len(limits)>len(wanted) or
        any(type(k) is not int or k not in wanted or type(v) not in (int,float) or not isfinite(v) or v<1 for k,v in limits.items())):
        raise ValueError("Invalid per-boundary context limits")

def _apply_seam_context(measurements,wanted,changes,radius,max_ratio,limits=None):
    for m in measurements:
        i=m["frame"];nearby=[changes[q] for q in range(max(1,i-radius),i+radius+1) if q not in wanted and q in changes]
        mean=sum(nearby)/len(nearby) if nearby else None
        m.update(context_pairs=len(nearby),context_mean_change=mean,context_ratio=m["change"]/mean if mean else None)
        limit=max_ratio if limits is None else limits.get(i,max_ratio)
        if limits is not None:m["context_limit"]=limit
        if limit is not None:
            ok=mean is not None and m["change"]<=limit*mean
            m.update(context_passed=ok,passed=m["passed"] and ok)

def inspect_clip_seams(path,boundaries,*,max_change=.08,max_pixels=3840*2160,max_frames=None,region_px=None,stop_after_last_boundary=False,exact_prefilter=False,include_summary=False,context_pairs=0,max_context_ratio=None,max_decoded_rgb_bytes=None,boundary_limits=None,boundary_context_limits=None):
    """Measure decoded RGB changes; optional boundary_limits override the absolute
    limit at authored cuts while reusing the same decode and context pairs.
    Optional prefix mode does not validate the tail."""
    from math import isfinite
    from itertools import islice
    points=list(islice(boundaries,1001))
    if len(points)>1000 or any(type(p) is not int or p<1 for p in points) or points!=sorted(set(points)):
        raise ValueError("Invalid ordered clip boundaries")
    if type(stop_after_last_boundary) is not bool or (stop_after_last_boundary and not points):raise ValueError("Invalid seam prefix policy")
    if type(exact_prefilter) is not bool or type(include_summary) is not bool:raise ValueError("Invalid seam options")
    _validate_seam_context(context_pairs,max_context_ratio)
    if type(max_change) not in (int,float) or not isfinite(max_change) or not 0<=max_change<=1:raise ValueError("Invalid seam limit")
    wanted=set(points)
    _validate_boundary_context_limits(wanted,context_pairs,boundary_context_limits)
    limits=_seam_boundary_limits(wanted,boundary_limits)
    if max_frames is not None and (type(max_frames) is not int or max_frames<1):raise ValueError("Invalid seam frame limit")
    if max_frames is not None and points and points[-1]>=max_frames:raise ValueError("Seam frame limit exceeded")
    if max_decoded_rgb_bytes is not None and (not stop_after_last_boundary or type(max_decoded_rgb_bytes) is not int or max_decoded_rgb_bytes<1):raise ValueError("Decoded RGB budget requires bounded prefix scan")
    path,w,h,_=_metadata(path,max_pixels)
    if max_decoded_rgb_bytes is not None and (points[-1]+context_pairs+1)*w*h*3>max_decoded_rgb_bytes:raise ValueError("Decoded RGB budget exceeded")
    if region_px is not None:
        if not isinstance(region_px,(list,tuple)) or len(region_px)!=4 or any(type(x) is not int for x in region_px):raise ValueError("Invalid seam region")
        l,t,r,b=region_px
        if not 0<=l<r<=w or not 0<=t<b<=h:raise ValueError("Invalid seam region")
        region_px=tuple(region_px)
    # Without context, boundary pairs already are the complete measurement set.
    pairs=wanted if not context_pairs else _seam_pair_indices(wanted,context_pairs)
    needed=pairs|{p-1 for p in pairs};measurements=[];previous=None;count=0;difference=None;changes={}

    with closing(_decode_rgb(path,w,h)) as decoded:
        for i,image in enumerate(decoded):
            if max_frames is not None and i>=max_frames:raise ValueError("Seam frame limit exceeded")
            current=np.asarray(image if region_px is None else image.crop(region_px),dtype=np.uint8) if i in needed else None
            if i in pairs:
                if exact_prefilter and np.array_equal(current,previous):change=0.
                else:
                    difference=rgb_difference(current,previous,out=difference)
                    change=float(difference.mean()/255)
                if context_pairs:changes[i]=change
                if i in wanted:
                    limit=limits.get(i,max_change)
                    row={"frame":i,"change":change,"passed":change<=limit}
                    if boundary_limits is not None:row["limit"]=limit
                    measurements.append(row)
            previous=current;count=i+1
            if stop_after_last_boundary and i==points[-1]+context_pairs:break
    if len(measurements)!=len(points):raise ValueError("Boundary outside decoded video")
    if context_pairs:_apply_seam_context(measurements,wanted,changes,context_pairs,max_context_ratio,boundary_context_limits)
    result={"frames":count,"passed":all(m["passed"] for m in measurements),"seams":measurements}
    if include_summary:
        worst=max(measurements,key=lambda row:row["change"],default=None)
        result["summary"]={"limit":max_change,"failed_seams":sum(not m["passed"] for m in measurements),"worst_frame":None if worst is None else worst["frame"],"worst_change":None if worst is None else worst["change"]}
    if include_summary and boundary_limits is not None:result["summary"]["boundary_overrides"]=len(limits)
    if stop_after_last_boundary:
        result.pop("frames");result.update(frames_examined=count,complete_scan=False)
    if max_decoded_rgb_bytes is not None:result["decoded_rgb_bytes"]=count*w*h*3
    if region_px is not None:result["region_px"]=list(region_px)
    return result

def region_motion_report(frames,region,*,active_threshold=.003,min_active_fraction=None):
    """Local RGB motion measurement for normalized (left, top, right, bottom)."""
    from math import isfinite,floor,ceil
    if len(region)!=4 or any(not isfinite(v) or not 0<=v<=1 for v in region) or not region[0]<region[2] or not region[1]<region[3]:
        raise ValueError("Invalid normalized region")
    if not isfinite(active_threshold) or not 0<=active_threshold<=1:raise ValueError("Invalid motion threshold")
    if min_active_fraction is not None and (type(min_active_fraction) not in (int,float) or not isfinite(min_active_fraction) or not 0<=min_active_fraction<=1):raise ValueError("Invalid minimum active fraction")
    previous=None;shape=None;bounds=None;difference=None;count=active=0;total=peak=0.
    for image in frames:
        w,h=image.size
        if shape is not None and (w,h)!=shape:raise ValueError("Inconsistent frame dimensions")
        if bounds is None:
            shape=(w,h);l,t,r,b=region;bounds=(floor(l*w),floor(t*h),ceil(r*w),ceil(b*h))
        rgb=image if image.mode=="RGB" else image.convert("RGB")
        current=np.asarray(rgb.crop(bounds),dtype=np.uint8)
        if previous is not None:
            difference=rgb_difference(current,previous,out=difference)
            change=float(difference.mean()/255)
            total+=change;peak=max(peak,change);active+=change>active_threshold
        previous=current;count+=1
    if count<2:raise ValueError("At least two frames required")
    result={"frames":count,"mean_change":total/(count-1),"peak_change":peak,"active_pairs":active,"active_fraction":active/(count-1)}
    if min_active_fraction is not None:result["active_fraction_passed"]=result["active_fraction"]>=min_active_fraction
    return result

def inspect_region_motion(path,region,*,active_threshold=.003,max_pixels=3840*2160,min_active_fraction=None):
    path,w,h,_=_metadata(path,max_pixels)
    with closing(_decode_rgb(path,w,h)) as decoded:
        return region_motion_report(decoded,region,active_threshold=active_threshold,min_active_fraction=min_active_fraction)

class RegionDifferenceAccumulator:
    """Consume shared RGB difference arrays without repeating subtraction."""
    def __init__(self,regions,*,active_threshold=.003,active_thresholds=None,windows=None):
        from math import isfinite
        if not isinstance(regions,dict) or not 1<=len(regions)<=32:raise ValueError("Invalid region collection")
        if not isfinite(active_threshold) or not 0<=active_threshold<=1:raise ValueError("Invalid motion threshold")
        for name,region in regions.items():
            if not isinstance(name,str) or not name or len(region)!=4 or any(not isfinite(v) or not 0<=v<=1 for v in region) or not region[0]<region[2] or not region[1]<region[3]:
                raise ValueError("Invalid normalized region")
        self.regions={name:tuple(region) for name,region in regions.items()};self.stats={name:[0.,0.,0] for name in regions}
        _validate_region_thresholds(regions,active_thresholds)
        self.threshold=active_threshold;self.thresholds={name:(active_thresholds or {}).get(name,active_threshold) for name in regions}
        _validate_region_motion_windows(regions,windows,None)
        self.windows=[{**w,"stats":{name:[0.,0.,0] for name in regions}} for w in (windows or [])]
        self.window_index=0
        self.count=0;self.shape=None;self.slices=None
    def add(self,difference,size):
        from math import floor,ceil
        w,h=size
        if self.shape is not None and self.shape!=(w,h):raise ValueError("Inconsistent frame dimensions")
        self.shape=(w,h)
        if difference is not None:
            if difference.shape!=(h,w,3):raise ValueError("Invalid difference shape")
            if self.slices is None:
                self.slices={}
                for name,(l,t,r,b) in self.regions.items():
                    bounds=(floor(t*h),ceil(b*h),floor(l*w),ceil(r*w))
                    self.slices.setdefault(bounds,[]).append(name)
            # At frame i, only compare a pair if both frames are inside
            # the same window. Scene-cut differences never pollute it.
            while self.window_index<len(self.windows) and self.count>=self.windows[self.window_index]["end_frame_exclusive"]:
                self.window_index+=1
            window=self.windows[self.window_index] if self.window_index<len(self.windows) else None
            if window is not None and self.count<=window["start_frame"]:window=None
            for (t,b,l,r),names in self.slices.items():
                v=float(difference[t:b,l:r].mean()/255)
                for name in names:
                    row=self.stats[name];row[0]+=v;row[1]=max(row[1],v);row[2]+=v>self.thresholds[name]
                    if window is not None:
                        row=window["stats"][name];row[0]+=v;row[1]=max(row[1],v);row[2]+=v>self.thresholds[name]
        self.count+=1
    def report(self):
        count=self.count
        if count<2:raise ValueError("At least two frames required")
        return {name:{"frames":count,"mean_change":total/(count-1),"peak_change":peak,
            "active_pairs":active,"active_fraction":active/(count-1)} for name,(total,peak,active) in self.stats.items()}

    def report_windows(self):
        result=[]
        for w in self.windows:
            a,b=w["start_frame"],w["end_frame_exclusive"]
            if b>self.count:raise ValueError("Region motion window outside decoded video")
            n=b-a-1
            reports={name:{"active_pairs":active,"active_fraction":active/n,"mean_change":total/n,"peak_change":peak}
                     for name,(total,peak,active) in w["stats"].items()}
            lo=w.get("min_active_fraction",{});hi=w.get("max_active_fraction",{})
            failed=[name for name in reports if not lo.get(name,0)<=reports[name]["active_fraction"]<=hi.get(name,1)]
            result.append({"start_frame":a,"end_frame_exclusive":b,"regions":reports,"passed":not failed,"failed_regions":failed})
        return result


def _validate_region_motion_windows(regions,windows,max_frames):
    if windows is None:return
    if not isinstance(regions,dict) or not isinstance(windows,(list,tuple)) or not 1<=len(windows)<=64:
        raise ValueError("Invalid region motion windows")
    last=0
    for w in windows:
        if (not isinstance(w,dict) or set(w)-{"start_frame","end_frame_exclusive","min_active_fraction","max_active_fraction"} or
            type(w.get("start_frame")) is not int or type(w.get("end_frame_exclusive")) is not int or
            not last<=w["start_frame"]<w["end_frame_exclusive"]-1 or
            (max_frames is not None and w["end_frame_exclusive"]>max_frames)):
            raise ValueError("Invalid region motion window bounds")
        for key in ("min_active_fraction","max_active_fraction"):
            if key in w and not isinstance(w[key],dict):raise ValueError("Invalid window region limits")
        _validate_region_activity_limits(regions,w.get("min_active_fraction"),w.get("max_active_fraction"))
        last=w["end_frame_exclusive"]


def _validate_region_thresholds(regions,thresholds):
    from math import isfinite
    if thresholds is not None and (not isinstance(regions,dict) or not isinstance(thresholds,dict) or not set(thresholds)<=set(regions) or
        any(type(v) not in (int,float) or not isfinite(v) or not 0<=v<=1 for v in thresholds.values())):
        raise ValueError("Invalid per-region motion thresholds")


def _validate_region_activity_limits(regions,minimum,maximum):
    from math import isfinite
    for limits in (minimum,maximum):
        if limits is not None and (not isinstance(regions,dict) or not isinstance(limits,dict) or not set(limits)<=set(regions) or any(type(v) not in (int,float) or not isfinite(v) or not 0<=v<=1 for v in limits.values())):raise ValueError("Invalid region active fraction limits")
    if any(v>(maximum or {}).get(name,1) for name,v in (minimum or {}).items()):raise ValueError("Inverted region active fraction limits")


def multi_region_motion_report(frames,regions,*,active_threshold=.003,active_thresholds=None,min_active_fraction=None,max_active_fraction=None):
    """Evaluate named regions via one RGB difference pass."""
    from math import isfinite
    acc=RegionDifferenceAccumulator(regions,active_threshold=active_threshold,active_thresholds=active_thresholds)
    _validate_region_activity_limits(regions,min_active_fraction,max_active_fraction)
    previous=None;difference=None
    for image in frames:
        current=np.asarray(image if image.mode=="RGB" else image.convert("RGB"),dtype=np.uint8)
        if previous is not None and previous.shape!=current.shape:raise ValueError("Inconsistent frame dimensions")
        if previous is not None:difference=rgb_difference(current,previous,out=difference)
        acc.add(difference,image.size)
        previous=current
    result=acc.report()
    if min_active_fraction is not None:
        for name,limit in min_active_fraction.items():
            result[name]["active_fraction_passed"]=result[name]["active_fraction"]>=limit
    if max_active_fraction is not None:
        for name,limit in max_active_fraction.items():
            result[name]["max_active_fraction_passed"]=result[name]["active_fraction"]<=limit
            result[name]["active_fraction_passed"]=result[name].get("active_fraction_passed",True) and result[name]["max_active_fraction_passed"]
    return result

def inspect_multi_region_motion(path,regions,*,active_threshold=.003,active_thresholds=None,max_pixels=3840*2160,min_active_fraction=None,max_active_fraction=None):
    path,w,h,_=_metadata(path,max_pixels)
    with closing(_decode_rgb(path,w,h)) as decoded:
        return multi_region_motion_report(decoded,regions,active_threshold=active_threshold,active_thresholds=active_thresholds,min_active_fraction=min_active_fraction,max_active_fraction=max_active_fraction)

class HoldDifferenceAccumulator:
    """Validate authored half-open freeze ranges using already computed RGB differences."""
    def __init__(self,ranges,*,max_change=.003):
        from math import isfinite
        if not isfinite(max_change) or not 0<=max_change<=1:raise ValueError("Invalid hold threshold")
        self.ranges=[];last=0
        for a,b in ranges:
            if type(a) is not int or type(b) is not int or not last<=a<a+1<b<=100000:
                raise ValueError("Invalid or overlapping hold ranges")
            self.ranges.append((a,b));last=b
        self.threshold=max_change;self.index=0;self.count=0;self.pairs=0;self.bad=0;self.peak=0.
    def add(self,difference,*,change=None):
        i=self.count
        while self.index<len(self.ranges) and self.ranges[self.index][1]<=i:self.index+=1
        if self.index<len(self.ranges):
            a,b=self.ranges[self.index]
            if a<i<b:
                if difference is None:raise ValueError("Missing hold difference")
                v=float(difference.mean()/255) if change is None else change;self.pairs+=1;self.bad+=v>self.threshold;self.peak=max(self.peak,v)
        self.count+=1
    def report(self):
        expected=sum(b-a-1 for a,b in self.ranges)
        if self.pairs!=expected:raise ValueError("Hold range outside video")
        return {"passed":not self.bad,"expected_pairs":expected,"bad_pairs":self.bad,"peak_change":self.peak}


def inspect_audio_cue_energy(path,cue_windows,*,sample_rate,total_samples,min_cue_rms=50.,max_outside_rms=None,max_samples=1536000,timeout=30,cue_rms_limits=None,max_peak_abs=None,channels=1,activity_threshold=None,edge_tolerance_samples=None,edge_search_samples=4096):
    """Decode one bounded mono/stereo PCM prefix and measure cue-window RMS energy.

    Values are PCM16 sample units, not a perceptual or lip-sync score.
    Trim decoder padding to the planned duration. All overlapping windows
    share a single disjoint-segment energy scan; no duplicate decoding.
    """
    from itertools import islice
    from math import isfinite,sqrt
    if type(sample_rate) is not int or not 8000<=sample_rate<=48000 or type(max_samples) is not int or not 1<=max_samples<=1536000 or type(total_samples) is not int or not 1<=total_samples<=max_samples or type(timeout) is not int or not 1<=timeout<=120:raise ValueError("Invalid audio inspection budget")
    if type(channels) is not int or channels not in (1,2):raise ValueError("Invalid audio channel count")
    if type(edge_search_samples) is not int or not 0<=edge_search_samples<=48000 or (activity_threshold is not None and (type(activity_threshold) is not int or not 1<=activity_threshold<=32768)) or (edge_tolerance_samples is not None and (activity_threshold is None or type(edge_tolerance_samples) is not int or not 0<=edge_tolerance_samples<=edge_search_samples)):raise ValueError("Invalid audio edge policy")
    for value in (min_cue_rms,max_outside_rms):
        if value is not None and (type(value) not in (int,float) or not isfinite(value) or not 0<=value<=32768):raise ValueError("Invalid RMS threshold")
    windows=list(islice(cue_windows,1025))
    if len(windows)>1024 or any(not isinstance(w,(tuple,list)) or len(w)!=2 or any(type(x) is not int for x in w) or not 0<=w[0]<w[1]<=total_samples for w in windows):raise ValueError("Invalid audio cue windows")
    if max_peak_abs is not None and (type(max_peak_abs) is not int or not 0<=max_peak_abs<=32768):raise ValueError("Invalid peak limit")
    limits=None
    if cue_rms_limits is not None:
        limits=list(islice(cue_rms_limits,len(windows)+1))
        if len(limits)!=len(windows):raise ValueError("Cue RMS limit count mismatch")
        for pair in limits:
            if not isinstance(pair,(tuple,list)) or len(pair)!=2 or any(v is not None and (type(v) not in (int,float) or not isfinite(v) or not 0<=v<=32768) for v in pair) or (pair[0] is not None and pair[1] is not None and pair[0]>pair[1]):raise ValueError("Invalid cue RMS limits")
    path=Path(path).resolve(strict=True)
    if channels==2:
        meta=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","a:0","-show_entries","stream=channels","-of","json",str(path)],timeout=timeout))
        if not meta.get("streams") or meta["streams"][0].get("channels")!=2:raise ValueError("Expected native stereo stream")
    raw=subprocess.check_output(["ffmpeg","-nostdin","-v","error","-i",str(path),"-map","0:a:0","-af",f"aresample={sample_rate},atrim=end_sample={total_samples}","-ac",str(channels),"-ar",str(sample_rate),"-f","s16le","-"],timeout=timeout)
    if len(raw)!=total_samples*2*channels:raise ValueError("Decoded audio sample count mismatch")
    pcm=np.frombuffer(raw,dtype="<i2").reshape(-1,channels);edges={0:0,total_samples:0}
    for a,b in windows:edges[a]=edges.get(a,0)+1;edges[b]=edges.get(b,0)-1
    prefix={0:np.zeros(channels)};active=0;previous=0;energy=np.zeros(channels);outside=np.zeros(channels);outside_samples=0;peak=0
    for position,delta in sorted(edges.items()):
        segment=np.zeros(channels)
        for start in range(previous,position,4096):
            values=pcm[start:min(position,start+4096)].astype(np.float64)
            segment+=np.einsum("ij,ij->j",values,values)
            if max_peak_abs is not None:peak=max(peak,int(np.max(np.abs(values))))
        energy+=segment;prefix[position]=energy.copy()
        if not active:outside+=segment;outside_samples+=position-previous
        active+=delta;previous=position
    reports=[]
    for i,(a,b) in enumerate(windows):
        channel_energy=np.maximum(0.,prefix[b]-prefix[a]);rms=sqrt(float(channel_energy.mean())/(b-a))
        lo,hi=(min_cue_rms,None) if limits is None else limits[i]
        reports.append({"start_sample":a,"end_sample_exclusive":b,"rms":rms,"passed":(lo is None or rms>=lo) and (hi is None or rms<=hi)})
        if channels==2:reports[-1]["channel_rms"]=[sqrt(float(v)/(b-a)) for v in channel_energy]
    outside_rms=sqrt(float(outside.mean())/outside_samples) if outside_samples else None
    outside_ok=max_outside_rms is None or outside_rms is None or outside_rms<=max_outside_rms
    result={"passed":all(r["passed"] for r in reports) and outside_ok,"cues":reports,"outside_rms":outside_rms,"outside_samples":outside_samples,"decoded_samples":total_samples,"energy_scan_samples":total_samples,"outside_passed":outside_ok}
    if channels==2:result.update(channels=2,outside_channel_rms=[sqrt(float(v)/outside_samples) for v in outside] if outside_samples else None)
    if max_peak_abs is not None:
        result.update(peak_abs=peak,peak_passed=peak<=max_peak_abs)
        result["passed"]&=result["peak_passed"]
    if activity_threshold is not None:
        edge_report=_audio_activity_edges(pcm,windows,threshold=activity_threshold,tolerance=edge_tolerance_samples,margin=edge_search_samples)
        result["activity_edges"]=edge_report
        if edge_tolerance_samples is not None:result["passed"]&=edge_report["passed"]
    return result


def _audio_activity_edges(pcm,windows,*,threshold,tolerance,margin):
    """Threshold-based union cue edge diagnostics; overlapping cues inseparable."""
    groups=[]
    for a,b in sorted(windows):
        if groups and a<=groups[-1][1]:groups[-1]=(groups[-1][0],max(b,groups[-1][1]))
        else:groups.append((a,b))
    reports=[];scanned=0
    for i,(a,b) in enumerate(groups):
        left=max(0,a-margin,(groups[i-1][1]+a)//2 if i else 0)
        right=min(len(pcm),b+margin,(b+groups[i+1][0])//2 if i+1<len(groups) else len(pcm))
        first=last=None
        for start in range(left,right,4096):
            v=pcm[start:min(right,start+4096)].astype(np.int32)
            active=np.flatnonzero(np.any(np.abs(v)>=threshold,axis=1))
            if active.size:
                if first is None:first=start+int(active[0])
                last=start+int(active[-1])+1
        scanned+=right-left
        onset=first-a if first is not None else None;offset=last-b if last is not None else None
        ok=first is not None and (tolerance is None or max(abs(onset),abs(offset))<=tolerance)
        reports.append({"start_sample":a,"end_sample_exclusive":b,"observed_start":first,"observed_end_exclusive":last,"onset_error_samples":onset,"offset_error_samples":offset,"passed":ok})
    return {"passed":all(r["passed"] for r in reports),"union_windows":reports,"threshold":threshold,"tolerance_samples":tolerance,"scanned_sample_frames":scanned}



def compare_audio_waveform(path,reference_path,*,sample_rate,total_samples,channels=1,max_rms_error=None,min_similarity=None,max_samples=1536000,timeout=30,segment_windows=None,min_segment_similarity=None,max_segment_rms_error=None,segment_limits=None,max_peak_error=None,max_segment_peak_error=None,include_peak_location=False,error_frame_threshold=None,max_error_frame_fraction=None,max_segment_error_frame_fraction=None,start_sample=0,reference_start_sample=0):
    """Bounded aligned PCM waveform comparison, not a perceptual audio score.

    Decode the selected local audio streams once each; report sample RMSE,
    MAE and energy-normalized dot product. Both-silent similarity is one.
    """
    from math import isfinite,sqrt
    if type(include_peak_location) is not bool:raise ValueError("Invalid peak location mode")
    if error_frame_threshold is not None and (type(error_frame_threshold) is not int or not 0<=error_frame_threshold<=65535):raise ValueError("Invalid PCM error threshold")
    for fraction in (max_error_frame_fraction,max_segment_error_frame_fraction):
        if fraction is not None and (error_frame_threshold is None or type(fraction) not in (int,float) or not isfinite(fraction) or not 0<=fraction<=1):raise ValueError("Invalid error frame fraction limit")
    if type(sample_rate) is not int or not 8000<=sample_rate<=48000 or type(channels) is not int or channels not in (1,2) or type(max_samples) is not int or not 1<=max_samples<=1536000 or type(total_samples) is not int or not 1<=total_samples<=max_samples or type(timeout) is not int or not 1<=timeout<=120:raise ValueError("Invalid waveform budget")
    if any(type(v) is not int or not 0<=v<=max_samples-total_samples for v in (start_sample,reference_start_sample)):raise ValueError("Invalid waveform sample offset")
    if max_rms_error is not None and (type(max_rms_error) not in (int,float) or not isfinite(max_rms_error) or not 0<=max_rms_error<=65535):raise ValueError("Invalid waveform RMS limit")
    if min_similarity is not None and (type(min_similarity) not in (int,float) or not isfinite(min_similarity) or not -1<=min_similarity<=1):raise ValueError("Invalid waveform similarity limit")
    from itertools import islice
    for value,lo,hi in ((min_segment_similarity,-1,1),(max_segment_rms_error,0,65535),(max_peak_error,0,65535),(max_segment_peak_error,0,65535)):
        if value is not None and (type(value) not in (int,float) or not isfinite(value) or not lo<=value<=hi):raise ValueError("Invalid segment limit")
    windows=[] if segment_windows is None else list(islice(segment_windows,33))
    if len(windows)>32 or (not windows and (min_segment_similarity is not None or max_segment_rms_error is not None or max_segment_peak_error is not None or max_segment_error_frame_fraction is not None or segment_limits is not None)):raise ValueError("Invalid segment window count")
    if segment_limits is not None and (not isinstance(segment_limits,(tuple,list)) or len(segment_limits)!=len(windows)):raise ValueError("Invalid segment limit count")
    effective_limits=[]
    for override in segment_limits if segment_limits is not None else [{}]*len(windows):
        if not isinstance(override,dict) or override.keys()-{"min_similarity","max_rms_error","max_peak_error","max_error_frame_fraction"}:raise ValueError("Invalid segment override")
        lo=override.get("min_similarity",min_segment_similarity);hi=override.get("max_rms_error",max_segment_rms_error)
        peak=override.get("max_peak_error",max_segment_peak_error)
        for value,lower,upper in ((lo,-1,1),(hi,0,65535),(peak,0,65535)):
            if value is not None and (type(value) not in (int,float) or not isfinite(value) or not lower<=value<=upper):raise ValueError("Invalid segment override limit")
        fraction=override.get("max_error_frame_fraction",max_segment_error_frame_fraction)
        if fraction is not None and (error_frame_threshold is None or type(fraction) not in (int,float) or not isfinite(fraction) or not 0<=fraction<=1):raise ValueError("Invalid segment error frame fraction limit")
        effective_limits.append((hi,lo,peak,fraction))
    last=0
    for w in windows:
        if not isinstance(w,(tuple,list)) or len(w)!=2 or any(type(v) is not int for v in w) or not last<=w[0]<w[1]<=total_samples:raise ValueError("Invalid ordered waveform segment")
        last=w[1]
    def decode(p,offset):
        raw=subprocess.check_output(["ffmpeg","-nostdin","-v","error","-i",str(p),"-map","0:a:0","-af",f"aresample={sample_rate},atrim=start_sample={offset}:end_sample={offset+total_samples}","-ac",str(channels),"-ar",str(sample_rate),"-f","s16le","-"],timeout=timeout)
        if len(raw)!=2*channels*total_samples:raise ValueError("Decoded waveform sample count mismatch")
        return np.frombuffer(raw,dtype="<i2")
    path=Path(path).resolve(strict=True);reference_path=Path(reference_path).resolve(strict=True)
    a=decode(path,start_sample);same=path==reference_path and start_sample==reference_start_sample
    b=a if same else decode(reference_path,reference_start_sample)
    def new():return [0.,0.,0.,0.,0.,0,0,None,0]
    total=new();per=[new() for _ in windows]
    # Partition the same decoded sample pairs at segment boundaries, so each
    # pair contributes to exactly one calculation and the global aggregate.
    bounds=sorted({0,total_samples,*[v for w in windows for v in w]});index=0
    for lo,hi in zip(bounds,bounds[1:]):
        while index<len(windows) and windows[index][1]<=lo:index+=1
        seg=per[index] if index<len(windows) and windows[index][0]<=lo<hi<=windows[index][1] else None
        for start in range(lo*channels,hi*channels,4096*channels):
            end=min(hi*channels,start+4096*channels)
            x=a[start:end].astype(np.float64);y=b[start:end].astype(np.float64)
            d=x-y;delta=np.abs(d)
            peak_index=int(delta.argmax()) if include_peak_location else None
            peak=int(delta[peak_index]) if include_peak_location else int(delta.max())
            stats=(float(np.dot(x,x)),float(np.dot(y,y)),float(np.dot(x,y)),float(np.dot(d,d)),float(delta.sum()),peak,len(x))
            affected=int(np.count_nonzero(np.any(delta.reshape(-1,channels)>error_frame_threshold,axis=1))) if error_frame_threshold is not None else 0
            for acc in (total,) if seg is None else (total,seg):
                acc[8]+=affected
                for k in (0,1,2,3,4,6):acc[k]+=stats[k]
                if peak>acc[5]:
                    acc[5]=peak
                    if include_peak_location:acc[7]=start+peak_index
    def report(acc,max_error,min_score,max_peak,max_fraction):
        xx,yy,xy,err,absolute,peak,count,peak_index,affected=acc
        similarity=max(-1.,min(1.,xy/sqrt(xx*yy))) if xx and yy else 1. if not xx and not yy else 0.
        rmse=sqrt(err/count)
        result={"passed":(max_error is None or rmse<=max_error) and (min_score is None or similarity>=min_score) and (max_peak is None or peak<=max_peak),"rms_error":rmse,"mean_absolute_error":absolute/count,"peak_error":peak,"similarity":similarity}
        if include_peak_location:
            result["peak_error_location"]=None if peak_index is None else {"sample_frame":peak_index//channels,"channel":peak_index%channels}
        if error_frame_threshold is not None:
            fraction=affected/(count//channels)
            result.update(error_sample_frames=affected,error_frame_fraction=fraction)
            result["passed"] &= max_fraction is None or fraction<=max_fraction
        return result
    result=report(total,max_rms_error,min_similarity,max_peak_error,max_error_frame_fraction)
    result.update(sample_frames=total_samples,channels=channels,decoded_pcm_bytes=2*channels*total_samples*(1 if same else 2),decoded_streams=1 if same else 2)
    if start_sample or reference_start_sample:result.update(start_sample=start_sample,reference_start_sample=reference_start_sample)
    if segment_windows is not None:
        result["segments"]=[{"start_sample":w[0],"end_sample_exclusive":w[1],**report(acc,*limits)} for w,acc,limits in zip(windows,per,effective_limits)]
        result["passed"]&=all(r["passed"] for r in result["segments"])
        result["metric_scan_sample_frames"]=total_samples
    return result



def compare_scene_audio_waveform(path,reference_path,review,*,scene_limits=None,channels=1,av_tolerance_ms=None,timeline_tolerance_ms=None,**settings):
    """Consume story scene_review_windows metadata, without re-decoding scenes.

    Scene ID thresholds use the same waveform segment limit keys. Repeated IDs
    apply the same threshold to each contiguous interval.
    """
    if not isinstance(review,dict):raise ValueError("Invalid audio scene review")
    rate,total,windows=review.get("sample_rate"),review.get("total_samples"),review.get("windows")
    if type(total) is not int or not 1<=total<=1536000 or not isinstance(windows,list) or not 1<=len(windows)<=32:
        raise ValueError("Invalid audio scene review bounds")
    pairs=[];ids=[];cursor=0
    for row in windows:
        if not isinstance(row,dict):raise ValueError("Invalid scene audio window")
        sid,a,b=row.get("scene_id"),row.get("start_sample"),row.get("end_sample_exclusive")
        if not isinstance(sid,str) or not 1<=len(sid)<=128 or type(a) is not int or type(b) is not int or a!=cursor or not a<b<=total:
            raise ValueError("Invalid scene audio window")
        pairs.append((a,b));ids.append(sid);cursor=b
    if cursor!=total:raise ValueError("Incomplete scene audio coverage")
    if scene_limits is not None and (not isinstance(scene_limits,dict) or scene_limits.keys()-set(ids)):
        raise ValueError("Invalid scene audio limit mapping")
    limits=[(scene_limits or {}).get(sid,{}) for sid in ids]
    if any(k in settings for k in ("sample_rate","total_samples","segment_windows","segment_limits")):
        raise ValueError("Scene audio review owns its window settings")
    from math import isfinite
    for tolerance in (av_tolerance_ms,timeline_tolerance_ms):
        if tolerance is not None and (type(tolerance) not in (int,float) or not isfinite(tolerance) or tolerance<0):
            raise ValueError("Invalid scene A/V or timeline tolerance")
    alignment=None
    if av_tolerance_ms is not None or timeline_tolerance_ms is not None:
        if type(rate) is not int or not 8000<=rate<=48000:raise ValueError("Invalid scene audio sample rate")
        alignment=inspect_av_alignment(path,tolerance_ms=av_tolerance_ms if av_tolerance_ms is not None else 80,require_audio=True)
    result=compare_audio_waveform(path,reference_path,sample_rate=rate,total_samples=total,channels=channels,
                                  segment_windows=pairs,segment_limits=limits,**settings)
    for row,sid in zip(result["segments"],ids):row["scene_id"]=sid
    if alignment is not None:
        result["av_alignment"]=alignment
        if av_tolerance_ms is not None:result["passed"]=result["passed"] and alignment["passed"]
    if timeline_tolerance_ms is not None:
        expected=total/rate
        errors={kind:None if alignment.get(kind+"_duration_seconds") is None else (alignment[kind+"_duration_seconds"]-expected)*1000
                for kind in ("video","audio")}
        ok=all(v is not None and abs(v)<=timeline_tolerance_ms for v in errors.values())
        result["timeline_duration"]={"expected_seconds":expected,"error_ms":errors,"passed":ok}
        result["passed"]=result["passed"] and ok
    return result


def _stage_assembly_job(source,destination,remaining_copy_bytes):
    """Use a local hard link or a bounded private copy; no symlink privilege."""
    import errno,os,shutil
    try:
        os.link(source,destination)
        return 0
    except OSError as exc:
        if exc.errno not in {errno.EXDEV,errno.EPERM,errno.EACCES,errno.ENOSYS,errno.ENOTSUP}:raise
    size=source.stat().st_size
    if size>remaining_copy_bytes:raise ValueError("Assembly staging copy budget exceeded")
    with source.open("rb") as src,destination.open("xb") as dst:shutil.copyfileobj(src,dst,1024*1024)
    if destination.stat().st_size!=size:raise ValueError("Assembly staging copy changed size")
    return size


def assemble_verified_video_jobs(clips,output_path,*,width,height,fps,delivery_options=None,audio_path=None,timeout=60,max_staging_copy_bytes=512*1024*1024,max_job_frames=24):
    """Remux trusted, verified video-only job snapshots, gate, then publish.

    A private candidate is decoded once by the existing delivery gate.
    Incompatible stream metadata or failed delivery never replaces an output.
    Audio is optional and independently supplied; no soundtrack is generated.
    Caller must keep input snapshots immutable throughout this operation.
    Opt in to longer jobs (up to 96 frames) while retaining the total
    768-frame assembly cap; this matches bounded long preview jobs.
    """
    import os,stat,tempfile
    from fractions import Fraction
    if (type(width) is not int or type(height) is not int or not 2<=width<=3840 or not 2<=height<=2160 or width%2 or height%2 or
        type(fps) is not int or not 24<=fps<=60 or type(timeout) is not int or not 1<=timeout<=120):
        raise ValueError("Invalid assembly profile")
    if type(max_staging_copy_bytes) is not int or not 0<=max_staging_copy_bytes<=8*1024*1024*1024:raise ValueError("Invalid assembly staging copy budget")
    if not isinstance(clips,(list,tuple)) or not 1<=len(clips)<=32:raise ValueError("Invalid assembly jobs")
    if type(max_job_frames) is not int or not 2<=max_job_frames<=96:raise ValueError("Invalid assembly job frame limit")
    if any(not isinstance(row,dict) or set(row)!={"path","frames"} or type(row["frames"]) is not int or not 2<=row["frames"]<=max_job_frames for row in clips):raise ValueError("Invalid assembly job")
    if sum(row["frames"] for row in clips)>768:raise ValueError("Assembly timeline frame limit exceeded")
    if delivery_options is not None and (not isinstance(delivery_options,dict) or set(delivery_options)&{"path","width","height","frames","fps"}):raise ValueError("Invalid assembly delivery options")
    options=dict(delivery_options or {});target=Path(output_path)
    if target.suffix.lower()!=".mp4" or not target.parent.is_dir():raise ValueError("Invalid assembly output")
    if target.exists() or target.is_symlink():raise FileExistsError(target)
    paths=[];total=0;signature=None
    def trusted_file(value):
        p=Path(value)
        if not stat.S_ISREG(p.lstat().st_mode) or not 0<p.stat().st_size<=512*1024*1024:raise ValueError("Invalid assembly input")
        return p.resolve(strict=True)
    for row in clips:
        p=trusted_file(row["path"]);total+=row["frames"]
        if p in paths:raise ValueError("Duplicate assembly input")
        meta=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_data_hash","sha256","-show_entries",
            "stream=codec_type,codec_name,width,height,pix_fmt,avg_frame_rate,r_frame_rate,time_base,nb_frames,profile,level,extradata_hash","-of","json",str(p)],timeout=timeout))
        streams=meta.get("streams",[])
        if len(streams)!=1:raise ValueError("Assembly job must contain only video")
        stream=streams[0]
        try:
            valid=(stream["codec_type"]=="video" and stream["codec_name"]=="h264" and stream["pix_fmt"]=="yuv420p" and (stream["width"],stream["height"])==(width,height) and
                Fraction(stream["avg_frame_rate"])==fps and Fraction(stream["r_frame_rate"])==fps and int(stream["nb_frames"])==row["frames"] and bool(stream["extradata_hash"]))
        except (KeyError,ValueError,ZeroDivisionError,TypeError):valid=False
        if not valid:raise ValueError("Assembly job stream mismatch")
        match=tuple(stream.get(k) for k in ("time_base","profile","level","extradata_hash"))
        if signature is not None and match!=signature:raise ValueError("Assembly jobs have incompatible codec configuration")
        signature=match;paths.append(p)
    audio=None if audio_path is None else trusted_file(audio_path)
    if audio is not None:
        options.setdefault("av_tolerance_ms",5.)
    if total<2:raise ValueError("Invalid assembly timeline")
    options.setdefault("max_decoded_rgb_bytes",width*height*3*total)
    with tempfile.TemporaryDirectory(dir=target.parent) as d:
        root=Path(d);manifest=root/"jobs.txt"
        # Controlled filenames, local hard links where supported, bounded
        # copies on a different filesystem or unavailable link privilege.
        copied_bytes=copied_jobs=0
        for i,p in enumerate(paths):
            size=_stage_assembly_job(p,root/f"job{i}.mp4",max_staging_copy_bytes-copied_bytes)
            copied_bytes+=size;copied_jobs+=bool(size)
        manifest.write_text("".join(f"file 'job{i}.mp4'\n" for i in range(len(paths))),encoding="utf-8")
        candidate=root/"candidate.mp4"
        args=["ffmpeg","-nostdin","-v","error","-f","concat","-safe","1","-i",str(manifest)]
        if audio is not None:args+=["-i",str(audio),"-map","0:v:0","-map","1:a:0","-c:a","aac"]
        else:args+=["-map","0:v:0","-an"]
        args+=["-c:v","copy","-movflags","+faststart",str(candidate)]
        subprocess.run(args,check=True,capture_output=True,timeout=timeout)
        delivery=validate_render_delivery(candidate,width=width,height=height,frames=total,fps=fps,**options)
        if delivery["passed"]:os.link(candidate,target)
    return {"published":delivery["passed"],"jobs":len(paths),"frames":total,"video_reencoded":False,
            "staging":{"linked_jobs":len(paths)-copied_jobs,"copied_jobs":copied_jobs,"copied_bytes":copied_bytes},"delivery":delivery}
