"""Bounded CPU preview of a trusted, self-contained original character GLB."""
import hashlib
import json
import os
import re
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile

from .blender_smoke import _publish_verified_mp4


_SCRIPT = """
import bpy, json, math, sys
from mathutils import Vector
from pathlib import Path
root=Path(sys.argv[sys.argv.index("--")+1])
settings=json.loads((root/"settings.json").read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.fps=settings["fps"]
scene.render.fps_base=1
bpy.ops.import_scene.gltf(filepath=str(root/"character.glb"))
animated=settings["animate"]
start=0
if animated:
    actions=list(bpy.data.actions)
    if not actions:raise ValueError("No imported animation action")
    start=math.ceil(min(a.frame_range[0] for a in actions))+settings["animation_offset_frames"]
    stop=math.floor(max(a.frame_range[1] for a in actions))
    if start+settings["frames"]-1>stop:raise ValueError("Animation shorter than requested preview")
    scene.frame_set(start)

meshes=[o for o in bpy.context.scene.objects if o.type=="MESH"]
if not meshes:raise ValueError("No imported mesh")
shape_meshes=[o for o in meshes if o.data.shape_keys is not None and len(o.data.shape_keys.key_blocks)>1]
shape_keys=[k for o in shape_meshes for k in o.data.shape_keys.key_blocks if k!=o.data.shape_keys.reference_key]
if len(shape_keys)>4096:raise ValueError("Morph target preview budget exceeded")
shape_names=sorted({k.name for k in shape_keys})
tracks=settings.get("expression_tracks") or {}
if set(tracks)-set(shape_names):raise ValueError("Expression target missing from imported GLB")
# Bind target handles once; matching targets on separate mesh parts move together.
bindings=[(k,tracks[k.name]) for k in shape_keys if k.name in tracks]
if bindings:
    # Explicit plans own the shape-key animation; imported weight actions
    # would otherwise overwrite manually assigned values at render evaluation.
    for mesh in shape_meshes:
        if any(k.name in tracks for k in mesh.data.shape_keys.key_blocks):
            mesh.data.shape_keys.animation_data_clear()
def set_pose(i):
    if animated:scene.frame_set(start+i)
    if bindings:
        for key,values in bindings:key.value=values[i]/1000
        bpy.context.view_layer.update()
# Evaluate each requested skeletal pose once for its world-space bounding box.
# Keep only running extrema, not all vertices or all frame bounds.
lo=Vector((math.inf,)*3);hi=Vector((-math.inf,)*3)
bound_frames=settings["frames"] if animated or bindings else 1
if len(meshes)*bound_frames>24000:raise ValueError("Animated bounds budget exceeded")
for i in range(bound_frames):
    set_pose(i)
    deps=bpy.context.evaluated_depsgraph_get()
    for mesh in meshes:
        obj=mesh.evaluated_get(deps)
        for corner in obj.bound_box:
            p=obj.matrix_world @ Vector(corner)
            if not all(math.isfinite(v) for v in p):raise ValueError("Invalid imported bounds")
            for axis in range(3):
                lo[axis]=min(lo[axis],p[axis]);hi[axis]=max(hi[axis],p[axis])
center=(lo+hi)/2
span=max(hi-lo)
if not math.isfinite(span) or not 0<span<=1e5:raise ValueError("Invalid imported bounds")
scene=bpy.context.scene
scene.render.engine="CYCLES"
scene.cycles.device="CPU"
scene.cycles.use_denoising=False
scene.cycles.use_animated_seed=False
scene.cycles.samples=settings["samples"]
scene.render.resolution_x,scene.render.resolution_y=settings["resolution"]
scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
scene.render.image_settings.color_mode="RGB"
scene.render.filepath=str(root/"preview.png")
scene.world=bpy.data.worlds.new("Studio")
scene.world.color=(.17,.17,.17)
camera=bpy.data.objects.new("Asset camera",bpy.data.cameras.new("Asset camera"))
scene.collection.objects.link(camera)
camera.location=center+Vector((2.8,-4,2.4))*span
camera.rotation_euler=(center-camera.location).to_track_quat("-Z","Y").to_euler()
camera.data.type="ORTHO"
w,h=settings["resolution"]
camera.data.ortho_scale=span*2.15*max(w/h,h/w)
camera.data.clip_end=max(100,span*20)
scene.camera=camera
for i,(direction,energy) in enumerate((((2,-4,5),1000),((-3,-1,2),650),((2,3,4),850))):
    light=bpy.data.lights.new("Preview light "+str(i),"AREA")
    light.energy=energy*span*span;light.size=span*2
    obj=bpy.data.objects.new(light.name,light);scene.collection.objects.link(obj)
    obj.location=center+Vector(direction)*span
    obj.rotation_euler=(center-obj.location).to_track_quat("-Z","Y").to_euler()
frames=settings["frames"]
base=Vector((2.8,-4,2.4))*span
pose_signatures=set();shape_signatures=set()
rigs=[o for o in scene.objects if o.type=="ARMATURE"]
for i in range(frames):
    set_pose(i)
    if animated:
        # Track actual imported pose matrices independently of rendered pixel noise.
        pose_signatures.add(tuple(round(v,6) for o in rigs for bone in o.pose.bones for row in bone.matrix for v in row))
    if animated or bindings:
        shape_signatures.add(tuple(round(k.value,6) for k in shape_keys))
    angle=math.radians(settings["orbit_degrees"])*i/max(1,frames-1)
    x,y,z=base
    camera.location=center+Vector((x*math.cos(angle)-y*math.sin(angle),x*math.sin(angle)+y*math.cos(angle),z))
    camera.rotation_euler=(center-camera.location).to_track_quat("-Z","Y").to_euler()
    scene.render.filepath=str(root/("preview.png" if frames==1 else f"frame_{i:03d}.png"))
    bpy.ops.render.render(write_still=True)
(root/"report.json").write_text(json.dumps({"mesh_objects":len(meshes),"vertices":sum(len(o.data.vertices) for o in meshes),"armature_objects":len(rigs),"animated_pose_frames":len(pose_signatures) if rigs else 0,"morph_mesh_objects":len(shape_meshes),"morph_target_names":shape_names,"animated_morph_frames":len(shape_signatures) if shape_keys else 0,"bounds_scan_frames":bound_frames,"bounds_span":span,"bounds_min":list(lo),"bounds_max":list(hi),"animation_start_frame":start if animated else None}))
"""


