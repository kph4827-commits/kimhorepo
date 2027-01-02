"""Bounded CPU preview of a trusted, self-contained original character GLB."""
import hashlib
import json
import math
import os
import re
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile

from .blender_smoke import _publish_verified_mp4
from .render_budgeted import _available_cpu_count

GLB_CHARACTER_PREVIEW_CONTRACT_VERSION=2
GLB_CHARACTER_PREVIEW_ALPHA_PNG_VERSION=1
_SPARK_RADIUS_FRACTION=.04
_CAMERA_VIEWS={"three_quarter":(2.8,-4,2.4),"front":(0,-4,.6),"high":(2.8,-4,5),"side":(4,0,.6),"back":(0,4,.6)}


_SCRIPT = """
import bpy, json, math, sys, hashlib, struct, os, shutil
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

# Blender's glTF importer can create a hidden-render Icosphere in the
# glTF_not_exported collection for armature bone custom shapes. Do not
# scale our camera, floor or pose budget using invisible helper geometry.
# Traverse visible collection paths (an object linked to both a hidden
# and a visible collection is still renderable).
render_collections=[scene.collection];render_objects=set()
while render_collections:
    collection=render_collections.pop()
    if collection.hide_render:continue
    render_objects.update(o for o in collection.objects if not o.hide_render)
    render_collections.extend(collection.children)
all_meshes=[o for o in scene.objects if o.type=="MESH"]
meshes=[o for o in all_meshes if o in render_objects]
excluded_render_meshes=len(all_meshes)-len(meshes)
if not meshes:raise ValueError("No renderable imported mesh")
# A diagnostic neutral material uses one shared shader, without altering
# the asset file or the later contact-spark emission material.
if settings["material_mode"]=="clay":
    clay=bpy.data.materials.new("Preview clay")
    clay.diffuse_color=(.55,.55,.55,1)
    clay.use_nodes=True
    bsdf=clay.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value=(.55,.55,.55,1)
    bsdf.inputs["Roughness"].default_value=.82
    for mesh in {o.data for o in meshes}:
        if not mesh.materials:mesh.materials.append(clay)
        else:
            for i in range(len(mesh.materials)):mesh.materials[i]=clay
shape_meshes=[o for o in meshes if o.data.shape_keys is not None and len(o.data.shape_keys.key_blocks)>1]
shape_keys=[k for o in shape_meshes for k in o.data.shape_keys.key_blocks if k!=o.data.shape_keys.reference_key]
if len(shape_keys)>4096:raise ValueError("Morph target preview budget exceeded")
shape_names=sorted({k.name for k in shape_keys})
tracks=settings.get("expression_tracks") or {}
if set(tracks)-set(shape_names):raise ValueError("Expression target missing from imported GLB")
# Bind target handles once; matching targets on separate mesh parts move together.
bindings=[(k,tracks[k.name]) for k in shape_keys if k.name in tracks]
if bindings:
    # A full override can clear the weight action. Partial overrides on
    # legacy Blender actions mute only the exact controlled value curves.
    # Keep other shape targets and skeletal animation independently active.
    visited=set()
    for mesh in shape_meshes:
        keys=mesh.data.shape_keys
        if keys.as_pointer() in visited:continue
        visited.add(keys.as_pointer())
        target_names={k.name for k in keys.key_blocks if k!=keys.reference_key}
        if not target_names & set(tracks):continue
        ad=keys.animation_data
        if not animated or ad is None or target_names<=set(tracks):
            keys.animation_data_clear()
            continue
        controlled={k.path_from_id("value") for k in keys.key_blocks if k!=keys.reference_key and k.name in tracks}
        actions={ad.action} if ad.action is not None else set()
        for track in ad.nla_tracks:
            for strip in track.strips:
                if strip.type!="CLIP" or strip.action is None:raise ValueError("Unsupported partial shape animation strip")
                actions.add(strip.action)
        for action in actions:
            if getattr(action,"is_action_layered",False) and not getattr(action,"is_action_legacy",False):
                raise ValueError("Unsupported layered partial shape animation")
            for fc in action.fcurves:
                if fc.data_path in controlled:fc.mute=True
        for fc in ad.drivers:
            if fc.data_path in controlled:fc.mute=True
def set_pose(i):
    if animated:scene.frame_set(start+i)
    if bindings:
        for key,values in bindings:key.value=values[i]/1000
        bpy.context.view_layer.update()
# Evaluate each requested skeletal pose once for its world-space bounding box.
# Keep only running extrema, not all vertices or all frame bounds.
lo=Vector((math.inf,)*3);hi=Vector((-math.inf,)*3)
fixed_bounds=settings.get("camera_bounds")
verify_fixed=settings["verify_fixed_camera_bounds"]
bound_frames=0 if fixed_bounds is not None and not verify_fixed else (settings["frames"] if animated or bindings else 1)
observed_lo=Vector((float("inf"),)*3);observed_hi=Vector((-float("inf"),)*3)
if fixed_bounds is not None:
    lo,hi=map(Vector,fixed_bounds)
    bounds_tolerance=max(1e-7,max(hi-lo)*1e-6)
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
                observed_lo[axis]=min(observed_lo[axis],p[axis]);observed_hi[axis]=max(observed_hi[axis],p[axis])
                if fixed_bounds is not None:
                    if p[axis]<lo[axis]-bounds_tolerance or p[axis]>hi[axis]+bounds_tolerance:raise ValueError("Fixed camera bounds do not contain evaluated geometry")
                else:lo[axis]=min(lo[axis],p[axis]);hi[axis]=max(hi[axis],p[axis])
span=max(hi-lo)
if not math.isfinite(span) or not 0<span<=1e5:raise ValueError("Invalid imported bounds")
particle_auto_bounds=None
envelopes=settings["particle_envelope"]
if envelopes:
    boxes=[(lo,hi,0.)]+[(r["min"],r["max"],settings["spark_radius_fraction"]*math.sqrt(r["peak"]/1000)) for r in envelopes]
    final_span=max((b[k]-a[k])/(1-f-g) for a,_,f in boxes for _,b,g in boxes for k in range(3))
    pad=final_span*max(f for _,_,f in boxes)
    # Small numerical guard for Blender single-precision world coordinates.
    tol=max(1e-7,final_span*1e-6)
    lo=Vector([min(a[k]-f*final_span-(tol if f else 0) for a,_,f in boxes) for k in range(3)]);hi=Vector([max(b[k]+f*final_span+(tol if f else 0) for _,b,f in boxes) for k in range(3)])
    span=max(hi-lo)
    if not math.isfinite(span) or not 0<span<=1e5:raise ValueError("Invalid particle-inclusive bounds")
    particle_auto_bounds={"visible_rows":sum(r["rows"] for r in envelopes),"radius_padding":pad,"numeric_guard":tol,"opacity_envelope_count":len(envelopes)}
center=(lo+hi)/2
scene=bpy.context.scene
ground_z=settings["ground_plane_z"]
if ground_z is not None:
    mesh_floor=observed_lo.z if bound_frames else lo.z
    if ground_z>mesh_floor+max(1e-6,span*1e-5) or mesh_floor-ground_z>span*4:
        raise ValueError("Ground plane outside character floor range")
    # Keep this stage object out of the asset mesh lists/bounds; shift by a
    # tiny tolerance to avoid z-fighting at the feet.
    bpy.ops.mesh.primitive_plane_add(size=span*12,location=(center.x,center.y,ground_z-max(1e-6,span*1e-5)))
    ground=bpy.context.object;ground.name="Preview shadow ground"
    material=bpy.data.materials.new("Neutral stage ground");material.use_nodes=True
    bsdf=material.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value=(.12,.12,.12,1)
    bsdf.inputs["Roughness"].default_value=.85
    ground.data.materials.append(material)
scene.render.engine="CYCLES"
scene.cycles.device="CPU"
scene.cycles.use_denoising=False
scene.cycles.use_animated_seed=False
scene.cycles.samples=settings["samples"]
scene.render.resolution_x,scene.render.resolution_y=settings["resolution"]
scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
scene.render.film_transparent=settings["transparent_background"]
scene.render.image_settings.color_mode="RGBA" if settings["transparent_background"] else "RGB"
scene.render.filepath=str(root/"preview.png")
scene.world=bpy.data.worlds.new("Studio")
# Presets reuse the same three lights and the same camera/geometry budget.
preset=settings["lighting_preset"]
ambient,energies,colors={
    "studio":(.17,(1000,650,850),((1,1,1),)*3),
    "soft":(.24,(800,750,650),((1,.95,.9),(1,1,1),(.9,.95,1))),
    "dramatic":(.055,(1350,180,1100),((1,.78,.55),(.65,.8,1),(.45,.7,1)))
}[preset]
scene.world.color=(ambient,)*3
camera=bpy.data.objects.new("Asset camera",bpy.data.cameras.new("Asset camera"))
scene.collection.objects.link(camera)
# One deterministic view vector shared by the initial camera and orbit.
base=Vector(settings["camera_direction"])*span
target_track=settings.get("camera_target_track")
camera_target=center+Vector(target_track[0] if target_track else settings["camera_target_offset"])*span
first_target=list(camera_target);tracked_targets=[]
camera.location=camera_target+base
camera.rotation_euler=(camera_target-camera.location).to_track_quat("-Z","Y").to_euler()
camera.data.type="ORTHO"
w,h=settings["resolution"]
default_scale=span*2.15*max(w/h,h/w)
camera.data.ortho_scale=settings["camera_ortho_scale"] or default_scale
camera.data.clip_end=max(100,span*20)
scene.camera=camera
frames=settings["frames"]
def place_camera(i):
    target=center+Vector(target_track[i] if target_track else settings["camera_target_offset"])*span
    angle=math.radians(settings["orbit_angles"][i])
    x,y,z=base
    camera.location=target+Vector((x*math.cos(angle)-y*math.sin(angle),x*math.sin(angle)+y*math.cos(angle),z))
    camera.rotation_euler=(target-camera.location).to_track_quat("-Z","Y").to_euler()
    return target
coverage=None
if settings["camera_min_margin"] is not None or settings["camera_fit_margin"] is not None:
    # Project only eight corners of the already verified (or trusted fixed)
    # world-space box. No additional mesh/pose scan or rendered frame.
    frame=camera.data.view_frame(scene=scene)
    xl,xh=min(v.x for v in frame),max(v.x for v in frame)
    yl,yh=min(v.y for v in frame),max(v.y for v in frame)
    corners=[Vector((x,y,z)) for x in (lo.x,hi.x) for y in (lo.y,hi.y) for z in (lo.z,hi.z)]
    horizontal=vertical=0.;worst_frame=0;worst_ratio=-1.;initial_scale=camera.data.ortho_scale
    for i in range(frames):
        place_camera(i);inverse=camera.rotation_euler.to_matrix().transposed()
        for corner in corners:
            local=inverse@(corner-camera.location);depth=-local.z
            u=(local.x-xl)/(xh-xl);v=(local.y-yl)/(yh-yl)
            if not camera.data.clip_start<=depth<=camera.data.clip_end:raise ValueError("Camera bounds outside depth clipping")
            xratio=abs(2*u-1);yratio=abs(2*v-1)
            horizontal=max(horizontal,xratio);vertical=max(vertical,yratio)
            if max(xratio,yratio)>worst_ratio:worst_ratio=max(xratio,yratio);worst_frame=i
    target=settings["camera_fit_margin"]
    if target is not None:
        factor=worst_ratio/(1-2*target)
        camera.data.ortho_scale=initial_scale*factor*(1+1e-5)
    factor=camera.data.ortho_scale/initial_scale
    hmargin=(1-horizontal/factor)/2;vmargin=(1-vertical/factor)/2;worst=min(hmargin,vmargin)
    required=settings["camera_min_margin"]
    if (required is not None and worst<required) or (target is not None and worst+1e-6<target):raise ValueError("Camera bounds outside requested margin")
    coverage={"frames_checked":frames,"corners_checked":8*frames,"min_margin":worst,"required_margin":required,"horizontal_margin":hmargin,"vertical_margin":vmargin,"worst_frame":worst_frame,"fit_margin":target}
for i,(direction,energy,color) in enumerate(zip(((2,-4,5),(-3,-1,2),(2,3,4)),energies,colors)):
    light=bpy.data.lights.new("Preview light "+str(i),"AREA")
    light.energy=energy*span*span;light.size=span*2;light.color=color
    obj=bpy.data.objects.new(light.name,light);scene.collection.objects.link(obj)
    obj.location=center+Vector(direction)*span
    obj.rotation_euler=(center-obj.location).to_track_quat("-Z","Y").to_euler()
particle_frames=settings.get("particle_frames") or [[] for _ in range(frames)]
pool_size=max(map(len,particle_frames),default=0);particles=[]
if pool_size:
    # Shared geometry and emission material, fixed object pool across frames.
    # Position is in Blender world coordinates; keep character framing stable.
    import bmesh
    mesh=bpy.data.meshes.new("Contact spark mesh");bm=bmesh.new()
    bmesh.ops.create_icosphere(bm,subdivisions=1,radius=1.0)
    bm.to_mesh(mesh);bm.free()
    material=bpy.data.materials.new("Contact spark emission");material.use_nodes=True
    nodes=material.node_tree.nodes;nodes.clear()
    emission=nodes.new("ShaderNodeEmission");emission.inputs["Color"].default_value=(1,.34,.025,1)
    emission.inputs["Strength"].default_value=8
    material.node_tree.links.new(emission.outputs["Emission"],nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
    mesh.materials.append(material)
    for i in range(pool_size):
        obj=bpy.data.objects.new("Contact spark "+str(i),mesh);scene.collection.objects.link(obj);particles.append(obj)
def signature(values):
    # Canonicalize signed zero to match rounded-float tuple equality.
    # Retain 32 bytes per distinct pose instead of a tuple per rig/frame.
    digest=hashlib.sha256()
    pack=struct.Struct("<d").pack
    for value in values:
        rounded=round(value,6)
        digest.update(pack(rounded if rounded else 0.0))
    return digest.digest()

pose_signatures=set();shape_signatures=set();target_signatures={name:set() for name in shape_names}
rigs=[o for o in scene.objects if o.type=="ARMATURE"]
rendered_frames=reused_static_frames=0;static_outputs={}
for i in range(frames):
    set_pose(i)
    if animated:
        # Track actual imported pose matrices independently of rendered pixel noise.
        pose_signatures.add(signature(v for o in rigs for bone in o.pose.bones for row in bone.matrix for v in row))
    if animated or bindings:
        shape_signatures.add(signature(k.value for k in shape_keys))
        per_name={name:[] for name in shape_names}
        for key in shape_keys:per_name[key.name].append(round(key.value,6))
        for name,values in per_name.items():target_signatures[name].add(signature(values))
    for j,obj in enumerate(particles):
        if j>=len(particle_frames[i]):
            obj.hide_render=True
        else:
            particle=particle_frames[i][j];obj.hide_render=False
            obj.location=particle["position"]
            radius=span*settings["spark_radius_fraction"]*math.sqrt(particle["opacity_milli"]/1000)
            obj.scale=(radius,radius,radius)
    camera_target=place_camera(i)
    if target_track:tracked_targets.append(list(camera_target))
    scene.render.filepath=str(root/("preview.png" if frames==1 else f"frame_{i:03d}.png"))
    state=(settings["orbit_angles"][i],tuple(target_track[i] if target_track else settings["camera_target_offset"]))
    if settings["reuse_static_frames"] and state in static_outputs:
        previous=static_outputs[state]
        try:os.link(previous,scene.render.filepath)
        except OSError:shutil.copyfile(previous,scene.render.filepath)
        reused_static_frames+=1
    else:
        bpy.ops.render.render(write_still=True)
        rendered_frames+=1
        if settings["reuse_static_frames"]:static_outputs[state]=scene.render.filepath
(root/"report.json").write_text(json.dumps({"rendered_frames":rendered_frames,"reused_static_frames":reused_static_frames,"mesh_objects":len(meshes),"excluded_render_meshes":excluded_render_meshes,"vertices":sum(len(o.data.vertices) for o in meshes),"armature_objects":len(rigs),"animated_pose_frames":len(pose_signatures) if rigs else 0,"morph_mesh_objects":len(shape_meshes),"morph_target_names":shape_names,"animated_morph_frames":len(shape_signatures) if shape_keys else 0,"morph_target_unique_values":{name:len(values) for name,values in target_signatures.items()},"bounds_scan_frames":bound_frames,"evaluated_pose_bounds":[list(observed_lo),list(observed_hi)] if bound_frames else None,"bounds_fit_verified":verify_fixed,"particle_auto_bounds":particle_auto_bounds,"bounds_span":span,"camera_target":first_target,"camera_targets":tracked_targets,"camera_coverage":coverage,"camera_ortho_scale":camera.data.ortho_scale,"default_camera_ortho_scale":default_scale,"bounds_min":list(lo),"bounds_max":list(hi),"animation_start_frame":start if animated else None,"particle_pool_objects":pool_size,"particle_frame_counts":[len(row) for row in particle_frames]}))
"""


