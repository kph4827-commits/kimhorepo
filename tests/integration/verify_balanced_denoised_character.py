"""Explicit cross-role smoke; reuses original rig fixture, no external model."""
import tempfile,time
from pathlib import Path
from PIL import Image,ImageDraw
from verify_rigged_character_pipeline import rig_fixture
from video_engine.character_asset_cache import materialize_scene_character_assets
from video_engine.storyboard import Shot
from video_engine.story_continuity import Scene
from video_engine.story_scene_contract import build_frame_scene_contract,build_character_generation_requests,scene_render_jobs,bind_scene_expression_jobs
from video_engine.arm_ik3d import plan_segmented_contact_effects,sample_contact_particle_window,summarize_contact_particle_bounds,summarize_motion_job_pose_bounds,plan_shot_particle_camera_bounds
from video_engine.glb_preview import render_glb_character_preview
from video_engine.decoded_quality import assemble_verified_video_jobs

def run():
    start=time.monotonic()
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        contract=build_frame_scene_contract(["Original A"],[Scene(Shot("contact",4/24),("Original A",))])
        cid=contract["characters"][0]["id"];sid=contract["scenes"][0]["id"]
        req=build_character_generation_requests(contract,{cid:{"prompt":"Original geometric test rig","model_id":"local-fixture","dimension":"3d","outfit_color":"#4691d2","views":["front","side"],"required_morph_targets":["Smile"]}},project_seed=42)
        calls=[]
        def gen(request,out,ref):
            calls.append(request["seed"])
            for i,view in enumerate(request["views"]):
                im=Image.new("RGBA",(64,64))
                ImageDraw.Draw(im).polygon([(10+i*5,53),(54,53),(32,9)],fill=(70,145,210,255))
                im.save(out/(view+".png"))
            rig_fixture(out/"character.glb")
        opts=dict(generators={"local-fixture":gen},required_dimension="3d",require_rig_metadata=True,require_skin_weights=True,require_distinct_view_pixels=True,min_view_opacity_milli=100,min_outfit_color_milli=100)
        plan=materialize_scene_character_assets(root/"cache",contract,req,**opts)
        hit=materialize_scene_character_assets(root/"cache",contract,req,cache_only=True,**opts)
        assert len(calls)==1 and hit["cache_hits"]==1
        entry=plan["characters"][cid];key=entry["cache_key"]
        asset=root/"cache"/key/"character.glb";timing=entry["glb_capabilities"]["animation_timing"]
        old=scene_render_jobs(contract,max_frames_per_job=3)
        jobs=scene_render_jobs(contract,max_frames_per_job=3,balance_job_frames=True)
        assert [j["frames"] for j in old]==[3,1] and [j["frames"] for j in jobs]==[2,2]
        bindings=bind_scene_expression_jobs(contract,jobs,req,{sid:{cid:{"Smile":[[0,0],[1,1000],[3,0]]}}},animation_bindings={sid:{cid:{"asset_key":key,"animation_offset_frames":0}}},animation_asset_timing={key:timing},require_animation_fingerprint=True,required_scene_joint_channels={sid:{cid:{"translation":[1]}}})
        def poses(xs):return [dict(shoulder=[0,0,0],elbow=[0,0,0],hand=[x,0,0],clamped=False) for x in xs]
        motion={"schema_version":1,"fps":24,"poses":poses([-1,1,1,1]),"secondary_poses":poses([1,-1,-1,-1])}
        # Contact authored over whole shot, particle windows follow render jobs.
        contact=plan_segmented_contact_effects(motion,[(0,4)],radius=.2,duration_frames=3,include_vfx_envelope=True,include_contact_normal=True,reference_impact_speed=384)
        assert len(contact["vfx_events"])==1 and 0<contact["vfx_events"][0]["intensity_milli"]<1000
        basepart=sample_contact_particle_window(contact,0,4,particles_per_event=8)
        ranges=[(j["start_frame"],j["end_frame_exclusive"]) for j in jobs]
        particles=[sample_contact_particle_window(contact,a,b,particles_per_event=8,adaptive_particle_count=True) for a,b in ranges]
        old_count=sum(len(r["particles"]) for r in basepart["particle_frames"])
        new_count=sum(len(r["particles"]) for p in particles for r in p["particle_frames"])
        assert 0<new_count<old_count
        base={sid:[[-3,-3,-3],[3,3,3]]}
        rows=[{"shot_id":sid,"start_frame":a,"end_frame_exclusive":b,"particle_report":summarize_contact_particle_bounds(p,include_opacity_envelopes=True)} for (a,b),p in zip(ranges,particles)]
        guide=summarize_motion_job_pose_bounds(motion,ranges)
        camera=plan_shot_particle_camera_bounds(base,rows,motion_pose_bounds=guide)["shots"][0]["camera_bounds"]
        clips=[];evaluated=[]
        for i,(job,particle) in enumerate(zip(jobs,particles)):
            anim=bindings["animation_jobs"][job["id"]][cid]
            expr=bindings["jobs"][job["id"]]["characters"][cid]
            p=root/f"job{i}.mp4"
            result=render_glb_character_preview(asset,output_path=p,expected_sha256=anim["expected_sha256"],resolution=(96,96),samples=1,frames=job["frames"],fps=24,orbit_degrees=0,animate=True,animation_offset_frames=anim["animation_offset_frames"],expression_plan=expr,particle_window=particle,camera_bounds=camera,verify_fixed_camera_bounds=True,denoise=True)
            assert result["bounds_fit_verified"] and result["armature_objects"]==1 and result["denoise_method"]=="cpu_median_3x3"
            assert result["animated_pose_frames"]==2 and result["unique_rgb_frames"]==2
            clips.append({"path":p,"frames":2})
            evaluated.append({"start_frame":job["start_frame"],"end_frame_exclusive":job["end_frame_exclusive"],"evaluated_pose_bounds":result["evaluated_pose_bounds"]})
        verified=summarize_motion_job_pose_bounds(motion,ranges,evaluated_bounds=evaluated)
        assert plan_shot_particle_camera_bounds(base,rows,motion_pose_bounds=verified)["shots"][0]["camera_bounds"]==camera
        out=assemble_verified_video_jobs(clips,root/"final.mp4",width=96,height=96,fps=24,delivery_options={"max_dark_fraction":1,"max_flicker_candidates":4,"max_highlight_fraction":.75})
        assert out["published"] and out["frames"]==4 and not out["video_reencoded"]
        print("generation_calls",len(calls),"cache_hits",hit["cache_hits"],"jobs",[3,1],"->",[2,2],"particle_rows",old_count,"->",new_count,"highlight_peak",out["delivery"]["inspection"]["luminance"]["peak_highlight_fraction"],"frames",out["frames"],"published",out["published"],"seconds",round(time.monotonic()-start,3),flush=True)
if __name__=="__main__":run()
