"""Cross-role integration using locally generated original two-skin GLB.

Requires the asset-cache role's modules and Pillow, as well as a system C
compiler. No files are downloaded by this test. Run with the combined role
source trees on PYTHONPATH; temporary binary/model/images are removed.
"""
import hashlib
import json
import shutil
import struct
import subprocess
import tempfile
from copy import deepcopy
from pathlib import Path

from PIL import Image
from video_engine.character_asset_cache import materialize_character_assets
from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
from video_engine.story_scene_contract import build_frame_scene_contract
from video_engine.story_character_assets import build_scene_character_asset_plan
from video_engine.story_gpu_dispatch import build_scene_gpu_dispatch
from video_engine.story_cached_motion import compile_cached_scene_asset_animation
from video_engine.story_gpu_motion import iter_motion_gpu_buffers
from video_engine.story_gpu_motion_native import NativeMotionBackend


def write_two_skin_fixture(path):
    """Original minimal GLB: two separately linked one-joint skin instances."""
    data = bytearray()
    views, accessors = [], []
    def add(raw, kind, component, count, **extra):
        offset = len(data)
        data.extend(raw)
        data.extend(bytes(-len(data) % 4))
        views.append({"buffer":0,"byteOffset":offset,"byteLength":len(raw)})
        accessors.append({"bufferView":len(views)-1,"type":kind,
                          "componentType":component,"count":count,**extra})
        return len(accessors)-1
    pos = add(struct.pack("<9f",-.5,0,0,.5,0,0,0,1,0),
              "VEC3",5126,3,min=[-.5,0,0],max=[.5,1,0])
    joints = add(bytes(12),"VEC4",5121,3)
    weights = add(struct.pack("<12f",*([1,0,0,0]*3)),"VEC4",5126,3)
    matrix = add(struct.pack("<16f",*(1.0 if i%5==0 else 0.0 for i in range(16))),
                 "MAT4",5126,1)
    time = add(struct.pack("<2f",0,3),"SCALAR",5126,2,min=[0],max=[3])
    coat_motion = add(struct.pack("<6f",0,0,0,1,0,0),"VEC3",5126,2)
    armor_motion = add(struct.pack("<6f",0,0,0,0,1,0),"VEC3",5126,2)
    payload = {"asset":{"version":"2.0"},"scene":0,"scenes":[{"nodes":[0,1,2,3]}],
        "nodes":[{"mesh":0,"skin":0},{"name":"coat_joint"},
                 {"mesh":0,"skin":1},{"name":"armor_joint"}],
        "meshes":[{"primitives":[{"attributes":{"POSITION":pos,"JOINTS_0":joints,"WEIGHTS_0":weights}}]}],
        "skins":[{"joints":[1],"inverseBindMatrices":matrix},
                 {"joints":[3],"inverseBindMatrices":matrix}],
        "animations":[{"samplers":[{"input":time,"output":coat_motion,"interpolation":"LINEAR"},
                                   {"input":time,"output":armor_motion,"interpolation":"LINEAR"}],
                       "channels":[{"sampler":0,"target":{"node":1,"path":"translation"}},
                                   {"sampler":1,"target":{"node":3,"path":"translation"}}]}],
        "buffers":[{"byteLength":len(data)}],"bufferViews":views,"accessors":accessors}
    raw = json.dumps(payload,separators=(",",":")).encode()
    raw += b" "*(-len(raw)%4)
    body = struct.pack("<I4s",len(raw),b"JSON")+raw+struct.pack("<I4s",len(data),b"BIN\0")+data
    path.write_bytes(struct.pack("<4sII",b"glTF",2,12+len(body))+body)


