"""Bounded original 3D asset render to verify a local Blender CPU pipeline."""
import shutil,subprocess,tempfile
from pathlib import Path

_SCENE = r"""
import bpy,math,sys
from mathutils import Vector
output=sys.argv[sys.argv.index("--")+1]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine="CYCLES"
scene.cycles.device="CPU"
scene.cycles.samples=2
scene.cycles.use_denoising=False
scene.render.resolution_x=96
scene.render.resolution_y=96
scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
scene.render.filepath=output
scene.world=bpy.data.worlds.new("Smoke World")
scene.world.color=(.15,.15,.15)
def material(name,rgba):
    m=bpy.data.materials.new(name);m.diffuse_color=rgba
    m.use_nodes=True;m.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value=rgba
    return m
blue=material("Ceramic Blue",(.05,.3,.7,1))
gold=material("Warm Alloy",(.8,.3,.06,1))
floor=material("Slate",(.16,.19,.25,1))
def box(name,loc,scale,mat):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc)
    o=bpy.context.object;o.name=name;o.scale=scale;o.data.materials.append(mat)
    return o
box("Torso",(0,0,1.3),(.8,.45,.9),blue)
box("Head",(0,0,2.05),(.6,.5,.5),gold)
for side in (-1,1):
    box("Arm",(side*.61,0,1.25),(.25,.28,.85),gold)
    box("Leg",(side*.25,0,.48),(.3,.35,.9),blue)
box("Ground",(0,0,-.08),(5,5,.1),floor)
bpy.ops.object.camera_add(location=(4,-6,3.3))
cam=bpy.context.object;cam.rotation_euler=(Vector((0,0,1.1))-cam.location).to_track_quat("-Z","Y").to_euler()
cam.data.type="ORTHO";cam.data.ortho_scale=3.7;scene.camera=cam
bpy.ops.object.light_add(type="AREA",location=(2,-3,5))
bpy.context.object.data.energy=600;bpy.context.object.data.shape="DISK";bpy.context.object.data.size=4
bpy.context.object.rotation_euler=(Vector((0,0,1))-bpy.context.object.location).to_track_quat("-Z","Y").to_euler()
bpy.ops.render.render(write_still=True)
"""

def render_blender_cpu_smoke(*,timeout=60):
    """Actual CPU render; no GPU/model download; discard temporary media."""
    if type(timeout) is not int or not 1<=timeout<=120:raise ValueError("Invalid timeout")
    exe=shutil.which("blender")
    if not exe:return {"status":"unavailable","reason":"blender_not_found"}
    from PIL import Image,ImageStat
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);script=root/"scene.py";output=root/"smoke.png"
        script.write_text(_SCENE,encoding="utf-8")
        subprocess.run([exe,"-b","-t","2","--factory-startup","--python-exit-code","1","--python",str(script),"--",str(output)],
                           capture_output=True,timeout=timeout,check=True)
        with Image.open(output) as im:
            rgb=im.convert("RGB");size=list(rgb.size);contrast=max(ImageStat.Stat(rgb).stddev)
        if size!=[96,96] or contrast<5:raise ValueError("Invalid or uniform 3D render")
        version=subprocess.check_output([exe,"--version"],timeout=10,text=True).splitlines()[0]
        return {"status":"pass","device":"CPU","resolution":size,"contrast":contrast,"bytes":output.stat().st_size,"blender":version}
