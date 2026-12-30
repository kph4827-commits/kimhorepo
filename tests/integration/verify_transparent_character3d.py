"""Actual transparent CPU character generation, cache, story binding and video.

Run with source roots from separate checked-out branches:
PYTHONPATH=recovery:render:story:quality python recovery/tests/integration/verify_transparent_character3d.py
All test GLB/PNG/MP4 assets remain temporary; no network or paid models.
"""
import json
import subprocess
import tempfile
import time
from pathlib import Path
from unittest.mock import patch
from PIL import Image

from video_engine.procedural_character3d import ProceduralCharacter3DGenerator
from video_engine.character_asset_cache import materialize_scene_character_assets
from video_engine.story_scene_contract import (
    build_frame_scene_contract, build_character_generation_requests, scene_render_jobs,
    bind_scene_expression_jobs, plan_scene_action_motion_limits,
)
from video_engine.storyboard import Shot
from video_engine.story_continuity import Scene
from video_engine.glb_preview import render_glb_character_preview
from video_engine.decoded_quality import assemble_verified_video_jobs
from video_engine.stage_artifact import fingerprint_stage_artifact


def run():
    start=time.monotonic()
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        generator=ProceduralCharacter3DGenerator(resolution=(128,128),samples=2,lighting_preset="soft",denoise=True,transparent=True)
        contract=build_frame_scene_contract(["Original guardian"],[Scene(Shot("greeting",.5),("Original guardian",))])
        cid=contract["characters"][0]["id"];sid=contract["scenes"][0]["id"]
        requests=build_character_generation_requests(contract,{cid:{
            "prompt":"Original guardian robot, wave greeting",
            "model_id":generator.model_id,"dimension":"3d",
            "preview_profile":{"resolution":[128,128],"samples":2,"lighting":"soft","denoise":True,"transparent":True},
            "outfit_color":"#267c88","views":["front","side","back"],"required_morph_targets":["Blink","Smile"]}},
            project_seed=42)
        opts=dict(required_dimension="3d",require_rig_metadata=True,require_skin_weights=True,required_view_size=(128,128),require_distinct_view_pixels=True,min_view_opacity_milli=50)
        # No externally registered generator: the explicit story backend
        # automatically selects the built-in CPU model.
        first=materialize_scene_character_assets(root/"cache",contract,requests,**opts)
        assert requests[cid]["model_version"]==generator.model_version
        explicit={cid:{**requests[cid],"model_version":generator.model_version}}
        with patch("video_engine.glb_preview.render_glb_character_preview",side_effect=AssertionError("cache resume rendered again")):
            reuse=materialize_scene_character_assets(root/"cache",contract,explicit,cache_only=True,**opts)
        assert first["generated_characters"]==1 and reuse["cache_hits"]==1
        assert first["characters"][cid]["cache_key"]==reuse["characters"][cid]["cache_key"]
        entry=reuse["characters"][cid];key=entry["cache_key"];cap=entry["glb_capabilities"]
        asset=root/"cache"/key/"character.glb";fp=fingerprint_stage_artifact(asset)
        assert fp==entry["assets"]["character.glb"]
        coverage={}
        for view in ("front","side","back"):
            with Image.open(root/"cache"/key/(view+".png")) as image:
                assert image.mode=="RGBA"
                alpha=image.getchannel("A");hist=alpha.histogram()
                assert alpha.getextrema()==(0,255)
                coverage[view]=round(sum(i*n for i,n in enumerate(hist))/(255*image.width*image.height),4)
                assert .05<=coverage[view]<.85
        print("Measured alpha-weighted coverage:",coverage,flush=True)
        assert cap["joint_node_count"]==15 and cap["skin_weights_valid"] and cap["morph_payload_valid"]
        assert cap["morph_target_names"]==["Blink","Smile"]
        print("Generated original asset:",fp["bytes"],"bytes;",cap["skin_weight_vertices_checked"],"weighted vertices; three rendered views, cache hit",reuse["cache_hits"],flush=True)
        jobs=scene_render_jobs(contract,max_frames_per_job=12)
        assert len(jobs)==1 and jobs[0]["frames"]==12
        bindings=bind_scene_expression_jobs(contract,jobs,requests,{sid:{cid:{
            "Blink":[[0,0],[4,0],[5,1000],[6,0],[11,0]],"Smile":[[0,0],[6,1000],[11,300]]}}},
            animation_bindings={sid:{cid:{"asset_key":key,"animation_offset_frames":0}}},
            animation_asset_timing={key:cap["animation_timing"]},require_animation_fingerprint=True,
            required_scene_joint_channels={sid:{cid:{"translation":[1],"rotation":[2,3]}}})
        jid=jobs[0]["id"];expr=bindings["jobs"][jid]["characters"][cid]
        anim=bindings["animation_jobs"][jid][cid]
        p=root/"character.mp4"
        rendered=render_glb_character_preview(asset,expected_sha256=anim["expected_sha256"],output_path=p,
            resolution=(192,192),samples=2,fps=24,frames=12,animate=True,animation_offset_frames=anim["animation_offset_frames"],
            expression_plan=expr,orbit_degrees=18,camera_view="three_quarter",camera_fit_margin=.12,
            lighting_preset="studio",ground_plane_z=-.08,denoise=True)
        print("Actual rendered motion:",{k:rendered[k] for k in ("frames","animated_pose_frames","animated_morph_frames","unique_rgb_frames","vertices","excluded_render_meshes","camera_coverage")},flush=True)
        assert rendered["armature_objects"]==1 and rendered["animated_pose_frames"]==12
        assert rendered["animated_morph_frames"]>=6 and rendered["unique_rgb_frames"]==12
        assert rendered["camera_coverage"]["min_margin"]>=.12
        limits=plan_scene_action_motion_limits(jobs,{sid:[{"start_frame":0,"end_frame_exclusive":12,"min_active_pairs":6,"max_static_run":2}]})
        result=assemble_verified_video_jobs([{"path":p,"frames":12}],root/"delivery.mp4",width=192,height=192,fps=24,
            delivery_options={**limits,"max_dark_fraction":0.,"max_dark_run_frames":0,"max_flicker_candidates":2,"max_longest_static_pairs":2,
                              "max_candidate_cut_fraction":.2,"max_highlight_fraction":.4,"max_highlight_run_frames":1,"max_highlight_total_frames":2})
        assert result["published"],result["delivery"]["reasons"]
        assert result["frames"]==12 and not result["video_reencoded"]
        inspection=result["delivery"]["inspection"]
        print(json.dumps({"model":generator.model_id,"model_version":generator.model_version,"glb_sha256":fp["sha256"],"glb_bytes":fp["bytes"],
            "vertices":cap["skin_weight_vertices_checked"],"joints":cap["joint_node_count"],"morph_targets":cap["morph_target_names"],
            "alpha_coverage":coverage,"generated_views":3,"cache_hits":reuse["cache_hits"],"generated_characters":first["generated_characters"],"offline_render_calls":0,"pose_frames":rendered["animated_pose_frames"],
            "expression_frames":rendered["animated_morph_frames"],"unique_rgb_frames":rendered["unique_rgb_frames"],
            "resolution":[192,192],"fps":24,"frames":12,"published":result["published"],"reencoded":result["video_reencoded"],
            "quality":inspection["quality"],"luminance":inspection["luminance"],"motion":inspection.get("scene_motion"),"seconds":round(time.monotonic()-start,3)}),flush=True)
    return True


if __name__=="__main__":
    try:run()
    except subprocess.CalledProcessError as exc:
        print(exc.stderr.decode(errors="replace") if isinstance(exc.stderr,bytes) else exc.stderr,flush=True)
        raise