def _glb_orbit_peak_step(orbit_degrees,total,easing):
    if total<=1:return 0.
    if easing=="linear":return abs(orbit_degrees)/(total-1)
    # Smoothstep's maximal discrete difference straddles the midpoint.
    i=(total-2)//2;a=i/(total-1);b=(i+1)/(total-1)
    return abs(orbit_degrees)*(b*b*(3-2*b)-a*a*(3-2*a))


def _glb_orbit_angles(frames,orbit_degrees,offset=0,total_frames=None,easing="linear",max_step=None,*,frame_limit=24):
    """One global eased orbit timeline shared by planning and rendering."""
    if (type(frame_limit) is not int or not 1<=frame_limit<=96 or type(frames) is not int or not 1<=frames<=frame_limit or type(orbit_degrees) not in (int,float) or not math.isfinite(orbit_degrees) or abs(orbit_degrees)>360 or
        type(offset) is not int or offset<0 or (total_frames is not None and (type(total_frames) is not int or not 2<=total_frames<=100000))):
        raise ValueError("Invalid GLB orbit frame window")
    total=frames if total_frames is None else total_frames
    if offset+frames>total:raise ValueError("Invalid GLB orbit frame window")
    if easing not in ("linear","smooth"):raise ValueError("Invalid GLB orbit easing")
    if max_step is not None:
        if type(max_step) not in (int,float) or not math.isfinite(max_step) or not 0<max_step<=360:raise ValueError("Invalid GLB orbit step limit")
        if _glb_orbit_peak_step(orbit_degrees,total,easing)>max_step+1e-9:raise ValueError("GLB orbit step limit exceeded")
    if easing=="linear":return [orbit_degrees*i/max(1,total-1) for i in range(offset,offset+frames)]
    return [orbit_degrees*t*t*(3-2*t) for t in (i/max(1,total-1) for i in range(offset,offset+frames))]


