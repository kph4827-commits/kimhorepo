"""Explicit integration test across separate role worktrees (synthetic original rig)."""
import json,struct,tempfile,time
from pathlib import Path
from PIL import Image,ImageDraw
from video_engine.character_asset_cache import materialize_character_assets,materialize_scene_character_assets
from video_engine.storyboard import Shot
from video_engine.story_continuity import Scene
from video_engine.story_scene_contract import build_frame_scene_contract,build_character_generation_requests,scene_render_jobs,bind_scene_expression_jobs
from video_engine.arm_ik3d import plan_segmented_contact_effects,sample_contact_particle_window,summarize_contact_particle_bounds,summarize_motion_job_pose_bounds,plan_shot_particle_camera_bounds
from video_engine.glb_preview import render_glb_character_preview
from video_engine.decoded_quality import assemble_verified_video_jobs

def rig_fixture(asset):
    # Self-authored three-vertex skinned fixture with a translating joint and Smile morph.
    blob=bytearray();views=[];accessors=[]
    def add(raw,kind,component,count,**extra):
        offset=len(blob);blob.extend(raw);blob.extend(bytes(-len(blob)%4))
        views.append({"buffer":0,"byteOffset":offset,"byteLength":len(raw)})
        accessors.append({"bufferView":len(views)-1,"type":kind,"componentType":component,"count":count,**extra})
        return len(accessors)-1
    pos=add(struct.pack("<9f",-.5,0,0,.5,0,0,0,1,0),"VEC3",5126,3,min=[-.5,0,0],max=[.5,1,0])
    joints=add(bytes(12),"VEC4",5121,3)
    weights=add(struct.pack("<12f",*([1,0,0,0]*3)),"VEC4",5126,3)
    matrix=add(struct.pack("<16f",*(1 if i%5==0 else 0 for i in range(16))),"MAT4",5126,1)
    times=add(struct.pack("<2f",0,0.125),"SCALAR",5126,2,min=[0],max=[.125])
    shifts=add(struct.pack("<6f",0,0,0,1.5,0,0),"VEC3",5126,2)
    delta=add(struct.pack("<9f",0,0,0,0,0,0,0,.5,0),"VEC3",5126,3,min=[0,0,0],max=[0,.5,0])
    smile=add(struct.pack("<2f",0,1),"SCALAR",5126,2)
    data={"asset":{"version":"2.0"},"scene":0,"scenes":[{"nodes":[0,1]}],
          "nodes":[{"mesh":0,"skin":0},{"name":"joint"}],
          "meshes":[{"primitives":[{"attributes":{"POSITION":pos,"JOINTS_0":joints,"WEIGHTS_0":weights},"targets":[{"POSITION":delta}]}],"weights":[0],"extras":{"targetNames":["Smile"]}}],
          "skins":[{"joints":[1],"inverseBindMatrices":matrix}],
          "animations":[{"samplers":[{"input":times,"output":shifts,"interpolation":"LINEAR"},{"input":times,"output":smile,"interpolation":"LINEAR"}],
            "channels":[{"sampler":0,"target":{"node":1,"path":"translation"}},{"sampler":1,"target":{"node":0,"path":"weights"}}]}],
          "buffers":[{"byteLength":len(blob)}],"bufferViews":views,"accessors":accessors}
    raw=json.dumps(data).encode();raw+=b" "*(-len(raw)%4)
    body=struct.pack("<I4s",len(raw),b"JSON")+raw+struct.pack("<I4s",len(blob),b"BIN\0")+blob
    asset.write_bytes(struct.pack("<4sII",b"glTF",2,12+len(body))+body)

