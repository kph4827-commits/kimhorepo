"""Real bounded 1080p CPU smoke using matching sources from all five branches."""
import json,tempfile,time
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs
from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
from video_engine.arm_ik3d import arm_motion_contract,pack_motion_contract,reverse_arm_motion,join_arm_motion,motion_speed_report
from video_engine.render_job_cache import materialize_scene_jobs,inspect_scene_cache
from video_engine.blender_smoke import render_blender_motion_smoke
from video_engine.decoded_quality import validate_render_delivery
start=time.monotonic()
width,height,frames,fps,samples=1920,1080,7,24,1
pixels=width*height
raw=frames*pixels*3
work=frames*pixels*samples
story=build_frame_scene_contract(["original_robot"],[Scene(Shot("gesture",frames/fps,"wide"),("original_robot",))])
jobs=scene_render_jobs(story,resolution=(width,height),samples=samples,min_frames_per_job=2,max_job_raw_rgb_bytes=raw,max_job_pixel_samples=work,max_total_raw_rgb_bytes=raw,max_total_pixel_samples=work)
base=pack_motion_contract(arm_motion_contract((.61,0,1.65),[(1.1,0,.8),(.45,.75,1.1)],(0,0,1),fps=fps,steps_per_segment=2,easing="sine",upper=.6,lower=.6))
motion=join_arm_motion([base,reverse_arm_motion(base),base],max_frames=frames)
assert len(motion["pose_rows"])==frames
diag=motion_speed_report(motion,max_jerk=1000000,include_peak_frames=True)
assert diag["passed"] and diag["hands"]["primary"]["jerk_samples"]==4
reports=[]
def render(**kw):
    r=render_blender_motion_smoke(**kw,max_motion_input_bytes=4096,timeout=120)
    reports.append(r)
    return r
with tempfile.TemporaryDirectory() as d:
    opts=dict(resolution=(width,height),samples=samples,max_raw_rgb_bytes=raw,max_pixel_samples=work,max_total_pixel_samples=work,renderer=render,reuse_static_frames=True,reuse_repeated_frames=True,surface_style="matte_ceramic",edge_bevel=.06,lighting="studio",max_rendered_pixel_samples=3*pixels*samples,max_rendered_frames=3,max_bounces=2,encode_preset="ultrafast")
    first=materialize_scene_jobs(d,"round6",jobs,motion,**opts)
    second=materialize_scene_jobs(d,"round6",jobs,motion,**{**opts,"max_rendered_frames":4})
    assert not first[0]["cache_hit"] and second[0]["cache_hit"] and len(reports)==1
    r=validate_render_delivery(first[0]["path"],width=width,height=height,frames=frames,fps=fps,max_flicker_candidates=frames-1,max_longest_static_pairs=0,max_decoded_rgb_bytes=raw,regions={"motion":(0,0,1,1)},min_region_active_fraction={"motion":.5},max_candidate_cut_fraction=0)
    assert r["passed"],r["reasons"]
    guard={k:v for k,v in opts.items() if k not in ("renderer","max_total_pixel_samples")}
    try:inspect_scene_cache(d,"round6",jobs[0],motion,**{**guard,"max_rendered_frames":2})
    except ValueError as exc:assert "Rendered frame limit exceeded" in str(exc)
    else:raise AssertionError("frame budget not enforced before cache hit")
    assert reports[0]["rendered_frames"]==3 and reports[0]["encoded"]["fps"]==fps
    print(json.dumps({"status":"pass","frames":frames,"resolution":[width,height],"fps":fps,"codec":r["inspection"]["codec"],"samples":samples,"region_active_fraction":r["inspection"]["regions"]["motion"]["active_fraction"],"candidate_cuts":r["inspection"]["quality"]["candidate_cuts"],"rendered_frames":reports[0]["rendered_frames"],"planned_rendered_pixel_samples":reports[0]["planned_rendered_pixel_samples"],"output_pixel_samples":reports[0]["pixel_samples"],"processed_rgb_bytes":r["inspection"]["processed_rgb_bytes"],"longest_static_pairs":r["inspection"]["quality"]["longest_static_pairs"],"encoded_bytes":reports[0]["encoded"]["bytes"],"peak_jerk":round(diag["hands"]["primary"]["peak_jerk"],3),"cache_reuse":second[0]["cache_hit"],"renderer_calls":len(reports),"elapsed":round(time.monotonic()-start,3)},ensure_ascii=False))