def _snapshot_glb(path, snapshot, max_asset_bytes, expected_sha256):
    """Copy and hash the exact input once, using bounded binary read buffers."""
    if not path.is_file() or path.stat().st_size>max_asset_bytes:
        raise ValueError("Invalid GLB asset size")
    digest=hashlib.sha256()
    total=0
    with path.open("rb") as source,snapshot.open("wb") as dest:
        while True:
            chunk=source.read(min(1024*1024,max_asset_bytes+1-total))
            if not chunk:break
            total+=len(chunk)
            if total>max_asset_bytes:raise ValueError("Invalid GLB asset size")
            digest.update(chunk)
            dest.write(chunk)
    if total<20:raise ValueError("Invalid GLB asset size")
    fingerprint=digest.hexdigest()
    if expected_sha256 is not None and fingerprint!=expected_sha256:raise ValueError("GLB fingerprint mismatch")
    with snapshot.open("rb") as source:
        magic,version,length,size,kind=struct.unpack("<4sIII4s",source.read(20))
        if (magic,version,length,kind)!=(b"glTF",2,total,b"JSON") or not 0<size<=min(total-20,4*1024*1024) or size%4:
            raise ValueError("Invalid GLB header")
        data=json.loads(source.read(size))
    if (not isinstance(data,dict) or not isinstance(data.get("meshes"),list) or not data["meshes"] or
        not isinstance(data.get("buffers"),list) or len(data["buffers"])!=1 or
        not isinstance(data.get("images",[]),list) or
        any(not isinstance(v,dict) or "uri" in v for v in data["buffers"]+data.get("images",[]))):
        raise ValueError("GLB requires self-contained mesh resources")
    return data,fingerprint