def run():
    start=time.monotonic()
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        contract=build_frame_scene_contract(["Original A"],[Scene(Shot("contact",4/24),("Original A",))])
        cid=contract["characters"][0]["id"];sid=contract["scenes"][0]["id"]
        requests=build_character_generation_requests(contract,{cid:{"prompt":"Original geometric explorer test rig","model_id":"local-fixture","model_version":"1","dimension":"3d","views":["front","side"],"required_morph_targets":["Smile"]}},project_seed=42)
        calls=[]
        def generator(req,out,ref):
            calls.append(req["seed"])
            for i,view in enumerate(req["views"]):
                im=Image.new("RGBA",(64,64))
                ImageDraw.Draw(im).polygon([(10+i*5,53),(54,53),(32,9)],fill=(70,145,210,255))
                im.save(out/(view+".png"))
            rig_fixture(out/"character.glb")
        opts=dict(generators={"local-fixture":generator},required_dimension="3d",require_rig_metadata=True,require_skin_weights=True,require_distinct_view_pixels=True,min_view_opacity_milli=100)
        plan=materialize_scene_character_assets(root/"cache",contract,requests,**opts)
        again=materialize_scene_character_assets(root/"cache",contract,requests,cache_only=True,**opts)
        assert len(calls)==1 and again["cache_hits"]==1
        entry=plan["characters"][cid];key=entry["cache_key"]
        asset=root/"cache"/key/"character.glb";timing=entry["glb_capabilities"]["animation_timing"]
        jobs=scene_render_jobs(contract,max_frames_per_job=4)
        bindings=bind_scene_expression_jobs(contract,jobs,requests,{sid:{cid:{"Smile":[[0,0],[1,1000],[3,0]]}}},animation_bindings={sid:{cid:{"asset_key":key,"animation_offset_frames":0}}},animation_asset_timing={key:timing},require_animation_fingerprint=True,required_scene_joint_channels={sid:{cid:{"translation":[1]}}})
        expr=bindings["jobs"][jobs[0]["id"]]["characters"][cid]
        anim=bindings["animation_jobs"][jobs[0]["id"]][cid]
        assert anim["expected_sha256"]==entry["assets"]["character.glb"]["sha256"]
        print("asset generation",len(calls),"cache_hits",again["cache_hits"],"expression",expr["tracks"],flush=True)
        def poses(xs):return [dict(shoulder=[0,0,0],elbow=[0,0,0],hand=[x,0,0],clamped=False) for x in xs]
        motion={"schema_version":1,"fps":24,"poses":poses([-1,1,1,1]),"secondary_poses":poses([1,-1,-1,-1])}
        windows=[(0,4)]
        contact=plan_segmented_contact_effects(motion,windows,radius=.2,duration_frames=3,include_vfx_envelope=True,include_contact_normal=True)
        assert len(contact["vfx_events"])==1
        particles=sample_contact_particle_window(contact,0,4,particles_per_event=4)
        particle_report=summarize_contact_particle_bounds(particles,include_opacity_envelopes=True)
        assert particle_report["visible_particle_rows"]>0
        base={sid:[[-3,-3,-3],[3,3,3]]}
        rows=[{"shot_id":sid,"start_frame":0,"end_frame_exclusive":4,"particle_report":particle_report}]
        guide=summarize_motion_job_pose_bounds(motion,windows)
        camera=plan_shot_particle_camera_bounds(base,rows,motion_pose_bounds=guide)["shots"][0]["camera_bounds"]
        p=root/"rig.mp4"
        result=render_glb_character_preview(asset,expected_sha256=anim["expected_sha256"],output_path=p,resolution=(96,96),samples=1,frames=4,fps=24,orbit_degrees=0,animate=True,animation_offset_frames=anim["animation_offset_frames"],expression_plan=expr,particle_window=particles,camera_bounds=camera,verify_fixed_camera_bounds=True)
        assert result["bounds_fit_verified"] and result["armature_objects"]==1 and result["animated_pose_frames"]==4
        assert result["animated_morph_frames"]>=2 and result["particle_pool_objects"]>0
        verified=summarize_motion_job_pose_bounds(motion,windows,evaluated_bounds=[{"start_frame":0,"end_frame_exclusive":4,"evaluated_pose_bounds":result["evaluated_pose_bounds"]}])
        assert plan_shot_particle_camera_bounds(base,rows,motion_pose_bounds=verified)["shots"][0]["camera_bounds"]==camera
        print("render", {k:result[k] for k in ("frames","armature_objects","animated_pose_frames","animated_morph_frames","particle_pool_objects","particle_bounds_rows_verified","unique_rgb_frames","bounds_fit_verified")},flush=True)
        out=assemble_verified_video_jobs([{"path":p,"frames":4}],root/"final.mp4",width=96,height=96,fps=24,delivery_options={"max_dark_fraction":1,"max_flicker_candidates":4})
        assert out["published"] and out["frames"]==4 and not out["video_reencoded"]
        print("quality passed",out["published"],"duration_s",round(time.monotonic()-start,3),flush=True)
if __name__=="__main__":run()
