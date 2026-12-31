"""Cross-role CPU smoke with the existing original skinned fixture.

Use PYTHONPATH=recovery:render:story:quality:action:story/tests/integration
from the parent directory containing the five checked-out role source roots.
No model downloads or retained test video. This is a contract test, not an
artistic character-quality benchmark.
"""
import json
import tempfile
import time
from pathlib import Path

from verify_rigged_character_pipeline import rig_fixture
from video_engine.character_asset_cache import materialize_scene_character_assets
from video_engine.stage_artifact import fingerprint_stage_artifact
from video_engine.story_scene_contract import (
    build_frame_scene_contract, build_character_generation_requests,
    scene_render_jobs, bind_scene_expression_jobs, scene_review_windows,
)
from video_engine.storyboard import Shot
from video_engine.story_continuity import Scene
from video_engine.arm_ik3d import sample_contact_particle_window
from video_engine.glb_preview import render_glb_character_preview
from video_engine.decoded_quality import assemble_verified_video_jobs


def run():
    started=time.monotonic()
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);source=root/"owned.glb";rig_fixture(source);fp=fingerprint_stage_artifact(source)
        contract=build_frame_scene_contract(["Original explorer"],[Scene(Shot("action",4/24),("Original explorer",))])
        cid=contract["characters"][0]["id"];sid=contract["scenes"][0]["id"]
        design={cid:{"prompt":"Original geometric explorer rig","model_id":"kimho-local-glb","dimension":"3d","views":["front","side"],"required_morph_targets":["Smile"]}}
        identity={"fingerprint":fp,"view_profile":"cpu64_s1_v1"}
        requests=build_character_generation_requests(contract,design,project_seed=7,local_glb_assets={cid:{**identity,"asset_path":str(source)}})
        calls=[]
        def render_view(asset,view,png,digest):
            result=render_glb_character_preview(asset,expected_sha256=digest,output_path=png,resolution=(64,64),samples=1,camera_view=view)
            calls.append(result["asset_sha256"])
        options=dict(required_dimension="3d",require_rig_metadata=True,require_skin_weights=True,required_view_size=(64,64),require_distinct_view_pixels=True)
        first=materialize_scene_character_assets(root/"cache",contract,requests,local_render_view=render_view,**options)
        source.unlink()
        stale=materialize_scene_character_assets(root/"cache",contract,requests,cache_only=True,**options)
        assert stale["cache_hits"]==1 and stale["generated_characters"]==0
        offline=build_character_generation_requests(contract,design,project_seed=7,local_glb_assets={cid:identity})
        again=materialize_scene_character_assets(root/"cache",contract,offline,cache_only=True,**options)
        assert first["generated_characters"]==1 and again["cache_hits"]==1 and calls==[fp["sha256"]]*2
        entry=again["characters"][cid];key=entry["cache_key"];asset=root/"cache"/key/"character.glb"
        assert fingerprint_stage_artifact(asset)==fp
        jobs=scene_render_jobs(contract,max_frames_per_job=4)
        expression=bind_scene_expression_jobs(contract,jobs,offline,{sid:{cid:{"Smile":[[0,0],[1,1000],[3,0]]}}},
            animation_bindings={sid:{cid:{"asset_key":key,"animation_offset_frames":0}}},
            animation_asset_timing={key:entry["glb_capabilities"]["animation_timing"]},require_animation_fingerprint=True,
            required_scene_joint_channels={sid:{cid:{"translation":[1]}}})
        job=jobs[0]["id"];track=expression["jobs"][job]["characters"][cid];animation=expression["animation_jobs"][job][cid]
        # The legacy fixture is not authored in a floor-aligned pose.
        # Use an explicit conservative stage below the verified pose box;
        # preserve a separate lower camera margin for visible spark spheres.
        floor=-3.
        transform={"schema_version":1,"axis_map":["z","y","-x"],"scale":2.,"translation":[0.,0.,floor+.03]}
        particles=sample_contact_particle_window({"schema_version":1,"fps":24,"frames":4,"vfx_events":[{"id":"contact","start_frame":0,"end_frame_exclusive":4,"position":[0.,0.,0.]}]},
            0,4,particles_per_event=8,speed=3.,gravity=9.81,gravity_space="world",world_transform=transform,floor_z=floor)
        assert all(p["position"][2]>=floor for f in particles["particle_frames"] for p in f["particles"])
        movie=root/"rig.mp4"
        rendered=render_glb_character_preview(asset,expected_sha256=animation["expected_sha256"],output_path=movie,
            resolution=(96,96),samples=1,frames=4,fps=24,orbit_degrees=0,animate=True,animation_offset_frames=animation["animation_offset_frames"],
            expression_plan=track,particle_window=particles,camera_bounds=[[-3,-3,-4],[3,3,3]],verify_fixed_camera_bounds=True,ground_plane_z=floor)
        assert rendered["bounds_fit_verified"] and rendered["armature_objects"]==1 and rendered["animated_pose_frames"]==4 and rendered["animated_morph_frames"]>=2
        assert rendered["particle_pool_objects"]>0 and rendered["ground_plane_z"]==floor
        out=assemble_verified_video_jobs([{"path":movie,"frames":4}],root/"final.mp4",width=96,height=96,fps=24,
            delivery_options={"scene_review":scene_review_windows(jobs),"max_dark_fraction":1,"max_flicker_candidates":4,"max_highlight_fraction":.99,"max_highlight_run_frames":1,"max_highlight_total_frames":1})
        assert out["published"] and not out["video_reencoded"] and out["frames"]==4
        print(json.dumps({"source_bytes":fp["bytes"],"source_sha256":fp["sha256"],"actual_views":len(calls),
            "offline_cache_hits":again["cache_hits"],"stale_path_cache_hits":stale["cache_hits"],"offline_render_calls":0,"armatures":rendered["armature_objects"],
            "animated_pose_frames":rendered["animated_pose_frames"],"animated_morph_frames":rendered["animated_morph_frames"],
            "particle_pool":rendered["particle_pool_objects"],"visible_particle_rows":sum(len(f["particles"]) for f in particles["particle_frames"]),
            "ground_plane_z":rendered["ground_plane_z"],"frames":4,"fps":24,"resolution":[96,96],"published":out["published"],
            "seconds":round(time.monotonic()-started,3)}))
    return True


if __name__=="__main__":
    import subprocess
    try:run()
    except subprocess.CalledProcessError as exc:
        print(exc.stdout.decode(errors="replace") if isinstance(exc.stdout,bytes) else exc.stdout)
        print(exc.stderr.decode(errors="replace") if isinstance(exc.stderr,bytes) else exc.stderr)
        raise