def _validate_preview_pngs(paths,resolution,*,reuse_static_frames=False,denoise=False,transparent_background=False,denoise_mode="median"):
    """Validate every emitted image; reuse validation only for immutable private hardlinks."""
    from PIL import Image,ImageFilter,ImageChops
    if denoise_mode not in ("median","impulse") or (denoise_mode!="median" and not denoise):
        raise ValueError("Invalid preview denoise mode")
    hashes=set();png_bytes=0;checked=0;validated={}
    for output in paths:
        meta=output.stat()
        # Worker process has exited; these private paths cannot change during
        # validation. Copy fallbacks and unrelated files still decode normally.
        key=(meta.st_dev,meta.st_ino,meta.st_size,meta.st_mtime_ns) if reuse_static_frames and meta.st_ino and meta.st_nlink>1 else None
        if key is not None and key in validated:
            digest=validated[key]
        else:
            with Image.open(output,formats=["PNG"]) as image:
                if image.size!=tuple(resolution):raise ValueError("Unexpected GLB preview dimensions")
                image.load()
                rgb=image if image.mode=="RGB" else image.convert("RGB")
                filtered=rgb.filter(ImageFilter.MedianFilter(3)) if denoise else None
                if filtered is not None and denoise_mode=="impulse":
                    # Select only strong outliers; leave moderate gradients
                    # and low-contrast details byte-identical to the input.
                    r,g,b=ImageChops.difference(rgb,filtered).split()
                    mask=ImageChops.lighter(ImageChops.lighter(r,g),b).point([0]*48+[255]*208)
                    filtered=Image.composite(filtered,rgb,mask)
                if transparent_background:
                    if image.mode!="RGBA":raise ValueError("Expected transparent RGBA preview")
                    alpha=image.getchannel("A")
                    lo,hi=alpha.getextrema()
                    if lo!=0 or hi==0:raise ValueError("Missing transparent background or visible character")
                    if filtered is not None:
                        # Never bleed transparent black into an antialiased
                        # silhouette: filter only fully opaque neighborhoods.
                        mask=alpha.filter(ImageFilter.MinFilter(3)).point([0]*255+[255])
                        filtered=Image.composite(filtered,rgb,mask)
                        filtered.putalpha(alpha)
                else:
                    checked_rgb=filtered if filtered is not None else rgb
                    if all(lo==hi for lo,hi in checked_rgb.getextrema()):raise ValueError("Uniform GLB preview")
                digest=hashlib.sha256((filtered if filtered is not None else image).tobytes()).hexdigest()
            if filtered is not None:
                # The worker has exited; updating the private inode applies
                # the filter once to every hardlinked duplicate frame.
                filtered.save(output,format="PNG")
                meta=output.stat()
                if key is not None:key=(meta.st_dev,meta.st_ino,meta.st_size,meta.st_mtime_ns)
            checked+=1
            if key is not None:validated[key]=digest
        hashes.add(digest);png_bytes+=meta.st_size
    return hashes,png_bytes,checked


