"""Cross-role real CPU GLB/PNG/MP4 smoke. Run from the branch-root union."""
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic
from unittest.mock import patch
from PIL import Image
from video_engine.procedural_character3d import ProceduralCharacter3DGenerator
from video_engine.character_asset_cache import materialize_character_assets
from video_engine.glb_preview import render_glb_character_preview
from video_engine.decoded_quality import validate_render_delivery

def run():
    start=monotonic()
    with TemporaryDirectory() as d:
        root=Path(d)
        profile=ProceduralCharacter3DGenerator(resolution=(64,64),samples=1,transparent=True,mesh_lod="low")
        opts=dict(model_id=profile.model_id,model_version=profile.model_version,dimension="3d",views=("front",),
            required_view_size=(64,64),require_rig_metadata=True,require_skin_weights=True,required_morph_targets=["Blink","Smile"])
        args=(root/"cache","hero","Original guardian wave",27)
        first=materialize_character_assets(*args,**opts)
        with patch("video_engine.glb_preview.render_glb_character_preview",side_effect=AssertionError("re-rendered cache hit")):
            reuse=materialize_character_assets(*args,**opts,cache_only=True)
        assert reuse["cache_hit"] and first["cache_key"]==reuse["cache_key"]
        asset=first["assets"]["character.glb"]
        with Image.open(first["assets"]["front.png"]) as im:
            assert im.mode=="RGBA" and im.getchannel("A").getextrema()==(0,255)
        report=render_glb_character_preview(asset,output_path=root/"motion.mp4",resolution=(128,128),samples=1,
            frames=6,fps=24,animate=True,orbit_degrees=0,denoise=True,denoise_mode="impulse",camera_fit_margin=.1)
        assert report["unique_rgb_frames"]==6 and report["animated_pose_frames"]==6
        verdict=validate_render_delivery(root/"motion.mp4",width=128,height=128,frames=6,fps=24,
            dark_span_limit=8,max_dark_run_frames=0,max_longest_static_pairs=1)
        assert verdict["passed"],verdict["reasons"]
        print("LOD",profile.model_version,"bytes",asset.stat().st_size,"weighted vertices",first["glb_capabilities"]["skin_weight_vertices_checked"],
            "cache hit",reuse["cache_hit"],"frames",report["frames"],"unique RGB",report["unique_rgb_frames"],
            "margin",report["camera_coverage"]["min_margin"],"dark spans",verdict["inspection"]["luminance"]["dark_spans"],
            "encoded bytes",report["encoded_bytes"],"elapsed %.3fs"%(monotonic()-start),flush=True)

if __name__=="__main__":run()
