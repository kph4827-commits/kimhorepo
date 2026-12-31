"""Opt-in CPU integration check with a caller-owned self-contained GLB.

Set PYTHONPATH to recovery, render, story and quality source roots.
No external model or persistent sample output is required.
"""
import argparse
import json
import tempfile
import time
from pathlib import Path

from video_engine.character_asset_cache import (
    materialize_local_glb_character, bind_scene_character_assets,
)
from video_engine.glb_preview import render_glb_character_preview
from video_engine.stage_artifact import fingerprint_stage_artifact
from video_engine.story_scene_contract import build_frame_scene_contract, scene_render_jobs, scene_review_windows
from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
from video_engine.decoded_quality import validate_render_delivery


def verify(asset):
    begin=time.monotonic()
    contract=build_frame_scene_contract(["Original character"],[Scene(Shot("turnaround",4/24),("Original character",))])
    cid=contract["characters"][0]["id"]
    fp=fingerprint_stage_artifact(asset)
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);cache=root/"cache";reports=[]
        def render_view(source,view,png,digest):
            reports.append(render_glb_character_preview(source,expected_sha256=digest,output_path=png,
                resolution=(96,96),samples=1,camera_view=view))
        options=dict(cache_root=cache,character_id=cid,prompt="Original local character",seed=42,
            expected_asset_fingerprint=fp,view_profile="cpu96_s1_v1",required_view_size=(96,96),require_distinct_view_pixels=True)
        first=materialize_local_glb_character(asset_path=asset,render_view=render_view,**options)
        reuse=materialize_local_glb_character(cache_only=True,**options)
        assert not first["cache_hit"] and reuse["cache_hit"] and first["cache_key"]==reuse["cache_key"]
        assert len(reports)==3
        assert all(r["asset_sha256"]==fp["sha256"] for r in reports)
        assert len({r["bounds_span"] for r in reports})==1
        binding=bind_scene_character_assets(cache,contract,{cid:reuse["cache_key"]},required_dimension="3d",
            required_view_size=(96,96),require_distinct_view_pixels=True)
        assert binding["verified_characters"]==1 and binding["characters"][cid]["assets"]["character.glb"]==fp
        movie=root/"turnaround.mp4"
        preview=render_glb_character_preview(reuse["assets"]["character.glb"],expected_sha256=fp["sha256"],output_path=movie,
            resolution=(96,96),samples=1,frames=4,fps=24,orbit_degrees=75)
        jobs=scene_render_jobs(contract)
        review=scene_review_windows(jobs)
        quality=validate_render_delivery(movie,width=96,height=96,frames=4,fps=24,
            scene_review=review,max_dark_fraction=1,max_flicker_candidates=4,max_highlight_fraction=.99,max_highlight_run_frames=1)
        assert quality["passed"],quality["reasons"]
        assert preview["rendered_frames"]==4
        assert quality["inspection"]["quality"]["frames"]==4
        print(json.dumps({"glb_bytes":fp["bytes"],"asset_sha256":fp["sha256"],"mesh_objects":reports[0]["mesh_objects"],
            "vertices":reports[0]["vertices"],"views":len(reports),"cache_hit":reuse["cache_hit"],
            "renderer_calls_on_resume":0,"frames":4,"fps":24,"resolution":[96,96],
            "video_bytes":movie.stat().st_size,"elapsed_seconds":round(time.monotonic()-begin,3),"passed":True}))
    return True


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("asset",type=Path)
    verify(parser.parse_args().asset)