def render_glb_character_preview(asset_path, *, expected_sha256=None, output_path=None,
                                 resolution=(96,96), samples=2, timeout=60,
                                 max_asset_bytes=64*1024*1024,frames=1,fps=24,orbit_degrees=45,animate=False,animation_offset_frames=0,expression_plan=None,particle_window=None,max_job_raw_rgb_bytes=None,max_job_pixel_samples=None,camera_bounds=None,lighting_preset="studio",material_mode="original",camera_view="three_quarter",camera_target_offset=(0.,0.,0.),camera_target_track=None,camera_min_margin=None,verify_fixed_camera_bounds=False,include_particle_camera_bounds=False,camera_fit_margin=None,camera_ortho_scale=None,orbit_frame_offset=0,orbit_total_frames=None,orbit_easing="linear",max_orbit_step_degrees=None,max_preview_frames=24,reuse_static_frames=False,denoise=False,ground_plane_z=None,transparent_background=False,denoise_mode="median"):
    """Import and render one trusted local GLB, without overwriting outputs.

    A private snapshot is checked before Blender; external buffers and images
    are rejected. Explicit expression tracks may accompany imported motion:
    partial overrides preserve unplanned targets on supported legacy actions.
    An optional trusted pair of world-space min/max bounds locks framing
    across chunks and skips the evaluated-pose bounds scan; caller must
    cover all poses to avoid cropping. Opt-in verification checks visible
    spark spheres during input validation and scans evaluated pose bounds
    before rendering without changing the supplied framing.
    Optional automatic particle bounds cover sparks using the same final-span
    sphere radius; fixed camera bounds remain caller-controlled.
    Optional fit margin adjusts orthographic scale over all projected corners.
    Reuse a measured explicit scale across jobs to avoid shot zoom jumps.
    Optional orbit_frame_offset/orbit_total_frames preserve one scene orbit
    timeline across split render jobs rather than restarting its angle.
    Explicit max_preview_frames (up to 96) permits longer low-resolution jobs
    when both workload budgets are supplied; the absolute pixel-sample and
    timeout caps remain in effect. Shared-scale planning needs the same opt-in.
    Optional portable CPU 3x3 median denoising filters private rendered PNGs
    during existing validation, without increasing ray samples or requiring
    a Blender OIDN build. Opt-in denoise_mode='impulse' only replaces
    strong RGB outliers (48 or more); legacy median mode stays unchanged.
    Opt-in reuse_static_frames only for static assets without animation,
    expressions or particle windows: identical camera states anywhere in the same bounded job
    reuse the rendered PNG, preserving the requested timeline and cadence.
    Opt-in transparent_background emits one RGBA PNG (no ground or MP4);
    denoising leaves original alpha and silhouette edge pixels intact.
    Optional ground_plane_z adds a neutral shadow-catching stage at an explicit
    world Z without altering the asset camera bounds or mesh counts.
    Particle windows use Blender world coordinates and 128 visible sparks
    per frame at most. This is a bounded preview, not a full untrusted-file sandbox.
    """
    if type(denoise) is not bool:raise ValueError("Invalid preview denoising setting")
    if denoise_mode not in ("median","impulse") or (denoise_mode!="median" and not denoise):raise ValueError("Invalid preview denoise mode")
    if type(transparent_background) is not bool or (transparent_background and (frames!=1 or ground_plane_z is not None)):
        raise ValueError("Transparent preview requires one PNG and no ground plane")
    if ground_plane_z is not None and (type(ground_plane_z) not in (int,float) or not math.isfinite(ground_plane_z) or abs(ground_plane_z)>1e5):raise ValueError("Invalid ground plane Z")
    if type(reuse_static_frames) is not bool or (reuse_static_frames and (animate or expression_plan is not None or particle_window is not None)):
        raise ValueError("Static frame reuse requires a static asset without expression or particle tracks")
    if type(include_particle_camera_bounds) is not bool or (include_particle_camera_bounds and (camera_bounds is not None or particle_window is None)):raise ValueError("Automatic particle bounds require a particle window and no fixed camera bounds")
    if type(verify_fixed_camera_bounds) is not bool or (verify_fixed_camera_bounds and camera_bounds is None):raise ValueError("Fixed bounds verification requires camera bounds")
    if camera_min_margin is not None and (type(camera_min_margin) not in (int,float) or not math.isfinite(camera_min_margin) or not 0<=camera_min_margin<=.25):raise ValueError("Invalid camera coverage margin")
    if camera_fit_margin is not None and (type(camera_fit_margin) not in (int,float) or not math.isfinite(camera_fit_margin) or not 0<=camera_fit_margin<=.25 or (camera_min_margin is not None and camera_fit_margin<camera_min_margin)):raise ValueError("Invalid camera fit margin")
    if camera_ortho_scale is not None and (type(camera_ortho_scale) not in (int,float) or not math.isfinite(camera_ortho_scale) or not 1e-6<=camera_ortho_scale<=1e7 or camera_fit_margin is not None):raise ValueError("Invalid explicit camera scale")
    def valid_offset(row):
        return isinstance(row,(tuple,list)) and len(row)==3 and all(type(v) in (int,float) and math.isfinite(v) and abs(v)<=.25 for v in row)
    if not valid_offset(camera_target_offset):
        raise ValueError("Invalid camera target offset")
    if not isinstance(camera_view,str) or camera_view not in _CAMERA_VIEWS:raise ValueError("Invalid camera view")
    if not isinstance(material_mode,str) or material_mode not in ("original","clay"):raise ValueError("Invalid material mode")
    if not isinstance(lighting_preset,str) or lighting_preset not in ("studio","soft","dramatic"):raise ValueError("Invalid lighting preset")
    if (not isinstance(resolution,(tuple,list)) or len(resolution)!=2 or
        any(type(n) is not int or not 64<=n<=1920 or n%2 for n in resolution) or resolution[0]*resolution[1]>1920*1080 or
        type(samples) is not int or not 1<=samples<=16 or type(timeout) is not int or not 1<=timeout<=120 or
        type(max_asset_bytes) is not int or not 20<=max_asset_bytes<=64*1024*1024):
        raise ValueError("Invalid GLB preview budget")
    if (type(max_preview_frames) is not int or not 1<=max_preview_frames<=96 or type(frames) is not int or not 1<=frames<=max_preview_frames or type(fps) is not int or not 24<=fps<=60 or
        type(animate) is not bool or (animate and frames<2) or
        type(animation_offset_frames) is not int or not 0<=animation_offset_frames<=100000 or (not animate and animation_offset_frames!=0) or
        type(orbit_degrees) not in (int,float) or not (0 if animate or expression_plan is not None or particle_window is not None or camera_target_track is not None or reuse_static_frames else 1)<=abs(orbit_degrees)<=360 or
        frames*resolution[0]*resolution[1]*samples>10000000):
        raise ValueError("Invalid GLB turntable budget")
    orbit_angles=_glb_orbit_angles(frames,orbit_degrees,orbit_frame_offset,orbit_total_frames,orbit_easing,max_orbit_step_degrees,frame_limit=max_preview_frames)
    if camera_target_track is not None:
        if (not isinstance(camera_target_track,(list,tuple)) or len(camera_target_track)!=frames or
            any(not valid_offset(row) for row in camera_target_track) or any(camera_target_offset)):
            raise ValueError("Invalid camera target track")
    # High-resolution previews require both explicit per-job workload caps.
    if max(resolution)>512 and (max_job_raw_rgb_bytes is None or max_job_pixel_samples is None):
        raise ValueError("HD preview requires explicit workload budgets")
    if frames>24 and (max_job_raw_rgb_bytes is None or max_job_pixel_samples is None):
        raise ValueError("Long preview requires explicit workload budgets")
    pixels=frames*resolution[0]*resolution[1]
    for limit,required in ((max_job_raw_rgb_bytes,pixels*3),(max_job_pixel_samples,pixels*samples)):
        if limit is not None and (type(limit) is not int or limit<required):raise ValueError("GLB preview workload budget exceeded")
    if camera_bounds is not None:
        if (not isinstance(camera_bounds,(list,tuple)) or len(camera_bounds)!=2 or
            any(not isinstance(row,(list,tuple)) or len(row)!=3 or
                any(type(v) not in (int,float) or not math.isfinite(v) or abs(v)>1e6 for v in row) for row in camera_bounds)):
            raise ValueError("Invalid fixed camera bounds")
        lo,hi=camera_bounds
        if any(a>b for a,b in zip(lo,hi)) or not 0<max(b-a for a,b in zip(lo,hi))<=1e5:
            raise ValueError("Invalid fixed camera bounds")
    expression_tracks=None
    if expression_plan is not None:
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
    particle_frames=None;verified_particles=0;particle_envelopes={}
    if verify_fixed_camera_bounds:
        lo,hi=camera_bounds;span=max(b-a for a,b in zip(lo,hi));tol=max(1e-7,span*1e-6)
    if particle_window is not None:
        if (not isinstance(particle_window,dict) or set(particle_window)!={"schema_version","fps","start_frame","end_frame_exclusive","particle_frames"} or
            type(particle_window["schema_version"]) is not int or particle_window["schema_version"]!=1 or
            type(particle_window["fps"]) is not int or particle_window["fps"]!=fps or
            type(particle_window["start_frame"]) is not int or type(particle_window["end_frame_exclusive"]) is not int or
            particle_window["start_frame"]<0 or particle_window["end_frame_exclusive"]-particle_window["start_frame"]!=frames or
            not isinstance(particle_window["particle_frames"],list) or len(particle_window["particle_frames"])!=frames):
            raise ValueError("Invalid particle preview timeline")
        particle_frames=[]
        for i,row in enumerate(particle_window["particle_frames"]):
            if (not isinstance(row,dict) or set(row)!={"schema_version","frame","fps","particles"} or
                type(row["schema_version"]) is not int or row["schema_version"]!=1 or
                type(row["fps"]) is not int or row["fps"]!=fps or
                type(row["frame"]) is not int or row["frame"]!=particle_window["start_frame"]+i or
                not isinstance(row["particles"],list) or len(row["particles"])>128):
                raise ValueError("Invalid particle preview frame")
            seen=set();visible=[]
            for particle in row["particles"]:
                if (not isinstance(particle,dict) or set(particle)!={"event_id","particle","position","opacity_milli"} or
                    not isinstance(particle["event_id"],str) or not 1<=len(particle["event_id"])<=128 or
                    type(particle["particle"]) is not int or not 0<=particle["particle"]<32 or
                    type(particle["opacity_milli"]) is not int or not 0<=particle["opacity_milli"]<=1000 or
                    not isinstance(particle["position"],(list,tuple)) or len(particle["position"])!=3 or
                    any(type(v) not in (int,float) or not math.isfinite(v) or abs(v)>1e6 for v in particle["position"])):
                    raise ValueError("Invalid particle preview data")
                key=(particle["event_id"],particle["particle"])
                if key in seen:raise ValueError("Duplicate particle preview identity")
                seen.add(key)
                if particle["opacity_milli"]:
                    if verify_fixed_camera_bounds:
                        radius=span*_SPARK_RADIUS_FRACTION*math.sqrt(particle["opacity_milli"]/1000)
                        if any(v-radius<a-tol or v+radius>b+tol for v,a,b in zip(particle["position"],lo,hi)):raise ValueError("Fixed camera bounds do not contain visible spark radius")
                        verified_particles+=1
                    if include_particle_camera_bounds:
                        p=particle["position"];opacity=particle["opacity_milli"];band=(opacity-1)//250
                        if band not in particle_envelopes:particle_envelopes[band]={"min":list(p),"max":list(p),"peak":opacity,"rows":1}
                        else:
                            envelope=particle_envelopes[band]
                            for k in range(3):envelope["min"][k]=min(envelope["min"][k],p[k]);envelope["max"][k]=max(envelope["max"][k],p[k])
                            envelope["peak"]=max(envelope["peak"],opacity);envelope["rows"]+=1
                    visible.append(particle)
            particle_frames.append(visible)
    target=Path(output_path) if output_path is not None else None
    if target is not None and target.suffix.lower()!=(".png" if frames==1 else ".mp4"):
        raise ValueError("Unexpected GLB preview output extension")
    path=Path(asset_path).resolve(strict=True)
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        data,digest=_snapshot_glb(path,root/"character.glb",max_asset_bytes,expected_sha256)
        if animate and (not isinstance(data.get("animations"),list) or len(data["animations"])!=1):
            raise ValueError("Animation preview requires exactly one GLB animation")
        accessors=data.get("accessors",[])
        if not isinstance(accessors,list) or any(not isinstance(a,dict) or type(a.get("count")) is not int or not 1<=a["count"]<=500000 for a in accessors) or sum(a["count"] for a in accessors)>2000000:
            raise ValueError("GLB accessor budget exceeded")
        exe=shutil.which("blender")
        if exe is None or (frames>1 and (not shutil.which("ffmpeg") or not shutil.which("ffprobe"))):return {"status":"unavailable"}
        worker_threads=min(2,_available_cpu_count())
        (root/"settings.json").write_text(json.dumps({"resolution":list(resolution),"samples":samples,"frames":frames,"orbit_degrees":orbit_degrees,"orbit_angles":orbit_angles,"fps":fps,"animate":animate,"animation_offset_frames":animation_offset_frames,"expression_tracks":expression_tracks,"particle_frames":particle_frames,"camera_bounds":camera_bounds,"lighting_preset":lighting_preset,"material_mode":material_mode,"camera_view":camera_view,"camera_direction":_CAMERA_VIEWS[camera_view],"camera_target_offset":list(camera_target_offset),"camera_target_track":camera_target_track,"camera_min_margin":camera_min_margin,"camera_fit_margin":camera_fit_margin,"camera_ortho_scale":camera_ortho_scale,"verify_fixed_camera_bounds":verify_fixed_camera_bounds,"spark_radius_fraction":_SPARK_RADIUS_FRACTION,"particle_envelope":list(particle_envelopes.values()),"reuse_static_frames":reuse_static_frames,"ground_plane_z":ground_plane_z,"transparent_background":transparent_background}))
        script=root/"preview.py";script.write_text(_SCRIPT)
        subprocess.run([exe,"-b","-t",str(worker_threads),"--factory-startup","--disable-autoexec","--python-exit-code","1",
                        "--python",str(script),"--",str(root)],capture_output=True,check=True,timeout=timeout)
        paths=[root/"preview.png"] if frames==1 else [root/f"frame_{i:03d}.png" for i in range(frames)]
        hashes,png_bytes,checked=_validate_preview_pngs(paths,resolution,reuse_static_frames=reuse_static_frames,denoise=denoise,transparent_background=transparent_background,denoise_mode=denoise_mode)
        info=json.loads((root/"report.json").read_text())
        info["particle_bounds_rows_verified"]=verified_particles
        report={"status":"pass","device":"CPU","worker_threads":worker_threads,"resolution":list(resolution),"samples":samples,"denoise":denoise,"denoise_method":("cpu_median_3x3" if denoise_mode=="median" else "cpu_impulse_median_3x3") if denoise else None,"ground_plane_z":ground_plane_z,"transparent_background":transparent_background,
                "asset_sha256":digest,"png_bytes":png_bytes,"validated_png_files":checked,"lighting_preset":lighting_preset,"material_mode":material_mode,"camera_view":camera_view,"camera_target_offset":list(camera_target_offset),"orbit_frame_offset":orbit_frame_offset,"orbit_total_frames":frames if orbit_total_frames is None else orbit_total_frames,"orbit_angles_degrees":orbit_angles,"orbit_easing":orbit_easing,"orbit_peak_step_degrees":_glb_orbit_peak_step(orbit_degrees,frames if orbit_total_frames is None else orbit_total_frames,orbit_easing),**info}
        output=paths[0]
        if frames>1:
            output=root/"turntable.mp4"
            subprocess.run(["ffmpeg","-nostdin","-v","error","-threads",str(worker_threads),"-framerate",str(fps),"-i",str(root/"frame_%03d.png"),
                "-c:v","libx264","-threads",str(worker_threads),"-pix_fmt","yuv420p","-movflags","+faststart",str(output)],check=True,capture_output=True,timeout=timeout)
            from fractions import Fraction
            probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-count_frames","-select_streams","v:0",
                "-show_entries","stream=codec_name,width,height,avg_frame_rate,nb_read_frames,pix_fmt","-of","json",str(output)],timeout=timeout))["streams"][0]
            actual=(probe["codec_name"],probe["width"],probe["height"],Fraction(probe["avg_frame_rate"]),int(probe["nb_read_frames"]),probe["pix_fmt"])
            if actual!=("h264",*resolution,Fraction(fps),frames,"yuv420p"):raise ValueError("Unexpected GLB turntable stream")
            report.update(frames=frames,fps=fps,orbit_degrees=orbit_degrees,animated=animate or expression_tracks is not None or particle_frames is not None or camera_target_track is not None,unique_rgb_frames=len(hashes),encoded_bytes=output.stat().st_size,codec="h264")
        if target is not None:report["publication"]=_publish_verified_mp4(output,target)
        return report


