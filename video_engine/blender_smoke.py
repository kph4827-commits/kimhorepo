"""Bounded original 3D asset render to verify a local Blender CPU pipeline."""
import json,shutil,subprocess,tempfile,os,math
from fractions import Fraction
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

def _inspect_motion_pngs(root,frames,resolution,*,stats=None,max_unique_png_bytes=None,png_cache_frames=2):
    """Reuse a bounded number of decoded PNGs by inode and stat identity."""
    if type(png_cache_frames) is not int or not 1<=png_cache_frames<=8:raise ValueError("Invalid PNG cache size")
    from PIL import Image,ImageChops,ImageStat
    from collections import OrderedDict
    if max_unique_png_bytes is not None and (type(max_unique_png_bytes) is not int or max_unique_png_bytes<1):raise ValueError("Invalid PNG byte budget")
    previous=None;previous_key=None;previous_path=None;changes=[];sizes=[];unique={};decoded=0;recent=OrderedDict();pair_changes={};unique_bytes=0
    seen=set()
    def load(key,path):
        nonlocal decoded
        if key in recent:
            recent.move_to_end(key);return recent[key]
        if len(recent)==png_cache_frames:recent.popitem(last=False)
        with Image.open(path) as image:
            if image.mode=="RGB":image.load();rgb=image
            else:rgb=image.convert("RGB")
        decoded+=1
        if rgb.size!=resolution or (key not in seen and max(ImageStat.Stat(rgb).stddev)<5):raise ValueError("Invalid motion frame")
        seen.add(key);recent[key]=rgb
        return rgb
    for index in range(frames):
        path=root/("frame_%03d.png"%index)
        st=path.stat();sizes.append(st.st_size)
        inode=(st.st_dev,st.st_ino) if st.st_ino else path
        unique_bytes+=st.st_size-unique.get(inode,0);unique[inode]=st.st_size
        if max_unique_png_bytes is not None and unique_bytes>max_unique_png_bytes:raise ValueError("Unique PNG byte budget exceeded")
        key=(inode,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
        if previous_key is not None and key==previous_key:
            changes.append(0.)
            continue
        if previous_key is None:rgb=load(key,path)
        else:
            pair=frozenset((previous_key,key))
            if pair in pair_changes:
                rgb=recent.get(key)
                if rgb is not None:recent.move_to_end(key)
            else:
                if previous is None:previous=load(previous_key,previous_path)
                rgb=load(key,path)
                pair_changes[pair]=sum(ImageStat.Stat(ImageChops.difference(rgb,previous)).mean)/(3*255)
            changes.append(pair_changes[pair])
        previous=rgb;previous_key=key;previous_path=path
    if stats is not None:stats["png_difference_evaluations"]=len(pair_changes)
    return changes,sizes,unique,decoded

def _median_denoise_image(im,edge_threshold=None):
    from PIL import Image,ImageChops,ImageFilter
    filtered=im.filter(ImageFilter.MedianFilter(3))
    if edge_threshold is None:return filtered
    rgb=im if im.mode=="RGB" else im.convert("RGB")
    filtered_rgb=filtered if filtered.mode=="RGB" else filtered.convert("RGB")
    r,g,b=ImageChops.difference(rgb,filtered_rgb).split()
    delta=ImageChops.lighter(ImageChops.lighter(r,g),b)
    mask=delta.point([255 if v<=edge_threshold else 0 for v in range(256)])
    result=Image.composite(filtered,im,mask)
    if im.mode=="RGBA":result.putalpha(im.getchannel("A"))
    return result

def _bilateral_denoise_image(im,sigma,*,stripe_rows=64):
    """Bounded 3x3 edge-aware RGB filtering; keep alpha and use a 256-entry range LUT."""
    import numpy as np
    from PIL import Image
    if type(sigma) not in (int,float) or not math.isfinite(sigma) or not 1<=sigma<=80:raise ValueError("Invalid bilateral denoise setting")
    if type(stripe_rows) is not int or not 1<=stripe_rows<=256:raise ValueError("Invalid bilateral stripe size")
    rgb=np.asarray(im if im.mode=="RGB" else im.convert("RGB"),dtype=np.uint8)
    h,w=rgb.shape[:2]
    padded=np.pad(rgb,((1,1),(1,1),(0,0)),mode="edge")
    out=np.empty_like(rgb)
    scale=2*float(sigma)**2
    # Integer RGB differences have only 256 possible values. Do exp once per
    # value, not once per neighbor pixel, and reuse the same table in each stripe.
    levels=np.arange(256,dtype=np.float32)
    ranges=np.exp(-(levels*levels)/scale)
    cross=ranges*.5;corner=ranges*.25
    offsets=tuple((dy,dx,cross if dy==0 or dx==0 else corner) for dy in (-1,0,1) for dx in (-1,0,1) if dy or dx)
    for top in range(0,h,stripe_rows):
        end=min(h,top+stripe_rows)
        center=rgb[top:end].astype(np.float32)
        accum=center.copy()
        weights=np.ones((end-top,w),dtype=np.float32)
        for dy,dx,table in offsets:
            neighbor=padded[top+1+dy:end+1+dy,1+dx:w+1+dx].astype(np.float32)
            # Three direct channel reductions avoid a full RGB difference
            # temporary and a generic axis-reduction loop on every stripe.
            delta=np.abs(neighbor[...,0]-center[...,0])
            np.maximum(delta,np.abs(neighbor[...,1]-center[...,1]),out=delta)
            np.maximum(delta,np.abs(neighbor[...,2]-center[...,2]),out=delta)
            factor=table[delta.astype(np.uint8)]
            weights+=factor
            accum+=neighbor*factor[...,None]
        out[top:end]=np.rint(accum/weights[...,None]).clip(0,255).astype(np.uint8)
    result=Image.fromarray(out,"RGB")
    if im.mode=="RGBA":result.putalpha(im.getchannel("A"))
    return result


def _filter_unique_pngs(root,frames,filter_image,*,compress_level=None):
    """Filter each private PNG inode once; hard-linked duplicate frames remain shared."""
    from PIL import Image
    if compress_level is not None and (type(compress_level) is not int or not 0<=compress_level<=9):raise ValueError("Invalid postprocess PNG compression")
    options={} if compress_level is None else {"compress_level":compress_level}
    seen=set();processed=0
    for i in range(frames):
        path=root/("frame_%03d.png"%i)
        st=path.stat();key=(st.st_dev,st.st_ino) if st.st_ino else path
        if key in seen:continue
        seen.add(key)
        with Image.open(path) as im:filtered=filter_image(im)
        # Temporary render tree is private; retain inode so hard links stay valid.
        filtered.save(path,format="PNG",**options)
        processed+=1
    return processed


def _median_denoise_frames(root,frames,edge_threshold=None,*,compress_level=None):
    """Portable optional CPU median filter; process hard-linked frames once."""
    if edge_threshold==0:return 0
    return _filter_unique_pngs(root,frames,lambda im:_median_denoise_image(im,edge_threshold),compress_level=compress_level)


def _write_motion_input(path,motion,*,reuse_sources=None,geometry_only=False,max_bytes=None):
    """Serialize consumed fields, optionally stopping before exceeding the file budget."""
    if max_bytes is not None and (type(max_bytes) is not int or max_bytes<1):raise ValueError("Invalid motion input byte budget")
    payload={"poses":motion["poses"]}
    if motion.get("secondary_poses") is not None:payload["secondary_poses"]=motion["secondary_poses"]
    if reuse_sources is not None:
        if len(reuse_sources)!=len(motion["poses"]) or any(s is not None and (type(s) is not int or not 0<=s<i) for i,s in enumerate(reuse_sources)):raise ValueError("Invalid reuse source plan")
        payload["reuse_sources"]=reuse_sources
    if reuse_sources is not None or geometry_only:
        for name in ("poses","secondary_poses"):
            if name not in payload:continue
            poses=payload[name]
            if reuse_sources is not None and len(poses)!=len(reuse_sources):raise ValueError("Invalid pose count")
            payload[name]=[None if reuse_sources is not None and reuse_sources[i] is not None else
                           {j:p[j] for j in ("shoulder","elbow","hand")} if geometry_only and p is not None else p
                           for i,p in enumerate(poses)]
    with path.open("w",encoding="utf-8") as f:
        if max_bytes is None:json.dump(payload,f,separators=(",",":"))
        else:
            # JSONEncoder's default ensure_ascii=True makes character count equal
            # to UTF-8 byte count; avoid allocating a second encoded string.
            written=0
            for chunk in json.JSONEncoder(separators=(",",":")).iterencode(payload):
                if written+len(chunk)>max_bytes:raise ValueError("Motion input byte budget exceeded")
                f.write(chunk);written+=len(chunk)
    return path.stat().st_size

def plan_render_geometry(*,frames=4,fps=24,motion=None,reuse_static_frames=False,reuse_repeated_frames=False,max_unique_geometries=None):
    """Validate and estimate unique render work without launching Blender."""
    if type(frames) is not int or not 2<=frames<=24 or type(fps) is not int or not 24<=fps<=60:raise ValueError("Invalid frame count or FPS")
    if type(reuse_static_frames) is not bool or (reuse_static_frames and motion is None):raise ValueError("Static reuse requires explicit motion")
    if type(reuse_repeated_frames) is not bool or (reuse_repeated_frames and not reuse_static_frames):raise ValueError("Repeated reuse requires static reuse")
    if max_unique_geometries is not None and (type(max_unique_geometries) is not int or max_unique_geometries<1):raise ValueError("Invalid unique geometry budget")
    validated=set();sources=[None]*frames
    if motion is not None:
        if not isinstance(motion,dict) or motion.get("schema_version")!=1 or motion.get("fps")!=fps or not isinstance(motion.get("poses"),list) or len(motion["poses"])!=frames:
            raise ValueError("Incompatible motion contract")
        secondary=motion.get("secondary_poses")
        if secondary is not None and (not isinstance(secondary,list) or len(secondary)!=frames):
            raise ValueError("Incompatible secondary arm motion")
        def geometry(pose):
            parts=[]
            for joint in ("shoulder","elbow","hand"):
                v=pose.get(joint) if isinstance(pose,dict) else None
                if not isinstance(v,list) or len(v)!=3 or any(type(x) not in (int,float) or not math.isfinite(x) or abs(x)>4 for x in v):raise ValueError("Invalid motion joint")
                parts.append(tuple(v))
            key=tuple(parts)
            if key not in validated:
                if any(not .05<=math.dist(a,b)<=2 for a,b in zip(key,key[1:])):raise ValueError("Invalid bone length")
                if max_unique_geometries is not None and len(validated)>=max_unique_geometries:raise ValueError("Unique geometry budget exceeded")
                validated.add(key)
            return key
        first={};previous=None
        for index,pose in enumerate(motion["poses"]):
            key=(geometry(pose),geometry(secondary[index]) if secondary is not None else None)
            if reuse_static_frames:
                if reuse_repeated_frames:
                    source=first.setdefault(key,index)
                    if source!=index:sources[index]=source
                elif key==previous:sources[index]=index-1
                previous=key
    return {"frames":frames,"planned_rendered_frames":sources.count(None),"validated_motion_geometries":len(validated),"reuse_sources":sources}


def _publish_verified_mp4(output,output_path):
    """Publish private verified output without replacement or a redundant same-device copy."""
    import errno
    os.chmod(output,0o600)
    with output.open("rb") as source:os.fsync(source.fileno())
    try:
        os.link(output,output_path)
        return "hardlink"
    except OSError as e:
        if e.errno not in (errno.EXDEV,errno.EPERM,errno.EOPNOTSUPP):raise
    with tempfile.NamedTemporaryFile(dir=output_path.parent,delete=False) as f:
        staged=Path(f.name)
        try:
            with output.open("rb") as source:shutil.copyfileobj(source,f)
            f.flush();os.fsync(f.fileno())
        except BaseException:
            f.close();staged.unlink(missing_ok=True);raise
    try:os.link(staged,output_path)
    finally:staged.unlink(missing_ok=True)
    return "staged_copy"


def plan_orbit_camera(*,frames=4,orbit_degrees=45,orbit_frame_offset=0,orbit_total_frames=None,orbit_easing="linear",max_orbit_step_degrees=None):
    """Compute only clip angles and the whole-shot step bound; no Blender launch."""
    if type(frames) is not int or not 2<=frames<=24:raise ValueError("Invalid frame count")
    if type(orbit_degrees) not in (int,float) or not math.isfinite(orbit_degrees) or not 1<=abs(orbit_degrees)<=180:raise ValueError("Invalid orbit sweep")
    if type(orbit_frame_offset) is not int or orbit_frame_offset<0 or (orbit_total_frames is not None and (type(orbit_total_frames) is not int or not 2<=orbit_total_frames<=100000)):raise ValueError("Invalid orbit frame window")
    total=frames if orbit_total_frames is None else orbit_total_frames
    if orbit_frame_offset+frames>total:raise ValueError("Invalid orbit frame window")
    if orbit_easing not in ("linear","smooth"):raise ValueError("Invalid orbit easing")
    if max_orbit_step_degrees is not None and (type(max_orbit_step_degrees) not in (int,float) or not math.isfinite(max_orbit_step_degrees) or not 0<max_orbit_step_degrees<=180):raise ValueError("Invalid orbit step budget")
    bound=abs(orbit_degrees)*(1.5 if orbit_easing=="smooth" else 1)/(total-1)
    if max_orbit_step_degrees is not None and bound>max_orbit_step_degrees:raise ValueError("Orbit step budget exceeded")
    def angle(i):
        if orbit_easing=="linear":return -70+orbit_degrees*i/(total-1)
        t=i/(total-1)
        return -70+orbit_degrees*t*t*(3-2*t)
    angles=[angle(i) for i in range(orbit_frame_offset,orbit_frame_offset+frames)]
    # Smoothstep maximum interval is nearest the midpoint; at most two angles.
    mid=(total-2)//2
    return {"angles":angles,"total_frames":total,"step_bound_degrees":bound,"peak_step_degrees":abs(angle(mid+1)-angle(mid))}


def plan_preview_resources(*,frames=4,resolution=(96,96),png_cache_frames=2,max_png_cache_bytes=None,max_raw_rgb_bytes=None,samples=2,max_pixel_samples=None):
    """Estimate raw RGB workload and bound the decoded-frame LRU, not peak RAM."""
    if type(frames) is not int or not 2<=frames<=24:raise ValueError("Invalid frame count")
    if not isinstance(resolution,(tuple,list)) or len(resolution)!=2 or any(type(v) is not int or not 64<=v<=1920 or v%2 for v in resolution) or resolution[0]*resolution[1]>1920*1080:raise ValueError("Resolution must be even dimensions in 64..1920, at most 2073600 pixels")
    # Preserve the bounded default preview; HD must opt in with both workload budgets.
    if max(resolution)>512 and (max_raw_rgb_bytes is None or max_pixel_samples is None):
        raise ValueError("High-resolution preview requires raw RGB and pixel sample budgets")
    if type(png_cache_frames) is not int or not 1<=png_cache_frames<=8:raise ValueError("Invalid PNG cache size")
    if type(samples) is not int or not 1<=samples<=32:raise ValueError("Invalid render sample count")
    per=resolution[0]*resolution[1]*3;total=per*frames
    pixel_samples=resolution[0]*resolution[1]*frames*samples
    if max_pixel_samples is not None:
        if type(max_pixel_samples) is not int or max_pixel_samples<1:raise ValueError("Invalid pixel sample budget")
        if pixel_samples>max_pixel_samples:raise ValueError("Pixel sample budget exceeded")
    if max_png_cache_bytes is not None:
        if type(max_png_cache_bytes) is not int or max_png_cache_bytes<per:raise ValueError("Invalid decoded PNG cache byte budget")
        png_cache_frames=min(png_cache_frames,max_png_cache_bytes//per)
    if max_raw_rgb_bytes is not None:
        if type(max_raw_rgb_bytes) is not int or max_raw_rgb_bytes<1:raise ValueError("Invalid raw RGB budget")
        if total>max_raw_rgb_bytes:raise ValueError("Raw RGB workload budget exceeded")
    return {"raw_rgb_frame_bytes":per,"raw_rgb_total_bytes":total,"png_cache_frames":png_cache_frames,"png_cache_capacity_bytes":per*png_cache_frames,"pixel_samples":pixel_samples}


def _validate_render_appearance(*,lighting="neutral",surface_style="default",edge_bevel=0.,light_energy_scale=1.,light_size_scale=1.):
    if lighting not in ("neutral","dramatic","studio","moonlight"):raise ValueError("Invalid camera or lighting preset")
    if type(light_size_scale) not in (int,float) or not math.isfinite(light_size_scale) or not .5<=light_size_scale<=2:raise ValueError("Invalid light size scale")
    if type(light_energy_scale) not in (int,float) or not math.isfinite(light_energy_scale) or not .5<=light_energy_scale<=1.5:raise ValueError("Invalid light energy scale")
    if type(edge_bevel) not in (int,float) or not math.isfinite(edge_bevel) or not 0<=edge_bevel<=.1:raise ValueError("Invalid edge bevel")
    if surface_style not in ("default","metallic","matte_ceramic"):raise ValueError("Invalid surface style")


def render_blender_motion_smoke(*,frames=4,fps=24,timeout=90,encode=False,motion=None,output_path=None,resolution=(96,96),samples=2,camera="wide",lighting="neutral",persistent_data=False,png_compression=15,reuse_static_frames=False,reuse_repeated_frames=False,min_motion_change=.001,max_rendered_frames=None,denoise=False,denoise_edge_threshold=None,crf=None,encode_preset=None,noise_threshold=None,max_bounces=None,max_output_bytes=None,max_motion_input_bytes=None,max_unique_geometries=None,max_unique_png_bytes=None,render_threads=2,encode_threads=2,png_cache_frames=2,max_png_cache_bytes=None,orbit_degrees=45,orbit_frame_offset=0,orbit_total_frames=None,orbit_easing="linear",max_orbit_step_degrees=None,max_raw_rgb_bytes=None,max_pixel_samples=None,max_rendered_pixel_samples=None,surface_style="default",edge_bevel=0.,bilateral_sigma=None,bilateral_stripe_rows=64,camera_scale=1.0,postprocess_png_compression=None,camera_shift=(0.,0.),exposure_ev=0.,light_energy_scale=1.,light_size_scale=1.):
    """Bounded CPU animation test of an original asset, not full-quality output."""
    if type(frames) is not int or not 2<=frames<=24 or type(fps) is not int or not 24<=fps<=60:
        raise ValueError("Invalid frame count or FPS")
    if type(timeout) is not int or not 1<=timeout<=120:raise ValueError("Invalid timeout")
    resources=plan_preview_resources(frames=frames,resolution=resolution,png_cache_frames=png_cache_frames,max_png_cache_bytes=max_png_cache_bytes,max_raw_rgb_bytes=max_raw_rgb_bytes,samples=samples,max_pixel_samples=max_pixel_samples)
    png_cache_frames=resources["png_cache_frames"]
    if any(type(t) is not int or not 1<=t<=8 for t in (render_threads,encode_threads)):raise ValueError("Invalid thread count")
    if max_motion_input_bytes is not None and (type(max_motion_input_bytes) is not int or max_motion_input_bytes<1):raise ValueError("Invalid motion input byte budget")
    if max_unique_png_bytes is not None and (type(max_unique_png_bytes) is not int or max_unique_png_bytes<1):raise ValueError("Invalid PNG byte budget")
    if max_output_bytes is not None and (not encode or type(max_output_bytes) is not int or max_output_bytes<1):raise ValueError("Invalid output byte budget")
    if max_bounces is not None and (type(max_bounces) is not int or not 1<=max_bounces<=12):raise ValueError("Invalid light bounce limit")
    if noise_threshold is not None and (type(noise_threshold) not in (int,float) or not math.isfinite(noise_threshold) or not 0<noise_threshold<=1):raise ValueError("Invalid adaptive noise threshold")
    if type(reuse_static_frames) is not bool or (reuse_static_frames and motion is None):raise ValueError("Static reuse requires explicit motion")
    if type(reuse_repeated_frames) is not bool or (reuse_repeated_frames and not reuse_static_frames):raise ValueError("Repeated reuse requires static reuse")
    if type(min_motion_change) not in (int,float) or not math.isfinite(min_motion_change) or not 0<=min_motion_change<1:raise ValueError("Invalid motion change threshold")
    if type(png_compression) is not int or not 0<=png_compression<=100:raise ValueError("Invalid PNG compression")
    if type(persistent_data) is not bool:raise ValueError("Invalid persistent data setting")
    if encode_preset is not None and (not encode or encode_preset not in ("ultrafast","superfast","veryfast","faster","fast","medium","slow")):raise ValueError("Invalid encoding preset")
    if crf is not None and (not encode or type(crf) is not int or not 0<=crf<=51):raise ValueError("Invalid encoding CRF")
    if type(denoise) is not bool:raise ValueError("Invalid denoise setting")
    if type(bilateral_stripe_rows) is not int or not 1<=bilateral_stripe_rows<=256 or (bilateral_stripe_rows!=64 and bilateral_sigma is None):raise ValueError("Invalid bilateral stripe size")
    if bilateral_sigma is not None and (type(bilateral_sigma) not in (int,float) or not math.isfinite(bilateral_sigma) or not 1<=bilateral_sigma<=80 or denoise):raise ValueError("Invalid bilateral denoise setting")
    if postprocess_png_compression is not None and (type(postprocess_png_compression) is not int or not 0<=postprocess_png_compression<=9 or (not denoise and bilateral_sigma is None)):raise ValueError("Invalid postprocess PNG compression")
    if denoise_edge_threshold is not None and (not denoise or type(denoise_edge_threshold) is not int or not 0<=denoise_edge_threshold<=255):raise ValueError("Invalid denoise edge threshold")
    if camera not in ("wide","medium","close","tracking","low_angle","duel_tracking","high_angle","side_profile","orbit"):
        raise ValueError("Invalid camera or lighting preset")
    _validate_render_appearance(lighting=lighting,surface_style=surface_style,edge_bevel=edge_bevel,light_energy_scale=light_energy_scale,light_size_scale=light_size_scale)
    if type(exposure_ev) not in (int,float) or not math.isfinite(exposure_ev) or abs(exposure_ev)>2:raise ValueError("Invalid exposure EV")
    if not isinstance(camera_shift,(tuple,list)) or len(camera_shift)!=2 or any(type(v) not in (int,float) or not math.isfinite(v) or abs(v)>.15 for v in camera_shift):raise ValueError("Invalid camera shift")
    if type(camera_scale) not in (int,float) or not math.isfinite(camera_scale) or not .75<=camera_scale<=1.5:raise ValueError("Invalid camera scale")
    if camera in ("tracking","duel_tracking") and motion is None:raise ValueError("Tracking requires joint motion")
    if camera=="duel_tracking" and (not isinstance(motion,dict) or motion.get("secondary_poses") is None):raise ValueError("Duel tracking requires secondary motion")
    if type(orbit_degrees) not in (int,float) or not math.isfinite(orbit_degrees) or not 1<=abs(orbit_degrees)<=180 or (camera!="orbit" and orbit_degrees!=45):raise ValueError("Invalid orbit sweep")
    if type(orbit_frame_offset) is not int or orbit_frame_offset<0 or (orbit_total_frames is not None and (type(orbit_total_frames) is not int or not 2<=orbit_total_frames<=100000)):raise ValueError("Invalid orbit frame window")
    if orbit_easing not in ("linear","smooth") or (camera!="orbit" and orbit_easing!="linear"):raise ValueError("Invalid orbit easing")
    if camera!="orbit" and (orbit_frame_offset or orbit_total_frames is not None):raise ValueError("Orbit frame window requires orbit camera")
    orbit_total=frames if orbit_total_frames is None else orbit_total_frames
    if orbit_frame_offset+frames>orbit_total:raise ValueError("Invalid orbit frame window")
    if max_orbit_step_degrees is not None and (camera!="orbit" or type(max_orbit_step_degrees) not in (int,float) or not math.isfinite(max_orbit_step_degrees) or not 0<max_orbit_step_degrees<=180):raise ValueError("Invalid orbit step budget")
    orbit_plan=plan_orbit_camera(frames=frames,orbit_degrees=orbit_degrees,orbit_frame_offset=orbit_frame_offset,orbit_total_frames=orbit_total,orbit_easing=orbit_easing,max_orbit_step_degrees=max_orbit_step_degrees) if camera=="orbit" else None
    if camera=="orbit" and reuse_static_frames:raise ValueError("Orbit camera requires rendering each frame")
    width,height=resolution
    if output_path is not None and not encode:raise ValueError("Output path requires encoding")
    if output_path is not None:
        output_path=Path(output_path)
        if output_path.suffix.lower()!=".mp4":raise ValueError("MP4 output required")
        if output_path.exists() or output_path.is_symlink():raise FileExistsError(output_path)
    if max_rendered_pixel_samples is not None and (type(max_rendered_pixel_samples) is not int or max_rendered_pixel_samples<1):raise ValueError("Invalid rendered pixel sample budget")
    plan=plan_render_geometry(frames=frames,fps=fps,motion=motion,reuse_static_frames=reuse_static_frames,reuse_repeated_frames=reuse_repeated_frames,max_unique_geometries=max_unique_geometries)
    planned_pixel_samples=width*height*samples*plan["planned_rendered_frames"]
    if max_rendered_pixel_samples is not None and planned_pixel_samples>max_rendered_pixel_samples:raise ValueError("Rendered pixel sample budget exceeded")
    if max_rendered_frames is not None:
        if type(max_rendered_frames) is not int or not 1<=max_rendered_frames<=frames:raise ValueError("Invalid rendered frame limit")
        if plan["planned_rendered_frames"]>max_rendered_frames:raise ValueError("Rendered frame limit exceeded")
    exe=shutil.which("blender")
    if not exe:return {"status":"unavailable","reason":"blender_not_found"}
    if type(encode) is not bool:raise ValueError("Invalid encode flag")
    if encode and not all(shutil.which(x) for x in ("ffmpeg","ffprobe")):return {"status":"unavailable","reason":"ffmpeg_or_ffprobe_not_found"}
    tail = """
scene.cycles.seed=17
scene.cycles.use_animated_seed=False
scene.render.fps=FPS
arm=bpy.data.objects["Arm.001"]
# Rotate the whole arm around a shoulder pivot; retain its dimensions.
joint=Vector((.61,0,1.65))
rest=arm.location-joint
from mathutils import Matrix
for index in range(FRAMES):
    angle=math.radians(75*index/(FRAMES-1))
    arm.rotation_euler.x=angle
    arm.location=joint+Matrix.Rotation(angle,3,"X")@rest
    scene.frame_set(index+1)
    scene.render.filepath=output+("/frame_%03d.png"%index)
    bpy.ops.render.render(write_still=True)
""".replace("FPS",str(fps)).replace("FRAMES",str(frames))
    if motion is not None:
        tail=r"""
import json,shutil,os
contract=json.load(open(output+"/poses.json",encoding="utf8"))
poses=contract["poses"]
secondary=contract.get("secondary_poses")
scene.cycles.seed=17
scene.cycles.use_animated_seed=False
scene.render.fps=FPS
arm=bpy.data.objects["Arm.001"]
fore=box("Forearm",(0,0,0),(.22,.24,.4),blue)
if secondary is not None:
    left=bpy.data.objects["Arm"]
    left_fore=box("Left Forearm",(0,0,0),(.22,.24,.4),blue)
def segment(obj,a,b):
    a,b=Vector(a),Vector(b)
    obj.location=(a+b)/2
    obj.scale.z=(b-a).length
    obj.rotation_euler=(b-a).to_track_quat("Z","Y").to_euler()
renders=0
sources=contract.get("reuse_sources") or [None]*len(poses)
for index,pose in enumerate(poses):
    source_index=sources[index]
    if source_index is not None:
        source=output+("/frame_%03d.png"%source_index);dest=output+("/frame_%03d.png"%index)
        try:os.link(source,dest)
        except OSError:shutil.copyfile(source,dest)
        continue
    scene.frame_set(index+1)
    segment(arm,pose["shoulder"],pose["elbow"])
    segment(fore,pose["elbow"],pose["hand"])
    if secondary is not None:
        other=secondary[index]
        segment(left,other["shoulder"],other["elbow"])
        segment(left_fore,other["elbow"],other["hand"])
    scene.render.filepath=output+("/frame_%03d.png"%index)
    bpy.ops.render.render(write_still=True)
    renders+=1
with open(output+"/render_stats.json","w") as f:json.dump({"renders":renders},f)
""".replace("FPS",str(fps))
    preset=r"""
camera=CAMERA
lighting=LIGHTING
surface_style=SURFACE_STYLE
if surface_style!="default":
    for mat in (blue,gold):
        shader=mat.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Metallic"].default_value=.8 if surface_style=="metallic" else 0.
        shader.inputs["Roughness"].default_value=.32 if surface_style=="metallic" else .72
if camera in ("medium","close"):
    cam.data.ortho_scale=2.8 if camera=="medium" else 2.2
    focus=Vector((.15,0,1.35 if camera=="medium" else 1.55))
    cam.rotation_euler=(focus-cam.location).to_track_quat("-Z","Y").to_euler()
if camera=="low_angle":
    cam.location=(3.2,-5.8,.62)
    cam.data.ortho_scale=3.25
    cam.rotation_euler=(Vector((0,0,1.05))-cam.location).to_track_quat("-Z","Y").to_euler()
if camera=="side_profile":
    cam.location=(6,0,2.1)
    cam.data.ortho_scale=3.5
    cam.rotation_euler=(Vector((0,0,1.15))-cam.location).to_track_quat("-Z","Y").to_euler()
if camera=="high_angle":
    cam.location=(3.2,-4.2,6.4)
    cam.data.ortho_scale=3.65
    cam.rotation_euler=(Vector((0,0,1.05))-cam.location).to_track_quat("-Z","Y").to_euler()
if lighting=="studio":
    key=bpy.context.object
    key.data.energy=680;key.data.size=4.5
    key.data.color=(1,.92,.82)
    for loc,power,color,size in (((-3,-2,3),280,(.78,.89,1),4),((0,3,4),420,(.82,.93,1),3)):
        bpy.ops.object.light_add(type="AREA",location=loc)
        light=bpy.context.object;light.data.energy=power;light.data.color=color;light.data.size=size
        light.rotation_euler=(Vector((0,0,1.3))-light.location).to_track_quat("-Z","Y").to_euler()
if lighting=="moonlight":
    scene.world.color=(.045,.065,.12)
    key=bpy.context.object
    key.data.energy=500;key.data.size=3;key.data.color=(.5,.68,1)
    bpy.ops.object.light_add(type="AREA",location=(-2,2.5,3.5))
    rim=bpy.context.object;rim.data.energy=650;rim.data.color=(.75,.85,1);rim.data.size=2.5
    rim.rotation_euler=(Vector((0,0,1.3))-rim.location).to_track_quat("-Z","Y").to_euler()
if lighting=="dramatic":
    key=bpy.context.object
    key.data.energy=750
    key.data.size=2.5
    key.data.color=(1,.82,.65)
    bpy.ops.object.light_add(type="AREA",location=(-2,2,3))
    rim=bpy.context.object;rim.data.energy=450;rim.data.color=(.4,.65,1);rim.data.size=2
    rim.rotation_euler=(Vector((0,0,1.3))-rim.location).to_track_quat("-Z","Y").to_euler()
""".replace("CAMERA",repr(camera)).replace("LIGHTING",repr(lighting)).replace("SURFACE_STYLE",repr(surface_style))
    if camera=="tracking":
        tail=tail.replace('    segment(arm,pose["shoulder"],pose["elbow"])',
            '    cam.rotation_euler=(Vector(pose["shoulder"])-Vector((.45,0,.45))-cam.location).to_track_quat("-Z","Y").to_euler()\n    segment(arm,pose["shoulder"],pose["elbow"])')
    if camera=="duel_tracking":
        tail=tail.replace('    segment(arm,pose["shoulder"],pose["elbow"])',
            '    focus=(Vector(pose["shoulder"])+Vector(pose["hand"])+Vector(secondary[index]["shoulder"])+Vector(secondary[index]["hand"]))/4\n    cam.rotation_euler=(focus-cam.location).to_track_quat("-Z","Y").to_euler()\n    segment(arm,pose["shoulder"],pose["elbow"])')
    if camera=="orbit":
        angles=orbit_plan["angles"]
        # Precompute once in the host; generated Blender script and report share the same angles.
        orbit="""    angle=math.radians(orbit_angles[index])
    cam.location=(7.2*math.cos(angle),7.2*math.sin(angle),3.3)
    cam.rotation_euler=(Vector((0,0,1.15))-cam.location).to_track_quat("-Z","Y").to_euler()"""
        tail=f"orbit_angles={angles!r}\n"+tail.replace("    scene.frame_set(index+1)","    scene.frame_set(index+1)\n"+orbit)
    adaptive="" if noise_threshold is None else f"\nscene.cycles.use_adaptive_sampling=True\nscene.cycles.adaptive_threshold={noise_threshold!r}\n"
    if max_bounces is not None:adaptive+=f"\nscene.cycles.max_bounces={max_bounces}\n"
    if camera_scale!=1:preset+=f"\ncam.data.ortho_scale *= {float(camera_scale)!r}\n"
    if any(camera_shift):preset+=f"\ncam.data.shift_x={float(camera_shift[0])!r}\ncam.data.shift_y={float(camera_shift[1])!r}\n"
    if exposure_ev:preset+=f"\nscene.view_settings.exposure={float(exposure_ev)!r}\n"
    if light_energy_scale!=1:preset+=f"\nfor light in bpy.data.lights:\n    light.energy *= {float(light_energy_scale)!r}\n"
    if light_size_scale!=1:preset+=f"\nfor light in bpy.data.lights:\n    if light.type=='AREA':\n        light.size *= {float(light_size_scale)!r}\n        if light.shape in ('RECTANGLE','ELLIPSE'):\n            light.size_y *= {float(light_size_scale)!r}\n"
    script_text=_SCENE.rsplit("bpy.ops.render.render(write_still=True)",1)[0]+f"\nscene.render.resolution_x={width}\nscene.render.resolution_y={height}\nscene.cycles.samples={samples}\nscene.render.use_persistent_data={persistent_data}\nscene.render.image_settings.compression={png_compression}\n"+adaptive+preset+tail
    if edge_bevel:
        # Modify the shared box factory before any robot mesh (including animated limbs) is made.
        # Width is in unit-cube local coordinates; the floor remains unchanged.
        script_text=script_text.replace("    return o\nbox(",f"""    if name!="Ground":
        bevel=o.modifiers.new("Rounded armor edges","BEVEL")
        bevel.width={float(edge_bevel)!r}
        bevel.segments=2
    return o
box(""",1)
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);script=root/"motion.py";script.write_text(script_text,encoding="utf-8")
        input_bytes=_write_motion_input(root/"poses.json",motion,reuse_sources=plan["reuse_sources"] if reuse_static_frames else None,geometry_only=True,max_bytes=max_motion_input_bytes) if motion is not None else 0
        subprocess.run([exe,"-b","-t",str(render_threads),"--factory-startup","--python-exit-code","1","--python",str(script),"--",str(root)],
                       capture_output=True,timeout=timeout,check=True)
        renders=json.loads((root/"render_stats.json").read_text())["renders"] if motion is not None else frames
        if type(renders) is not int or not 1<=renders<=frames:raise ValueError("Invalid render count")
        denoised_frames=_median_denoise_frames(root,frames,denoise_edge_threshold,compress_level=postprocess_png_compression) if denoise else 0
        if bilateral_sigma is not None:denoised_frames=_filter_unique_pngs(root,frames,lambda im:_bilateral_denoise_image(im,bilateral_sigma,stripe_rows=bilateral_stripe_rows),compress_level=postprocess_png_compression)
        stats={}
        changes,sizes,unique,decoded=_inspect_motion_pngs(root,frames,(width,height),stats=stats,max_unique_png_bytes=max_unique_png_bytes,png_cache_frames=png_cache_frames)
        if not changes or ((max(changes) if motion is not None else min(changes))<=min_motion_change and not (reuse_static_frames and renders==1)):raise ValueError("Motion frames did not change")
        report={"status":"pass","device":"CPU","frames":frames,"fps":fps,"resolution":[width,height],"samples":samples,"camera":camera,"lighting":lighting,"persistent_data":persistent_data,"png_compression":png_compression,"reuse_repeated_frames":reuse_repeated_frames,"rendered_frames":renders,"reused_frames":frames-renders,"arms":2 if motion is not None and motion.get("secondary_poses") is not None else 1,
                "minimum_frame_change":min(changes),"mean_frame_change":sum(changes)/len(changes),"total_bytes":sum(sizes),"unique_png_bytes":sum(unique.values()),"unique_png_files":len(unique),"validated_png_decodes":decoded,"motion_input_bytes":input_bytes,**stats}
        if camera=="orbit":report.update(orbit_degrees=orbit_degrees,orbit_frame_offset=orbit_frame_offset,orbit_total_frames=orbit_total,orbit_easing=orbit_easing,orbit_step_bound_degrees=orbit_plan["step_bound_degrees"],orbit_peak_step_degrees=orbit_plan["peak_step_degrees"],orbit_first_degrees=angles[0],orbit_last_degrees=angles[-1])
        if motion is not None:report["validated_motion_geometries"]=plan["validated_motion_geometries"]
        report["planned_rendered_frames"]=plan["planned_rendered_frames"]
        report["render_threads"]=render_threads
        report.update(resources)
        if light_size_scale!=1:report["light_size_scale"]=float(light_size_scale)
        if light_energy_scale!=1:report["light_energy_scale"]=float(light_energy_scale)
        if exposure_ev:report["exposure_ev"]=float(exposure_ev)
        if any(camera_shift):report["camera_shift"]=[float(v) for v in camera_shift]
        if camera_scale!=1:report["camera_scale"]=float(camera_scale)
        if surface_style!="default":report["surface_style"]=surface_style
        if edge_bevel:report["edge_bevel"]=float(edge_bevel)
        if max_rendered_pixel_samples is not None:report["planned_rendered_pixel_samples"]=planned_pixel_samples
        if renders!=plan["planned_rendered_frames"]:raise ValueError("Render count differs from plan")
        if noise_threshold is not None:report["noise_threshold"]=noise_threshold
        if max_bounces is not None:report["max_bounces"]=max_bounces
        if postprocess_png_compression is not None:report["postprocess_png_compression"]=postprocess_png_compression
        if denoise:report.update(denoise=True,denoise_method="cpu_median_3x3",denoised_unique_frames=denoised_frames)
        if bilateral_sigma is not None:report.update(bilateral_sigma=float(bilateral_sigma),bilateral_stripe_rows=bilateral_stripe_rows,denoise_method="cpu_bilateral_3x3",denoised_unique_frames=denoised_frames)
        if denoise_edge_threshold is not None:report["denoise_edge_threshold"]=denoise_edge_threshold
        if encode:
            output=root/"motion.mp4"
            subprocess.run(["ffmpeg","-nostdin","-v","error","-threads",str(encode_threads),"-framerate",str(fps),
                "-i",str(root/"frame_%03d.png"),"-c:v","libx264","-threads",str(encode_threads),"-pix_fmt","yuv420p",
                *(["-crf",str(crf)] if crf is not None else []),*(["-preset",encode_preset] if encode_preset is not None else []),"-movflags","+faststart",str(output)],check=True,capture_output=True,timeout=timeout)
            if max_output_bytes is not None and output.stat().st_size>max_output_bytes:raise ValueError("Output byte budget exceeded")
            probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-count_frames","-select_streams","v:0",
                "-show_entries","stream=codec_name,width,height,avg_frame_rate,nb_read_frames,pix_fmt","-of","json",str(output)],timeout=timeout))
            stream=probe["streams"][0]
            if (stream["codec_name"],stream["width"],stream["height"],int(stream["nb_read_frames"]),Fraction(stream["avg_frame_rate"]),stream["pix_fmt"])!=("h264",width,height,frames,Fraction(fps),"yuv420p"):
                raise ValueError("Unexpected encoded motion stream")
            report["encoded"]={"codec":"h264","frames":frames,"fps":fps,"bytes":output.stat().st_size,"duration_seconds":frames/fps,"threads":encode_threads}
            if crf is not None:report["encoded"]["crf"]=crf
            if encode_preset is not None:report["encoded"]["preset"]=encode_preset
            if output_path is not None:
                report["encoded"]["publication"]=_publish_verified_mp4(output,output_path)
        return report


