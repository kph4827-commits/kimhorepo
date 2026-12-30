import json, time, tempfile
from pathlib import Path
from PIL import Image
from test_glb_preview import sample
from video_engine.character_asset_cache import materialize_character_assets
from video_engine.stage_artifact import fingerprint_stage_artifact,snapshot_verified_stage_artifact
from video_engine.glb_preview import render_glb_character_preview
from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs,plan_scene_action_motion_limits,select_localized_action_repair_windows,run_bounded_scene_action_repairs
from video_engine.arm_ik3d import summarize_motion_job_pose_bounds,plan_shot_particle_camera_bounds,summarize_contact_particle_bounds,sample_contact_particle_window
from video_engine.decoded_quality import assemble_verified_video_jobs
start=time.monotonic()
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    contract=build_frame_scene_contract(["A"],[Scene(Shot("action",.5),("A",))])
    cid=contract["characters"][0]["id"]
    sid=contract["scenes"][0]["id"]
    calls=[]
    def generate(req,out,ref):
        calls.append(req["seed"])
        for i,v in enumerate(req["views"]):
            im=Image.new("RGBA",(64,64),(255*i,0,0,0))
            im.paste((40,100,200,255),(12+i*4,8,44,56))
            im.save(out/(v+".png"))
        sample(out/"character.glb",colored=True)
    opts=dict(model_id="local-test-fixture",dimension="3d",views=["front","side"],generator=generate,require_distinct_view_pixels=True)
    asset=materialize_character_assets(root/"cache",cid,"Original test object",42,**opts)
    reused=materialize_character_assets(root/"cache",cid,"Original test object",42,cache_only=True,**opts)
    assert reused["cache_hit"] and len(calls)==1
    print("asset_cache_hit",reused["cache_hit"],"generation_calls",len(calls),flush=True)
    glb=asset["assets"]["character.glb"]
    jobs=scene_render_jobs(contract,max_frames_per_job=4)
    limits=plan_scene_action_motion_limits(jobs,{sid:[{"start_frame":0,"end_frame_exclusive":12,"min_active_pairs":10,"max_static_run":1}]},static_thresholds={sid:.0001})
    delivery_opts=dict(**limits,action_static_span_limit=4,max_dark_fraction=1,max_flicker_candidates=20)
    camera=[[-1,-1,-1],[1,1,1]]
    def render(path,xs):
        r=render_glb_character_preview(glb,expected_sha256=asset["manifest"]["assets"]["character.glb"]["sha256"],resolution=(64,64),samples=1,frames=4,fps=24,orbit_degrees=0,camera_target_track=[(x,0,0) for x in xs],reuse_static_frames=True,camera_bounds=camera,verify_fixed_camera_bounds=True,output_path=path)
        assert r["bounds_fit_verified"]
        print(path.name,"rendered",r["rendered_frames"],"reused",r["reused_static_frames"],flush=True)
        return r
    tracks=[[-.15,.15,-.15,.15],[-.15]*4,[.15,-.15,.15,-.15]]
    artifacts={}; evaluated=[]; original=[]
    for i,j in enumerate(jobs):
        p=root/f"job{i}.mp4";r=render(p,tracks[i]);fp=fingerprint_stage_artifact(p)
        artifacts[j["id"]]={"path":str(p),"fingerprint":fp};original.append((p,fp))
        evaluated.append({"start_frame":4*i,"end_frame_exclusive":4*(i+1),"evaluated_pose_bounds":r["evaluated_pose_bounds"]})
    ranges=[(0,4),(4,8),(8,12)]
    guide={"shoulder":[0,0,0],"elbow":[0,0,0],"hand":[0,0,0],"clamped":False}
    pose=summarize_motion_job_pose_bounds({"schema_version":1,"fps":24,"poses":[guide]*12},ranges,evaluated_bounds=evaluated)
    particles={"schema_version":1,"fps":24,"frames":12,"vfx_events":[]}
    windows=[{"shot_id":sid,"start_frame":a,"end_frame_exclusive":b,"particle_report":summarize_contact_particle_bounds(sample_contact_particle_window(particles,a,b))} for a,b in ranges]
    framing=plan_shot_particle_camera_bounds({sid:camera},windows,motion_pose_bounds=pose)
    assert framing["shots"][0]["camera_bounds"]==camera
    def assemble(clips,path):
        return assemble_verified_video_jobs(clips,path,width=64,height=64,fps=24,delivery_options=delivery_opts)
    initial=assemble([{"path":str(p),"frames":4} for p,_ in original],root/"failed.mp4")
    print("initial",initial["published"],initial["delivery"]["reasons"],initial["delivery"].get("localized_action_repair_windows"),flush=True)
    assert not initial["published"] and not (root/"failed.mp4").exists()
    narrow=select_localized_action_repair_windows(initial["delivery"])
    assert [(w["start_frame"],w["end_frame_exclusive"]) for w in narrow]==[(4,8)],narrow
    def render_job(job,attempt):
        assert job["id"]==jobs[1]["id"]
        p=root/f"fix{attempt}.mp4";render(p,[-.15,.15,0,-.15])
        return {"path":str(p),"fingerprint":fingerprint_stage_artifact(p)}
    def snapshot(jid,record,attempt):
        dest=root/f"{jid}-{attempt}.mp4"
        snapshot_verified_stage_artifact(record["path"],record["fingerprint"],dest)
        return dest
    result=run_bounded_scene_action_repairs(jobs,initial["delivery"],artifacts,render_job=render_job,snapshot_job=snapshot,assemble_attempt=lambda clips,a:assemble(clips,root/f"result{a}.mp4"),max_rendered_frames=4,use_localized_static_repairs=True)
    print("repair",result["status"],result["published"],result["rendered_frames"],result["attempts"],flush=True)
    assert result["published"] and result["rendered_frames"]==4 and result["attempts"][0]["reused_jobs"]==2
    assert all(fingerprint_stage_artifact(p)==fp for p,fp in original)
print("PASS",round(time.monotonic()-start,3),flush=True)
