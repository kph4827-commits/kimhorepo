import json,tempfile,time
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs,recommend_scene_job_frame_limit
from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
from video_engine.arm_ik3d import arm_motion_contract,pack_motion_contract,motion_speed_report
from video_engine.render_job_cache import materialize_scene_jobs
from video_engine.blender_smoke import render_blender_motion_smoke
from video_engine.decoded_quality import inspect_mp4,compare_mp4,_decode_rgb
start=time.monotonic()
story=build_frame_scene_contract(["original_robot"],[Scene(Shot("gesture",4/24,"wide"),("original_robot",))])
cap=recommend_scene_job_frame_limit(resolution=(64,64),samples=1,max_job_pixel_samples=16384)
jobs=scene_render_jobs(story,max_frames_per_job=cap,min_frames_per_job=2)
base=arm_motion_contract((.61,0,1.65),[(1.1,0,.8),(.45,.75,1.1)],(0,0,1),fps=24,steps_per_segment=1,upper=.6,lower=.6)
motion=pack_motion_contract({**base,"poses":base["poses"]*2})
assert motion_speed_report(motion)==motion_speed_report({**base,"poses":base["poses"]*2})
reports=[]
def render(**kw):
    r=render_blender_motion_smoke(**kw,max_rendered_pixel_samples=8192,max_motion_input_bytes=4096,timeout=60)
    reports.append(r)
    return r
with tempfile.TemporaryDirectory() as d:
    opts=dict(resolution=(64,64),samples=1,max_pixel_samples=16384,max_total_pixel_samples=16384,renderer=render,reuse_static_frames=True,reuse_repeated_frames=True)
    first=materialize_scene_jobs(d,"round3",jobs,motion,**opts)
    second=materialize_scene_jobs(d,"round3",jobs,motion,**opts)
    assert not first[0]["cache_hit"] and second[0]["cache_hit"] and len(reports)==1
    path=first[0]["path"]
    result=inspect_mp4(path,max_decoded_rgb_bytes=49152)
    assert result["quality"]["frames"]==4
    frames=list(_decode_rgb(path,64,64))
    ref=[frames[0],frames[1],frames[0],frames[1]]
    comparison=compare_mp4(path,ref,max_compared_rgb_bytes=98304,max_mean_mae=5)
    assert comparison["passed"] and comparison["compared_rgb_bytes"]==98304
    assert reports[0]["rendered_frames"]==2 and reports[0]["planned_rendered_pixel_samples"]==8192
    print(json.dumps({"status":"pass","frames":4,"resolution":[64,64],"fps":reports[0]["encoded"]["fps"],"codec":result["codec"],"rendered_frames":reports[0]["rendered_frames"],"planned_rendered_pixel_samples":reports[0]["planned_rendered_pixel_samples"],"output_pixel_samples":reports[0]["pixel_samples"],"compared_rgb_bytes":comparison["compared_rgb_bytes"],"repeat_mae":round(comparison["mae"],5),"cache_reuse":second[0]["cache_hit"],"renderer_calls":len(reports),"elapsed":round(time.monotonic()-start,3)},ensure_ascii=False))