def run():
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        contract = build_frame_scene_contract(["Original explorer"],
            [Scene(Shot("coat_a",1),("Original explorer",)),
             Scene(Shot("coat_b",1),("Original explorer",)),
             Scene(Shot("armor",1),("Original explorer",))],fps=24)
        cid = contract["characters"][0]["id"]
        sids = [s["id"] for s in contract["scenes"]]
        designs = {cid:{"prompt":"original geometric explorer","outfit":"coat",
                        "model_id":"kimho-fixture","dimension":"3d"}}
        assets = build_scene_character_asset_plan(contract,designs,
            scene_overrides={sids[2]:{cid:{"outfit":"armor"}}})
        aids = [s["characters"][0]["asset_id"] for s in assets["scenes"]]
        calls = []
        def generator(request, output, reference):
            calls.append(request["seed"])
            for view in request["views"]:
                Image.new("RGBA",(32,32),(80,140,210,255)).save(output/(view+".png"))
            write_two_skin_fixture(output/"character.glb")
        opts = dict(model_id="story-two-skin-fixture",dimension="3d",views=("front",),
                    require_rig_metadata=True,require_skin_weights=True)
        first = materialize_character_assets(root/"cache",cid,"original explorer",42,
            generator=generator,**opts)
        cached = materialize_character_assets(root/"cache",cid,"original explorer",42,
            cache_only=True,**opts)
        assert len(calls)==1 and cached["cache_hit"]
        timing = cached["glb_capabilities"]["animation_timing"]
        key = cached["cache_key"]
        asset = cached["assets"]["character.glb"]
        digest = hashlib.sha256(asset.read_bytes()).hexdigest()
        assert timing["asset_sha256"]==digest
        assert timing["verified_skin_mesh_nodes"]==[
            {"skin_index":0,"mesh_node_ids":[0]},{"skin_index":1,"mesh_node_ids":[2]}]
        assert timing["clip_skin_joint_channel_nodes"]==[[
            {"skin_index":0,"channels":{"translation":[1]}},
            {"skin_index":1,"channels":{"translation":[3]}}]]
        dispatch = build_scene_gpu_dispatch(contract,resolution=(4,4),max_frames_per_dispatch=12)
        bindings = {sids[0]:{cid:{"asset_key":key,"animation_offset_frames":0}},
                    sids[1]:{cid:{"asset_key":key,"continue_previous":True}},
                    sids[2]:{cid:{"asset_key":key,"animation_offset_frames":0}}}
        policies = {aids[0]:{"skin_joint_channels":[{"skin_index":0,"channels":{"translation":[1]},
                                                       "mesh_node_ids":[0]}]},
                    aids[2]:{"skin_joint_channels":[{"skin_index":1,"channels":{"translation":[3]},
                                                       "mesh_node_ids":[2]}]}}
        common = dict(animation_bindings=bindings,verified_bundles=[cached],
                      design_motion_profiles={a:{key:digest} for a in set(aids)})
        compact = compile_cached_scene_asset_animation(contract,assets,dispatch,
                    design_rig_policies=policies,**common)
        bad = deepcopy(policies)
        bad[aids[2]]["skin_joint_channels"][0]["mesh_node_ids"] = [0]
        try:
            compile_cached_scene_asset_animation(contract,assets,dispatch,design_rig_policies=bad,**common)
        except ValueError as exc:
            assert "Missing required scene skin mesh nodes" in str(exc)
        else:
            raise AssertionError("Wrong skin mesh accepted")
        lib = root/"motion.so"
        source = Path(__file__).resolve().parents[2]/"video_engine/native/story_motion_kernel.c"
        subprocess.run([shutil.which("cc") or "cc","-std=c99","-O2","-Wall","-Wextra","-Werror",
                        "-shared","-fPIC",str(source),"-o",str(lib)],check=True)
        ref = list(iter_motion_gpu_buffers(compact,dispatch,lanes=8))
        actual = list(iter_motion_gpu_buffers(compact,dispatch,lanes=8,submit=NativeMotionBackend(lib)))
        assert len(ref)==len(actual)==6
        assert [r["buffer"] for r in ref]==[r["buffer"] for r in actual]
        offsets = [struct.unpack("<12I",r["buffer"])[0] for r in actual]
        assert offsets==[0,12,24,36,0,12]
        print("Verified actual GLB:",asset.stat().st_size,"bytes; 2 skins, cache hit,",
              timing["time_keys_checked"],"time keys;",len(actual),"native jobs;",
              sum(len(r["buffer"]) for r in actual),"exact bytes; offsets",offsets)
        # Byte tampering must be rejected on cache-only reuse.
        raw=asset.read_bytes()
        asset.write_bytes(raw[:-1]+bytes([raw[-1]^1]))
        try:
            compile_cached_scene_asset_animation(contract,assets,dispatch,design_rig_policies=policies,**common)
        except ValueError as exc:
            assert "fingerprint mismatch" in str(exc)
        else:
            raise AssertionError("Story bridge accepted tampered GLB")
        try:
            materialize_character_assets(root/"cache",cid,"original explorer",42,
                cache_only=True,**opts)
        except ValueError:
            print("Tampered GLB rejected before reuse")
        else:
            raise AssertionError("Tampered GLB accepted")


if __name__=="__main__":
    run()