def render_glb_character_preview(asset_path, *, expected_sha256=None, output_path=None,
                                 resolution=(96,96), samples=2, timeout=60,
                                 max_asset_bytes=64*1024*1024,frames=1,fps=24,orbit_degrees=45,animate=False,animation_offset_frames=0,expression_plan=None):
    """Import and render one trusted local GLB, without overwriting outputs.

    A private snapshot is checked before Blender; external buffers and images
    are rejected. This is a bounded preview, not a full untrusted-file sandbox.
    """
    if (not isinstance(resolution,(tuple,list)) or len(resolution)!=2 or
        any(type(n) is not int or not 64<=n<=512 or n%2 for n in resolution) or
        type(samples) is not int or not 1<=samples<=16 or type(timeout) is not int or not 1<=timeout<=120 or
        type(max_asset_bytes) is not int or not 20<=max_asset_bytes<=64*1024*1024):
        raise ValueError("Invalid GLB preview budget")
    if (type(frames) is not int or not 1<=frames<=24 or type(fps) is not int or not 24<=fps<=60 or
        type(animate) is not bool or (animate and frames<2) or
        type(animation_offset_frames) is not int or not 0<=animation_offset_frames<=100000 or (not animate and animation_offset_frames!=0) or
        type(orbit_degrees) not in (int,float) or not (0 if animate or expression_plan is not None else 1)<=abs(orbit_degrees)<=360 or
        frames*resolution[0]*resolution[1]*samples>10000000):
        raise ValueError("Invalid GLB turntable budget")
    expression_tracks=None
    if expression_plan is not None:
        if animate:raise ValueError("Explicit expression preview cannot combine imported animation")
        if (not isinstance(expression_plan,dict) or set(expression_plan)!={"schema_version","fps","frames","tracks"} or
            type(expression_plan["schema_version"]) is not int or expression_plan["schema_version"]!=1 or
            type(expression_plan["fps"]) is not int or expression_plan["fps"]!=fps or
            type(expression_plan["frames"]) is not int or expression_plan["frames"]!=frames):
            raise ValueError("Invalid expression plan timeline")
        expression_tracks=expression_plan["tracks"]
        if (not isinstance(expression_tracks,dict) or not 1<=len(expression_tracks)<=32 or
            any(not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,128}",name) or
                not isinstance(values,list) or len(values)!=frames or
                any(type(v) is not int or not 0<=v<=1000 for v in values)
                for name,values in expression_tracks.items())):
            raise ValueError("Invalid expression plan tracks")
    target=Path(output_path) if output_path is not None else None
    if target is not None and target.suffix.lower()!=(".png" if frames==1 else ".mp4"):
        raise ValueError("Unexpected GLB preview output extension")
    path=Path(asset_path).resolve(strict=True)
    if not path.is_file() or path.stat().st_size>max_asset_bytes:raise ValueError("Invalid GLB asset size")
    with path.open("rb") as source:raw=source.read(max_asset_bytes+1)
    if len(raw)<20 or len(raw)>max_asset_bytes:raise ValueError("Invalid GLB asset size")
    digest=hashlib.sha256(raw).hexdigest()
    if expected_sha256 is not None and digest!=expected_sha256:raise ValueError("GLB fingerprint mismatch")
    magic,version,length,size,kind=struct.unpack_from("<4sIII4s",raw)
    if (magic,version,length,kind)!=(b"glTF",2,len(raw),b"JSON") or not 0<size<=min(len(raw)-20,4*1024*1024) or size%4:
        raise ValueError("Invalid GLB header")
    data=json.loads(raw[20:20+size])
    if (not isinstance(data,dict) or not isinstance(data.get("meshes"),list) or not data["meshes"] or
        not isinstance(data.get("buffers"),list) or len(data["buffers"])!=1 or
        not isinstance(data.get("images",[]),list) or
        any(not isinstance(v,dict) or "uri" in v for v in data["buffers"]+data.get("images",[]))):
        raise ValueError("GLB requires self-contained mesh resources")
    if animate and (not isinstance(data.get("animations"),list) or len(data["animations"])!=1):
        raise ValueError("Animation preview requires exactly one GLB animation")
    accessors=data.get("accessors",[])
    if not isinstance(accessors,list) or any(not isinstance(a,dict) or type(a.get("count")) is not int or not 1<=a["count"]<=500000 for a in accessors) or sum(a["count"] for a in accessors)>2000000:
        raise ValueError("GLB accessor budget exceeded")
    exe=shutil.which("blender")
    if exe is None or (frames>1 and (not shutil.which("ffmpeg") or not shutil.which("ffprobe"))):return {"status":"unavailable"}
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        (root/"character.glb").write_bytes(raw)
        del raw
        (root/"settings.json").write_text(json.dumps({"resolution":list(resolution),"samples":samples,"frames":frames,"orbit_degrees":orbit_degrees,"fps":fps,"animate":animate,"animation_offset_frames":animation_offset_frames,"expression_tracks":expression_tracks}))
        script=root/"preview.py";script.write_text(_SCRIPT)
        subprocess.run([exe,"-b","-t","2","--factory-startup","--disable-autoexec","--python-exit-code","1",
                        "--python",str(script),"--",str(root)],capture_output=True,check=True,timeout=timeout)
        from PIL import Image
        paths=[root/"preview.png"] if frames==1 else [root/f"frame_{i:03d}.png" for i in range(frames)]
        hashes=set();png_bytes=0
        for output in paths:
            with Image.open(output,formats=["PNG"]) as image:
                if image.size!=tuple(resolution):raise ValueError("Unexpected GLB preview dimensions")
                image.load()
                if all(lo==hi for lo,hi in image.convert("RGB").getextrema()):raise ValueError("Uniform GLB preview")
                hashes.add(hashlib.sha256(image.tobytes()).hexdigest())
            png_bytes+=output.stat().st_size
        info=json.loads((root/"report.json").read_text())
        report={"status":"pass","device":"CPU","resolution":list(resolution),"samples":samples,
                "asset_sha256":digest,"png_bytes":png_bytes,**info}
        output=paths[0]
        if frames>1:
            output=root/"turntable.mp4"
            subprocess.run(["ffmpeg","-nostdin","-v","error","-threads","2","-framerate",str(fps),"-i",str(root/"frame_%03d.png"),
                "-c:v","libx264","-threads","2","-pix_fmt","yuv420p","-movflags","+faststart",str(output)],check=True,capture_output=True,timeout=timeout)
            from fractions import Fraction
            probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-count_frames","-select_streams","v:0",
                "-show_entries","stream=codec_name,width,height,avg_frame_rate,nb_read_frames,pix_fmt","-of","json",str(output)],timeout=timeout))["streams"][0]
            actual=(probe["codec_name"],probe["width"],probe["height"],Fraction(probe["avg_frame_rate"]),int(probe["nb_read_frames"]),probe["pix_fmt"])
            if actual!=("h264",*resolution,Fraction(fps),frames,"yuv420p"):raise ValueError("Unexpected GLB turntable stream")
            report.update(frames=frames,fps=fps,orbit_degrees=orbit_degrees,animated=animate or expression_tracks is not None,unique_rgb_frames=len(hashes),encoded_bytes=output.stat().st_size,codec="h264")
        if target is not None:report["publication"]=_publish_verified_mp4(output,target)
        return report
