"""Explicit cross-role Blender/FFmpeg smoke of original GLB motion previews."""
import argparse
import struct
import subprocess
import tempfile
from pathlib import Path
from time import monotonic

from PIL import Image
from verify_story_native_glb_motion import write_two_skin_fixture
from video_engine.character_asset_cache import materialize_character_assets
from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
from video_engine.story_scene_contract import build_frame_scene_contract
from video_engine.story_character_assets import build_scene_character_asset_plan
from video_engine.story_gpu_dispatch import build_scene_gpu_dispatch
from video_engine.story_cached_motion import compile_cached_scene_asset_animation
from video_engine.story_motion_preview import render_selected_story_motion_previews
from video_engine.story_gpu_motion_batch import iter_motion_gpu_batch_buffers
from video_engine.story_gpu_motion_native import NativeMotionBackend


def run(fixed_camera=False):
    start=monotonic()
    with tempfile.TemporaryDirectory() as d:
        c=build_frame_scene_contract(["original explorer"],
            [Scene(Shot("one",1),("original explorer",)),
             Scene(Shot("two",1),("original explorer",))],fps=24)
        cid=c["characters"][0]["id"]
        sids=[s["id"] for s in c["scenes"]]
        catalog=build_scene_character_asset_plan(c,{cid:{"prompt":"original explorer",
            "outfit":"coat","model_id":"story-fixture","dimension":"3d"}})
        def generator(request,out,reference):
            Image.new("RGBA",(32,32),(80,140,210,255)).save(out/"front.png")
            write_two_skin_fixture(out/"character.glb")
        bundle=materialize_character_assets(Path(d)/"cache",cid,"original explorer",42,
            model_id="story-preview-fixture",dimension="3d",views=("front",),generator=generator,
            require_rig_metadata=True,require_skin_weights=True)
        key=bundle["cache_key"]
        digest=bundle["glb_capabilities"]["animation_timing"]["asset_sha256"]
        dispatch=build_scene_gpu_dispatch(c,resolution=(64,64),max_frames_per_dispatch=2)
        aid=next(iter(catalog["assets"]))
        compact=compile_cached_scene_asset_animation(c,catalog,dispatch,verified_bundles=[bundle],
            design_motion_profiles={aid:{key:digest}},
            design_rig_policies={aid:{"skin_joint_channels":[{"skin_index":0,
                "channels":{"translation":[1]},"mesh_node_ids":[0]}]}},
            animation_bindings={sids[0]:{cid:{"asset_key":key,"animation_offset_frames":0}},
                                sids[1]:{cid:{"asset_key":key,"continue_previous":True}}})
        first=[j for j in dispatch["render_plan"]["jobs"] if j["scene_start_frame"]==0]
        options={}
        if fixed_camera:
            options["fixed_camera_bounds"]={key:[[-2,-2,-2],[2,2,2]]}
            lib=Path(d)/"motion.so"
            source=Path(__file__).resolve().parents[2]/"video_engine/native/story_motion_kernel.c"
            subprocess.run(["cc","-std=c99","-O2","-Wall","-Wextra","-Werror","-shared","-fPIC",
                            str(source),"-o",str(lib)],check=True)
            native=NativeMotionBackend(lib)
            counts=[]
            def submit(commands):
                counts.append(len(commands))
                return native.submit_batch(commands)
            motion=list(iter_motion_gpu_batch_buffers(compact,dispatch,submit_batch=submit,max_batch_jobs=8))
            offsets={r["job_id"]:struct.unpack("<2I",r["buffer"])[0] for r in motion}
            assert len(motion)==24 and counts==[8,8,8]
            assert [offsets[j["id"]] for j in first]==[0,24]
            print("Verified native batch:",len(motion),"jobs;",len(counts),"calls;",sum(len(r["buffer"]) for r in motion),"bytes")
        result=render_selected_story_motion_previews(compact,dispatch,verified_bundles=[bundle],
            selection=[(j["id"],cid) for j in first],resolution=(64,64),samples=1,
            max_total_frames=4,max_total_pixel_samples=16384,**options)
        rows=result["reports"]
        assert [r["clip_offset_frames"] for r in rows]==[0,24]
        assert rows[1]["imported_animation_start_frame"]-rows[0]["imported_animation_start_frame"]==24
        assert all(r["device"]=="CPU" and r["animated_pose_frames"]==2 for r in rows)
        if fixed_camera:
            assert all(r["bounds_fit_verified"] for r in rows)
            assert rows[0]["camera_ortho_scale"]==rows[1]["camera_ortho_scale"]
            print("Fixed camera scale:",rows[0]["camera_ortho_scale"],
                  "margins:",[r["camera_min_margin"] for r in rows])
        print("Real Blender/FFmpeg story preview:",len(rows),"jobs;",
              sum(r["frames"] for r in rows),"frames; unique RGB",
              [r["unique_rgb_frames"] for r in rows],"encoded bytes",
              [r["encoded_bytes"] for r in rows],"offsets",
              [r["clip_offset_frames"] for r in rows],"imported starts",
              [r["imported_animation_start_frame"] for r in rows],
              "elapsed %.2fs"%(monotonic()-start),flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--fixed-camera",action="store_true")
    run(parser.parse_args().fixed_camera)