def recommend_motion_preview_samples(*,frames,fps,motion,resolution=(96,96),target_samples=8,min_samples=1,max_rendered_pixel_samples,reuse_static_frames=False,reuse_repeated_frames=False):
    """Select a bounded sample count using actual exact-geometry render work.

    It is a workload planner, not an assurance of perceptual quality. Never
    silently reduce below min_samples or approximate/reuse distinct geometry.
    """
    if any(type(v) is not int for v in (target_samples,min_samples,max_rendered_pixel_samples)) or not 1<=min_samples<=target_samples<=32 or max_rendered_pixel_samples<1:raise ValueError("Invalid sample recommendation budget")
    if not isinstance(resolution,(tuple,list)) or len(resolution)!=2 or any(type(v) is not int or not 64<=v<=1920 or v%2 for v in resolution) or resolution[0]*resolution[1]>1920*1080:raise ValueError("Invalid resolution")
    geometry=plan_render_geometry(frames=frames,fps=fps,motion=motion,reuse_static_frames=reuse_static_frames,reuse_repeated_frames=reuse_repeated_frames)
    pixels=resolution[0]*resolution[1];per_sample=pixels*geometry["planned_rendered_frames"]
    selected=min(target_samples,max_rendered_pixel_samples//per_sample)
    if selected<min_samples:raise ValueError("Minimum render samples exceed budget")
    return {"samples":selected,"target_samples":target_samples,"planned_rendered_frames":geometry["planned_rendered_frames"],"planned_pixel_samples":selected*per_sample,"target_pixel_samples":target_samples*per_sample,"budget_pixel_samples":max_rendered_pixel_samples,"output_pixel_samples":frames*pixels*selected}


def recommend_motion_batch_samples(clips,*,resolution=(96,96),target_samples=8,min_samples=1,max_rendered_pixel_samples,reuse_static_frames=False,reuse_repeated_frames=False,prioritize_clips=False,include_job_options=False):
    """Choose uniform or prioritized sample counts for a bounded batch of distinct render clips.

    Caller lists each distinct render job once (including different cameras).
    Exact geometry reuse is counted within jobs only; orbit always renders
    every frame. This bounds planned work, not measured GPU time or quality.
    """
    from itertools import islice
    if type(prioritize_clips) is not bool or type(include_job_options) is not bool:raise ValueError("Invalid clip priority or options mode")
    if any(type(v) is not int for v in (target_samples,min_samples,max_rendered_pixel_samples)) or not 1<=min_samples<=target_samples<=32 or max_rendered_pixel_samples<1:raise ValueError("Invalid batch sample budget")
    if type(reuse_static_frames) is not bool or type(reuse_repeated_frames) is not bool or reuse_repeated_frames and not reuse_static_frames:raise ValueError("Invalid batch reuse setting")
    if not isinstance(resolution,(tuple,list)) or len(resolution)!=2 or any(type(v) is not int or not 64<=v<=1920 or v%2 for v in resolution) or resolution[0]*resolution[1]>1920*1080:raise ValueError("Invalid resolution")
    rows=list(islice(clips,33))
    if not 1<=len(rows)<=32:raise ValueError("Invalid batch clip count")
    rendered=[];output=0;outputs=[];priorities=[];orbit_options=[];appearance_options=[]
    for clip in rows:
        if not isinstance(clip,dict) or not isinstance(clip.get("motion"),dict):raise ValueError("Invalid render clip")
        m=clip["motion"];camera=clip.get("camera","wide")
        if camera not in ("wide","medium","close","tracking","low_angle","duel_tracking","high_angle","side_profile","orbit") or not isinstance(m.get("poses"),list):raise ValueError("Invalid render clip")
        if camera=="duel_tracking" and m.get("secondary_poses") is None:raise ValueError("Duel tracking requires secondary motion")
        n=len(m["poses"]);static=reuse_static_frames and camera!="orbit"
        keys=("orbit_degrees","orbit_frame_offset","orbit_total_frames","orbit_easing","max_orbit_step_degrees")
        orbit={k:clip[k] for k in keys if k in clip}
        if orbit and camera!="orbit":raise ValueError("Orbit settings require orbit camera")
        if camera=="orbit":plan_orbit_camera(frames=n,**orbit)
        orbit_options.append(orbit)
        appearance={k:clip[k] for k in ("lighting","surface_style","edge_bevel","light_energy_scale","light_size_scale") if k in clip}
        _validate_render_appearance(**appearance);appearance_options.append(appearance)
        p=plan_render_geometry(frames=n,fps=m.get("fps"),motion=m,reuse_static_frames=static,reuse_repeated_frames=reuse_repeated_frames and static)
        rendered.append(p["planned_rendered_frames"]);output+=n;outputs.append(n)
        if prioritize_clips:
            priority=clip.get("priority",0)
            if type(priority) is not int or not 0<=priority<=100:raise ValueError("Invalid clip priority")
            priorities.append(priority)
    pixels=resolution[0]*resolution[1];work=sum(rendered)*pixels
    selected=min(target_samples,max_rendered_pixel_samples//work)
    if selected<min_samples:raise ValueError("Minimum batch samples exceed budget")
    result={"samples":selected,"target_samples":target_samples,"jobs":len(rows),"planned_rendered_frames":sum(rendered),"job_rendered_frames":rendered,"planned_pixel_samples":work*selected,"target_pixel_samples":work*target_samples,"output_pixel_samples":output*pixels*selected,"budget_pixel_samples":max_rendered_pixel_samples}
    counts=[selected]*len(rows)
    if prioritize_clips:
        # Uniform floor preserves the baseline; spend only leftover capacity,
        # highest priority first and in input order for ties.
        remaining=max_rendered_pixel_samples-work*selected
        for i in sorted(range(len(rows)),key=lambda i:(-priorities[i],i)):
            cost=rendered[i]*pixels
            extra=min(target_samples-selected,remaining//cost)
            counts[i]+=extra;remaining-=extra*cost
        result.update(job_samples=counts,planned_pixel_samples=max_rendered_pixel_samples-remaining,
                      output_pixel_samples=sum(n*s*pixels for n,s in zip(outputs,counts)),
                      remaining_pixel_samples=remaining)
    if include_job_options:
        # Caller passes each original motion separately. These are renderer
        # kwargs, not a claim that GPU work has already been executed.
        result["job_options"]=[]
        for clip,n,draws,samples,orbit,appearance in zip(rows,outputs,rendered,counts,orbit_options,appearance_options):
            camera=clip.get("camera","wide");static=reuse_static_frames and camera!="orbit"
            result["job_options"].append({"frames":n,"fps":clip["motion"]["fps"],
                "resolution":list(resolution),"camera":camera,"samples":samples,
                "reuse_static_frames":static,"reuse_repeated_frames":reuse_repeated_frames and static,
                "max_rendered_frames":draws,"max_rendered_pixel_samples":draws*pixels*samples,**orbit,**appearance})
    return result

