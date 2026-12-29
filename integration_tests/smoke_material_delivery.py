import json,tempfile,time
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs,recommend_scene_job_frame_limit
from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
from video_engine.arm_ik3d import arm_motion_contract,pack_motion_contract,motion_speed_report
from video_engine.render_job_cache import materialize_scene_jobs,inspect_scene_cache
from video_engine.blender_smoke import render_blender_motion_smoke
from video_engine.decoded_quality import validate_render_delivery
start=time.monotonic()
story=build_frame_scene_contract(["original_robot"],[Scene(Shot("gesture",4/24,"wide"),("original_robot",))])
cap=recommend_scene_job_frame_limit(resolution=(128,128),samples=2,max_job_pixel_samples=131072)
jobs=scene_render_jobs(story,max_frames_per_job=cap,min_frames_per_job=2)
base=arm_motion_contract((.61,0,1.65),[(1.1,0,.8),(.45,.75,1.1)],(0,0,1),fps=24,steps_per_segment=1,upper=.6,lower=.6)
motion=pack_motion_contract({**base,"poses":base["poses"]*2})
diag=motion_speed_report(motion,max_jerk=1000000,include_peak_frames=True)
assert diag["passed"] and diag["hands"]["primary"]["jerk_samples"]==1
reports=[]
def render(**kw):
    r=render_blender_motion_smoke(**kw,max_motion_input_bytes=4096,timeout=90)
    reports.append(r)
    return r
with tempfile.TemporaryDirectory() as d:
    opts=dict(resolution=(128,128),samples=2,max_pixel_samples=131072,max_total_pixel_samples=131072,renderer=render,reuse_static_frames=True,reuse_repeated_frames=True,surface_style="metallic",lighting="studio",max_rendered_pixel_samples=65536)
    first=materialize_scene_jobs(d,"round4",jobs,motion,**opts)
    second=materialize_scene_jobs(d,"round4",jobs,motion,**opts)
    assert not first[0]["cache_hit"] and second[0]["cache_hit"] and len(reports)==1
    r=validate_render_delivery(first[0]["path"],width=128,height=128,frames=4,fps=24,max_flicker_candidates=3,max_longest_static_pairs=0,max_decoded_rgb_bytes=196608)
    assert r["passed"],r["reasons"]
    guard={k:v for k,v in opts.items() if k not in ("renderer","max_total_pixel_samples")}
    try:
        inspect_scene_cache(d,"round4",jobs[0],motion,**{**guard,"max_rendered_pixel_samples":65535})
    except ValueError as exc:assert "Rendered pixel sample budget exceeded" in str(exc)
    else:raise AssertionError("budget not enforced before cache hit")
    assert reports[0]["rendered_frames"]==2 and reports[0]["surface_style"]=="metallic"
    print(json.dumps({"status":"pass","frames":4,"resolution":[128,128],"fps":reports[0]["encoded"]["fps"],"codec":r["inspection"]["codec"],"surface_style":reports[0]["surface_style"],"rendered_frames":reports[0]["rendered_frames"],"planned_rendered_pixel_samples":reports[0]["planned_rendered_pixel_samples"],"output_pixel_samples":reports[0]["pixel_samples"],"processed_rgb_bytes":r["inspection"]["processed_rgb_bytes"],"longest_static_pairs":r["inspection"]["quality"]["longest_static_pairs"],"peak_jerk":round(diag["hands"]["primary"]["peak_jerk"],3),"cache_reuse":second[0]["cache_hit"],"renderer_calls":len(reports),"elapsed":round(time.monotonic()-start,3)},ensure_ascii=False))
