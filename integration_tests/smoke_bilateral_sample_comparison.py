"""Controlled short CPU comparison of raw and bilateral-denoised previews."""
import json,tempfile,time
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs,recommend_scene_render_samples
from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
from video_engine.arm_ik3d import arm_motion_contract,pack_motion_contract,reverse_arm_motion,join_arm_motion,translate_arm_motion
from video_engine.render_job_cache import materialize_scene_jobs
from video_engine.blender_smoke import render_blender_motion_smoke
from video_engine.decoded_quality import validate_render_delivery,compare_encoded_mp4
start=time.monotonic()
width,height,frames,fps=512,288,5,24
pixels=width*height
raw=frames*pixels*3
story=build_frame_scene_contract(["original_robot"],[Scene(Shot("gesture",frames/fps,"wide"),("original_robot",))])
samples=recommend_scene_render_samples(story,resolution=(width,height),min_frames_per_job=2,max_samples=8,max_total_pixel_samples=frames*pixels*2)
assert samples==2
jobs=scene_render_jobs(story,resolution=(width,height),samples=samples,min_frames_per_job=2,max_total_raw_rgb_bytes=raw,max_total_pixel_samples=frames*pixels*samples)
base=pack_motion_contract(arm_motion_contract((.61,0,1.65),[(1.1,0,.8),(.45,.75,1.1)],(0,0,1),fps=fps,steps_per_segment=2,easing="sine",upper=.6,lower=.6))
motion=translate_arm_motion(join_arm_motion([base,reverse_arm_motion(base)],max_frames=frames),(.0625,0,0))
reports=[]
def render(**kw):
    t=time.monotonic()
    r=render_blender_motion_smoke(**kw,timeout=120)
    reports.append({"samples":kw["samples"],"denoise":kw.get("bilateral_sigma"),"elapsed":round(time.monotonic()-t,3),"rendered":r["rendered_frames"],"method":r.get("denoise_method"),"pixel_samples":r["planned_rendered_pixel_samples"]})
    return r
with tempfile.TemporaryDirectory() as d:
    common=dict(resolution=(width,height),max_raw_rgb_bytes=raw,renderer=render,reuse_static_frames=True,reuse_repeated_frames=True,surface_style="matte_ceramic",edge_bevel=.06,lighting="studio",max_rendered_frames=3,max_bounces=2,encode_preset="fast",crf=18)
    def materialize(n,denoise):
        return materialize_scene_jobs(d,"round7",jobs,motion,**common,samples=n,bilateral_sigma=35 if denoise else None,max_pixel_samples=frames*pixels*n,max_total_pixel_samples=frames*pixels*n,max_rendered_pixel_samples=3*pixels*n)[0]
    plain=materialize(samples,False)
    filtered=materialize(samples,True)
    reference=materialize(8,False)
    cached=materialize(samples,True)
    assert not any(x["cache_hit"] for x in (plain,filtered,reference)) and cached["cache_hit"] and len(reports)==3
    assert reports[1]["method"]=="cpu_bilateral_3x3" and reports[1]["rendered"]==3
    delivery=validate_render_delivery(filtered["path"],width=width,height=height,frames=frames,fps=fps,max_flicker_candidates=frames-1,max_longest_static_pairs=0,max_decoded_rgb_bytes=raw,max_candidate_cut_fraction=0)
    assert delivery["passed"],delivery["reasons"]
    comparison=dict(max_frames=frames,max_decoded_rgb_bytes=2*raw,structural=True,block=8)
    before=compare_encoded_mp4(plain["path"],reference["path"],**comparison)
    after=compare_encoded_mp4(filtered["path"],reference["path"],**comparison)
    metric=lambda x:{k:round(x[k],5) for k in ("mae","psnr_db","block_luma_ssim")}
    print(json.dumps({"status":"pass","resolution":[width,height],"frames":frames,"fps":fps,"codec":delivery["inspection"]["codec"],"candidate_cuts":delivery["inspection"]["quality"]["candidate_cuts"],"longest_static_pairs":delivery["inspection"]["quality"]["longest_static_pairs"],"recommended_samples":samples,"reference_samples":8,"plain_vs_reference":metric(before),"denoised_vs_reference":metric(after),"comparison_rgb_bytes":after["processed_decoded_rgb_bytes"],"reports":reports,"cache_reuse":cached["cache_hit"],"elapsed":round(time.monotonic()-start,3)},ensure_ascii=False))