def plan_fixed_shot_camera_scale(camera_bounds, jobs, *, resolution=(96,96), margin=.1,max_preview_frames=24):
    """Fit one explicit orthographic scale before rendering any fixed-bound jobs.

    Each job contains frames, camera_view, orbit_degrees, and optionally a
    normalized camera_target_track or camera_target_offset and shared
    orbit_frame_offset/orbit_total_frames. AABB support
    projections use center/half-extents rather than eight corner transforms.
    Explicit max_preview_frames (up to 96) matches long preview opt-in;
    the prior total planning cap of 24576 frames is retained. Consecutive
    identical camera states reuse their exact support projections.
    The renderer's actual coverage verification remains the final guard.
    """
    if (not isinstance(camera_bounds,(list,tuple)) or len(camera_bounds)!=2 or
        any(not isinstance(row,(list,tuple)) or len(row)!=3 or any(type(v) not in (int,float) or not math.isfinite(v) or abs(v)>1e6 for v in row) for row in camera_bounds)):
        raise ValueError("Invalid fixed shot bounds")
    lo,hi=camera_bounds
    span=max(b-a for a,b in zip(lo,hi))
    if any(a>b for a,b in zip(lo,hi)) or not 0<span<=1e5:raise ValueError("Invalid fixed shot bounds")
    if not isinstance(resolution,(list,tuple)) or len(resolution)!=2 or any(type(v) is not int or not 64<=v<=1920 or v%2 for v in resolution) or resolution[0]*resolution[1]>1920*1080 or type(margin) not in (int,float) or not math.isfinite(margin) or not 0<=margin<=.25:
        raise ValueError("Invalid fixed shot camera profile")
    if not isinstance(jobs,(list,tuple)) or not 1<=len(jobs)<=1024:raise ValueError("Invalid fixed shot camera jobs")
    if type(max_preview_frames) is not int or not 1<=max_preview_frames<=96:raise ValueError("Invalid fixed shot frame limit")
    half=[(b-a)/2 for a,b in zip(lo,hi)]
    w,h=resolution;aspect=max(w,h);width=w/aspect;height=h/aspect
    choices=_CAMERA_VIEWS
    def valid_offset(row):
        return isinstance(row,(list,tuple)) and len(row)==3 and all(type(v) in (int,float) and math.isfinite(v) and abs(v)<=.25 for v in row)
    def support(axis,target):
        return sum(abs(a)*e for a,e in zip(axis,half))+abs(sum(a*b for a,b in zip(axis,target)))
    peak=0.;worst_job=worst_frame=0;frame_count=0;job_scales=[]
    last_state=None;last_needed=None;computed=0
    for j,job in enumerate(jobs):
        if not isinstance(job,dict) or not {"frames","camera_view","orbit_degrees"}<=set(job) or set(job)-{"frames","camera_view","orbit_degrees","camera_target_track","camera_target_offset","orbit_frame_offset","orbit_total_frames","orbit_easing","max_orbit_step_degrees"}:
            raise ValueError("Invalid fixed shot camera job")
        frames,view,orbit=(job[k] for k in ("frames","camera_view","orbit_degrees"))
        offset=job.get("camera_target_offset",(0.,0.,0.));track=job.get("camera_target_track")
        if type(frames) is not int or not 1<=frames<=max_preview_frames or not isinstance(view,str) or view not in choices or type(orbit) not in (int,float) or not math.isfinite(orbit) or abs(orbit)>360 or not valid_offset(offset) or (track is not None and (not isinstance(track,(list,tuple)) or len(track)!=frames or any(not valid_offset(t) for t in track) or any(offset))):
            raise ValueError("Invalid fixed shot camera job")
        if frame_count+frames>24576:raise ValueError("Fixed shot total frame budget exceeded")
        angles=_glb_orbit_angles(frames,orbit,job.get("orbit_frame_offset",0),job.get("orbit_total_frames"),job.get("orbit_easing","linear"),job.get("max_orbit_step_degrees"),frame_limit=max_preview_frames)
        bx,by,bz=choices[view];r=math.hypot(bx,by);length=math.hypot(r,bz);job_peak=0.
        for i in range(frames):
            raw_target=tuple(track[i] if track is not None else offset)
            state=(view,angles[i],raw_target)
            if state==last_state:needed=last_needed
            else:
                angle=math.radians(angles[i])
                x=bx*math.cos(angle)-by*math.sin(angle);y=bx*math.sin(angle)+by*math.cos(angle)
                right=(-y/r,x/r,0.);back=(x/length,y/length,bz/length)
                up=(-back[2]*right[1],back[2]*right[0],back[0]*right[1]-back[1]*right[0])
                target=tuple(v*span for v in raw_target)
                needed=2*max(support(right,target)/width,support(up,target)/height)/(1-2*margin)
                last_state,last_needed=state,needed;computed+=1
            job_peak=max(job_peak,needed)
            if needed>peak:peak=needed;worst_job=j;worst_frame=i
        job_scales.append(job_peak);frame_count+=frames
    scale=peak*1.0001
    if not 1e-6<=scale<=1e7:raise ValueError("Fixed shot camera scale outside supported range")
    return {"schema_version":1,"camera_ortho_scale":scale,"job_required_scales":job_scales,"frames_checked":frame_count,"axis_projections":2*frame_count,"computed_axis_projections":2*computed,"worst_job":worst_job,"worst_frame":worst_frame,"margin":margin}
