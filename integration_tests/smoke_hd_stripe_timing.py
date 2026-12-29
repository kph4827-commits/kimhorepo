"""Full HD quality comparison with bounded stripes, profile selection, and timing gate."""
import json,tempfile,time
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs,recommend_scene_render_profile
from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
from video_engine.arm_ik3d import arm_motion_contract,pack_motion_contract,reverse_arm_motion,join_arm_motion,rotate_arm_motion
from video_engine.render_job_cache import materialize_scene_jobs
from video_engine.blender_smoke import render_blender_motion_smoke
from video_engine.decoded_quality import validate_render_delivery,compare_encoded_mp4
start=time.monotonic()
width,height,frames,fps=1920,1080,6,24
pixels=width*height;raw=frames*pixels*3
story=build_frame_scene_contract(["original_robot"],[Scene(Shot("gesture",frames/fps,"wide"),("original_robot",))])
profile=recommend_scene_render_profile(story,min_frames_per_job=2,max_samples=4,max_job_raw_rgb_bytes=raw,max_job_pixel_samples=frames*pixels*2,max_total_pixel_samples=frames*pixels*2)
assert profile["resolution"]==[width,height] and profile["samples"]==2
samples=profile["samples"]
jobs=scene_render_jobs(story,resolution=(width,height),samples=samples,min_frames_per_job=2,max_job_raw_rgb_bytes=raw,max_total_raw_rgb_bytes=raw,max_job_pixel_samples=profile["peak_job_pixel_samples"],max_total_pixel_samples=profile["pixel_samples"])
base=pack_motion_contract(arm_motion_contract((.61,0,1.65),[(1.1,0,.8),(.45,.75,1.1)],(0,0,1),fps=fps,steps_per_segment=1,easing="sine",upper=.6,lower=.6))
back=reverse_arm_motion(base)
motion=rotate_arm_motion(join_arm_motion([base,back,base,back,base],max_frames=frames),axis="z",degrees=15,origin=(.61,0,1.65))
assert len(motion["pose_rows"])==frames
reports=[]
def render(**kw):
    t=time.monotonic()
    r=render_blender_motion_smoke(**kw,timeout=120)
    reports.append({"samples":kw["samples"],"sigma":kw.get("bilateral_sigma"),"stripe_rows":r.get("bilateral_stripe_rows"),"elapsed":round(time.monotonic()-t,3),"rendered":r["rendered_frames"],"pixel_samples":r["planned_rendered_pixel_samples"]})
    return r
with tempfile.TemporaryDirectory() as d:
    common=dict(resolution=(width,height),max_raw_rgb_bytes=raw,renderer=render,reuse_static_frames=True,reuse_repeated_frames=True,surface_style="matte_ceramic",edge_bevel=.06,lighting="studio",max_rendered_frames=2,max_bounces=2,encode_preset="ultrafast",crf=18)
    def materialize(n,sigma=None,rows=64):
        return materialize_scene_jobs(d,"round8",jobs,motion,**common,samples=n,bilateral_sigma=sigma,bilateral_stripe_rows=rows,max_pixel_samples=frames*pixels*n,max_total_pixel_samples=frames*pixels*n,max_rendered_pixel_samples=2*pixels*n)[0]
    plain=materialize(samples)
    filtered=materialize(samples,35,16)
    reference=materialize(4)
    cached=materialize(samples,35,64)
    assert not any(x["cache_hit"] for x in (plain,filtered,reference)) and cached["cache_hit"] and len(reports)==3
    assert reports[1]["stripe_rows"]==16 and reports[1]["rendered"]==2
    delivery=validate_render_delivery(filtered["path"],width=width,height=height,frames=frames,fps=fps,max_flicker_candidates=frames-1,max_longest_static_pairs=0,max_decoded_rgb_bytes=raw,max_candidate_cut_fraction=0)
    assert delivery["passed"],delivery["reasons"]
    comparison=dict(max_frames=frames,max_decoded_rgb_bytes=2*raw,structural=True,block=8,require_timing_match=True)
    before=compare_encoded_mp4(plain["path"],reference["path"],**comparison)
    after=compare_encoded_mp4(filtered["path"],reference["path"],**comparison)
    assert before["timing_passed"] and after["timing_passed"]
    metric=lambda x:{k:round(x[k],5) for k in ("mae","psnr_db","block_luma_ssim")}
    print(json.dumps({"status":"pass","resolution":[width,height],"frames":frames,"fps":fps,"codec":delivery["inspection"]["codec"],"candidate_cuts":delivery["inspection"]["quality"]["candidate_cuts"],"longest_static_pairs":delivery["inspection"]["quality"]["longest_static_pairs"],"profile":profile,"plain_vs_reference":metric(before),"denoised_vs_reference":metric(after),"max_timestamp_error_ms":after["timestamp_alignment"]["max_error_ms"],"comparison_rgb_bytes":after["processed_decoded_rgb_bytes"],"reports":reports,"cache_reuse":cached["cache_hit"],"elapsed":round(time.monotonic()-start,3)},ensure_ascii=False))
