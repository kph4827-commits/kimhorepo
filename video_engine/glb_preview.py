"""Bounded CPU preview of a trusted, self-contained original character GLB."""
import hashlib
import json
import os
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
bpy.ops.import_scene.gltf(filepath=str(root/"character.glb"))
meshes=[o for o in bpy.context.scene.objects if o.type=="MESH"]
if not meshes:raise ValueError("No imported mesh")
points=[o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
lo=Vector(tuple(min(p[i] for p in points) for i in range(3)))
hi=Vector(tuple(max(p[i] for p in points) for i in range(3)))
center=(lo+hi)/2
span=max(hi-lo)
if not math.isfinite(span) or not 0<span<=1e5:raise ValueError("Invalid imported bounds")
scene=bpy.context.scene
scene.render.engine="CYCLES"
scene.cycles.device="CPU"
scene.cycles.use_denoising=False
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
camera.data.ortho_scale=span*2.15
camera.data.clip_end=max(100,span*20)
scene.camera=camera
for i,(direction,energy) in enumerate((((2,-4,5),1000),((-3,-1,2),650),((2,3,4),850))):
    light=bpy.data.lights.new("Preview light "+str(i),"AREA")
    light.energy=energy*span*span;light.size=span*2
    obj=bpy.data.objects.new(light.name,light);scene.collection.objects.link(obj)
    obj.location=center+Vector(direction)*span
    obj.rotation_euler=(center-obj.location).to_track_quat("-Z","Y").to_euler()
bpy.ops.render.render(write_still=True)
(root/"report.json").write_text(json.dumps({"mesh_objects":len(meshes),"vertices":sum(len(o.data.vertices) for o in meshes)}))
"""


def render_glb_character_preview(asset_path, *, expected_sha256=None, output_path=None,
                                 resolution=(96,96), samples=2, timeout=60,
                                 max_asset_bytes=64*1024*1024):
    """Import and render one trusted local GLB, without overwriting outputs.

    A private snapshot is checked before Blender; external buffers and images
    are rejected. This is a bounded preview, not a full untrusted-file sandbox.
    """
    if (not isinstance(resolution,(tuple,list)) or len(resolution)!=2 or
        any(type(n) is not int or not 64<=n<=512 or n%2 for n in resolution) or
        type(samples) is not int or not 1<=samples<=16 or type(timeout) is not int or not 1<=timeout<=120 or
        type(max_asset_bytes) is not int or not 20<=max_asset_bytes<=64*1024*1024):
        raise ValueError("Invalid GLB preview budget")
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
    accessors=data.get("accessors",[])
    if not isinstance(accessors,list) or any(not isinstance(a,dict) or type(a.get("count")) is not int or not 1<=a["count"]<=500000 for a in accessors) or sum(a["count"] for a in accessors)>2000000:
        raise ValueError("GLB accessor budget exceeded")
    exe=shutil.which("blender")
    if exe is None:return {"status":"unavailable"}
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        (root/"character.glb").write_bytes(raw)
        del raw
        (root/"settings.json").write_text(json.dumps({"resolution":list(resolution),"samples":samples}))
        script=root/"preview.py";script.write_text(_SCRIPT)
        subprocess.run([exe,"-b","-t","2","--factory-startup","--disable-autoexec","--python-exit-code","1",
                        "--python",str(script),"--",str(root)],capture_output=True,check=True,timeout=timeout)
        from PIL import Image
        output=root/"preview.png"
        with Image.open(output,formats=["PNG"]) as image:
            if image.size!=tuple(resolution):raise ValueError("Unexpected GLB preview dimensions")
            image.load()
            if all(lo==hi for lo,hi in image.convert("RGB").getextrema()):raise ValueError("Uniform GLB preview")
        info=json.loads((root/"report.json").read_text())
        report={"status":"pass","device":"CPU","resolution":list(resolution),"samples":samples,
                "asset_sha256":digest,"png_bytes":output.stat().st_size,**info}
        if output_path is not None:
            target=Path(output_path)
            if target.suffix.lower()!=".png":raise ValueError("Expected PNG output path")
            report["publication"]=_publish_verified_mp4(output,target)
        return report
