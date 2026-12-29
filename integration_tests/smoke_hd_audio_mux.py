"""Verified multi-shot Full HD cache assembly, nonmusical cue timing and AAC mux."""
import json,tempfile,time,wave,struct,random
from pathlib import Path
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs,recommend_scene_render_profile,summarize_scene_job_timeline,plan_scene_audio_cues
from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
from video_engine.arm_ik3d import arm_motion_contract,pack_motion_contract,reverse_arm_motion,join_arm_motion,slice_arm_motion,motion_hand_speed_peaks
from video_engine.render_job_cache import materialize_scene_jobs,assemble_cached_scene_jobs,mux_verified_scene_audio
from video_engine.blender_smoke import render_blender_motion_smoke
from video_engine.decoded_quality import validate_render_delivery,compare_encoded_mp4
start=time.monotonic()
width,height,fps,frames,n=1920,1080,24,12,4
pixels=width*height;raw=frames*pixels*3
story=build_frame_scene_contract(["original_robot"],[Scene(Shot("gesture",8/fps,"wide"),("original_robot",)),Scene(Shot("reaction",4/fps,"medium"),("original_robot",))])
profile=recommend_scene_render_profile(story,max_frames_per_job=n,min_frames_per_job=2,max_samples=2,max_job_raw_rgb_bytes=n*pixels*3,max_job_pixel_samples=n*pixels*2,max_total_pixel_samples=frames*pixels*2)
assert profile["resolution"]==[width,height] and profile["samples"]==2
samples=profile["samples"]
jobs=scene_render_jobs(story,max_frames_per_job=n,min_frames_per_job=2,resolution=(width,height),samples=samples,max_job_raw_rgb_bytes=profile["peak_job_raw_rgb_bytes"],max_job_pixel_samples=profile["peak_job_pixel_samples"],max_total_raw_rgb_bytes=profile["raw_rgb_bytes"],max_total_pixel_samples=profile["pixel_samples"])
timeline=summarize_scene_job_timeline(jobs)
assert timeline["job_frames"]==[4,4,4] and timeline["continuation_boundaries"]==[4] and timeline["scene_cut_boundaries"]==[8]
base=pack_motion_contract(arm_motion_contract((.61,0,1.65),[(1.1,0,.8),(.45,.75,1.1)],(0,0,1),fps=fps,steps_per_segment=1,upper=.6,lower=.6,easing="sine"))
clip=join_arm_motion([base,reverse_arm_motion(base),base],max_frames=4)
motion=join_arm_motion([clip,clip,clip],max_frames=frames,require_continuity=False)
assert len(motion["pose_rows"])==frames and slice_arm_motion(motion,0,4)==slice_arm_motion(motion,4,8)
reports=[]
def render(**kw):
    t=time.monotonic()
    r=render_blender_motion_smoke(**kw,timeout=120)
    reports.append({"camera":kw["camera"],"elapsed":round(time.monotonic()-t,3),"rendered":r["rendered_frames"],"denoised":r["denoised_unique_frames"],"pixel_samples":r["planned_rendered_pixel_samples"]})
    return r
with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    results=materialize_scene_jobs(root/"cache","round10",jobs,motion,resolution=(width,height),samples=samples,max_raw_rgb_bytes=profile["peak_job_raw_rgb_bytes"],max_pixel_samples=profile["peak_job_pixel_samples"],max_total_pixel_samples=profile["pixel_samples"],renderer=render,reuse_static_frames=True,reuse_repeated_frames=True,bilateral_sigma=35,bilateral_stripe_rows=16,surface_style="matte_ceramic",edge_bevel=.06,lighting="studio",camera_scale=1.1,max_rendered_frames=2,max_rendered_pixel_samples=2*pixels*samples,max_bounces=2,encode_preset="ultrafast",crf=18,reuse_verified_jobs=True)
    assert [r["cache_hit"] for r in results]==[False,True,False] and len(reports)==2
    t=time.monotonic()
    result=assemble_cached_scene_jobs(results,jobs,root/"assembled.mp4")
    assembly_s=round(time.monotonic()-t,3)
    peaks=motion_hand_speed_peaks(motion,min_speed=.1,min_gap_frames=2)["peaks"]
    assert peaks
    cues=plan_scene_audio_cues(jobs,[{"id":f"cue{i}","start_frame":x["frame"],"end_frame_exclusive":x["frame"]+1} for i,x in enumerate(peaks)])
    pcm=[0]*cues["total_samples"];rng=random.Random(42)
    for cue in cues["cues"]:
        for k in range(min(cue["samples"],480)):
            pcm[cue["start_sample"]+k]=int(rng.uniform(-10000,10000)*(480-k)/480)
    wav=root/"diagnostic.wav"
    with wave.open(str(wav),"wb") as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(cues["sample_rate"]);w.writeframes(struct.pack("<"+"h"*len(pcm),*pcm))
    t=time.monotonic()
    mux=mux_verified_scene_audio(result["path"],wav,root/"delivery.mp4",frames=frames,fps=fps)
    mux_s=round(time.monotonic()-t,3)
    delivery=validate_render_delivery(mux["path"],width=width,height=height,frames=frames,fps=fps,max_flicker_candidates=frames-1,max_longest_static_pairs=0,max_decoded_rgb_bytes=raw,seam_boundaries=timeline["continuation_boundaries"],max_seam_change=.12,av_tolerance_ms=25)
    assert delivery["passed"],delivery["reasons"]
    comparison=compare_encoded_mp4(mux["path"],result["path"],require_timing_match=True,max_frames=frames,max_decoded_rgb_bytes=2*raw,exact_prefilter=True,min_exact_frame_fraction=1.0)
    assert comparison["passed"],comparison
    print(json.dumps({"status":"pass","resolution":[width,height],"frames":frames,"fps":fps,"codec":delivery["inspection"]["codec"],"timeline":timeline,"cache_hits":[r["cache_hit"] for r in results],"reports":reports,"rendered_frames":sum(r["rendered"] for r in reports),"rendered_pixel_samples":sum(r["pixel_samples"] for r in reports),"output_pixel_samples":profile["pixel_samples"],"assembly_mode":result["mode"],"assembly_seconds":assembly_s,"mux_seconds":mux_s,"mux_mode":mux["mode"],"av_alignment":mux["av_alignment"],"mux_bytes":mux["output_bytes"],"audio_samples":cues["total_samples"],"cue_frames":[x["frame"] for x in peaks],"comparison_passed":comparison["passed"],"output_bytes":result["output_bytes"],"seams":delivery["inspection"]["seams"],"candidate_cuts":delivery["inspection"]["quality"]["candidate_cuts"],"processed_rgb_bytes":delivery["inspection"]["processed_rgb_bytes"],"elapsed":round(time.monotonic()-start,3)},ensure_ascii=False))
