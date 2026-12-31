"""Reusable verified render artifact cache; trusted cache directory required."""
import json,os,tempfile,math
from pathlib import Path
from .stage_artifact import stage_cache_key,build_stage_cache_manifest,verify_stage_artifact

def _validate_output_budget(limit):
    if limit is not None and (type(limit) is not int or limit<1):raise ValueError("Invalid output byte budget")

def _check_output_budget(path,limit):
    if limit is not None and path.is_file() and not path.is_symlink() and path.stat().st_size>limit:raise ValueError("Output byte budget exceeded")

def materialize_render_job(cache_root,version,inputs,renderer,*,cache_only=False,max_output_bytes=None):
    """Call renderer(output_path) on a miss; verify and reuse exact bytes on hit.

    A complete directory is published only after rendering and fingerprinting.
    Invalid cached content is rejected, never overwritten or silently reused.
    Concurrent publishers can reuse the winner; caller owns trusted cache root.
    """
    if type(cache_only) is not bool:raise ValueError("Invalid cache-only policy")
    _validate_output_budget(max_output_bytes)
    root=Path(cache_root)
    if not cache_only:root.mkdir(parents=True,exist_ok=True)
    key=stage_cache_key("render",version,inputs)
    return _materialize_keyed(root,key,version,inputs,renderer,cache_only=cache_only,max_output_bytes=max_output_bytes)

def _materialize_keyed(root,key,version,inputs,renderer,*,cache_only,max_output_bytes):
    dest=root/key
    def read():
        if dest.is_symlink() or not dest.is_dir():raise ValueError("Invalid cache directory")
        manifest_path=dest/"manifest.json";artifact=dest/"clip.mp4"
        if manifest_path.is_symlink() or not manifest_path.is_file() or manifest_path.stat().st_size>16384:raise ValueError("Invalid cache manifest")
        _check_output_budget(artifact,max_output_bytes)
        manifest=json.loads(manifest_path.read_text(encoding="utf-8"))
        if not isinstance(manifest,dict) or manifest.get("schema_version")!=1 or manifest.get("cache_key")!=key or not verify_stage_artifact(artifact,manifest.get("artifact")):raise ValueError("Invalid cached render")
        return {"path":artifact,"manifest":manifest,"cache_hit":True}
    if dest.exists() or dest.is_symlink():return read()
    if cache_only:raise FileNotFoundError("Verified render cache entry not found: "+key)
    with tempfile.TemporaryDirectory(dir=root) as d:
        staged=Path(d)/"entry";staged.mkdir()
        artifact=staged/"clip.mp4"
        report=renderer(artifact)
        if not isinstance(report,dict) or report.get("status")!="pass":raise ValueError("Render did not succeed")
        _check_output_budget(artifact,max_output_bytes)
        manifest=build_stage_cache_manifest(artifact,"render",version,inputs)
        if manifest["cache_key"]!=key:raise ValueError("Render inputs changed during rendering")
        (staged/"manifest.json").write_text(json.dumps(manifest),encoding="utf-8")
        try:os.rename(staged,dest)
        except OSError:
            if dest.exists() or dest.is_symlink():return read()
            raise
    return {"path":dest/"clip.mp4","manifest":manifest,"cache_hit":False}

def _validate_scene_job(job,motion):
    """Validate bounds without allocating pose slices."""
    if not isinstance(job,dict) or not isinstance(motion,dict):raise ValueError("Invalid scene job or motion")
    start,end,frames,fps=(job.get(k) for k in ("start_frame","end_frame_exclusive","frames","fps"))
    if any(type(v) is not int for v in (start,end,frames,fps)) or not 0<=start<end or frames!=end-start or not 2<=frames<=24 or not 24<=fps<=60:
        raise ValueError("Invalid render job bounds or FPS")
    packed=motion.get("format")=="packed_pose_v1"
    main=motion.get("pose_rows" if packed else "poses")
    other=motion.get("secondary_rows" if packed else "secondary_poses")
    if motion.get("schema_version")!=1 or motion.get("fps")!=fps or not isinstance(main,list) or end>len(main):raise ValueError("Motion does not cover requested job")
    if other is not None and (not isinstance(other,list) or len(other)!=len(main)):raise ValueError("Invalid secondary motion")
    return start,end,frames,fps

def _orbit_job_settings(job,orbit_degrees,orbit_easing="linear",max_orbit_step_degrees=None):
    """Validate shot-local orbit phase and retain legacy default cache identity."""
    from math import isfinite
    if type(orbit_degrees) not in (int,float) or not isfinite(orbit_degrees) or not 1<=abs(orbit_degrees)<=180:raise ValueError("Invalid orbit sweep")
    if orbit_easing not in ("linear","smooth"):raise ValueError("Invalid orbit easing")
    camera=job.get("camera","wide");phase_fields=("orbit_frame_offset","orbit_total_frames")
    present=[k in job for k in phase_fields]
    if any(present) and (not all(present) or camera!="orbit"):raise ValueError("Invalid orbit frame window")
    if max_orbit_step_degrees is not None and (type(max_orbit_step_degrees) not in (int,float) or not isfinite(max_orbit_step_degrees) or not 0<max_orbit_step_degrees<=180):raise ValueError("Invalid orbit step budget")
    if camera!="orbit":return {}
    settings={}
    if orbit_degrees!=45:settings["orbit_degrees"]=orbit_degrees
    if orbit_easing!="linear":settings["orbit_easing"]=orbit_easing
    total=job["frames"]
    if all(present):
        offset,total=(job[k] for k in phase_fields)
        if type(offset) is not int or type(total) is not int or not 0<=offset or not 2<=total<=100000 or offset+job["frames"]>total:raise ValueError("Invalid orbit frame window")
        if offset or total!=job["frames"]:settings.update(orbit_frame_offset=offset,orbit_total_frames=total)
    if max_orbit_step_degrees is not None:
        if abs(orbit_degrees)*(1.5 if orbit_easing=="smooth" else 1)/(total-1)>max_orbit_step_degrees:raise ValueError("Orbit step budget exceeded")
        settings["max_orbit_step_degrees"]=max_orbit_step_degrees
    return settings

def _prepare_scene_job(job,motion,*,resolution=(96,96),samples=2,lighting="neutral",persistent_data=False,png_compression=15,reuse_static_frames=False,reuse_repeated_frames=False,min_motion_change=.001,max_rendered_frames=None,denoise=False,denoise_edge_threshold=None,crf=None,encode_preset=None,noise_threshold=None,max_bounces=None,render_threads=2,encode_threads=2,png_cache_frames=2,orbit_degrees=45,orbit_easing="linear",max_orbit_step_degrees=None,max_raw_rgb_bytes=None,max_png_cache_bytes=None,max_pixel_samples=None,max_rendered_pixel_samples=None,surface_style="default",edge_bevel=0.,bilateral_sigma=None,bilateral_stripe_rows=64,camera_scale=1.0,postprocess_png_compression=None,camera_shift=(0.,0.),exposure_ev=0.,light_energy_scale=1.,light_size_scale=1.):
    resource_settings={"render_threads":render_threads,"encode_threads":encode_threads,"png_cache_frames":png_cache_frames}
    if any(type(v) is not int or not 1<=v<=8 for v in resource_settings.values()):raise ValueError("Invalid render resource setting")
    start,end,frames,fps=_validate_scene_job(job,motion)
    if type(bilateral_stripe_rows) is not int or not 1<=bilateral_stripe_rows<=256 or (bilateral_stripe_rows!=64 and bilateral_sigma is None):raise ValueError("Invalid bilateral stripe size")
    if bilateral_sigma is not None and (type(bilateral_sigma) not in (int,float) or not math.isfinite(bilateral_sigma) or not 1<=bilateral_sigma<=80 or denoise):raise ValueError("Invalid bilateral denoise setting")
    if postprocess_png_compression is not None and (type(postprocess_png_compression) is not int or not 0<=postprocess_png_compression<=9 or (not denoise and bilateral_sigma is None)):raise ValueError("Invalid postprocess PNG compression")
    if type(light_size_scale) not in (int,float) or not math.isfinite(light_size_scale) or not .5<=light_size_scale<=2:raise ValueError("Invalid light size scale")
    if type(light_energy_scale) not in (int,float) or not math.isfinite(light_energy_scale) or not .5<=light_energy_scale<=1.5:raise ValueError("Invalid light energy scale")
    if type(exposure_ev) not in (int,float) or not math.isfinite(exposure_ev) or abs(exposure_ev)>2:raise ValueError("Invalid exposure EV")
    if not isinstance(camera_shift,(tuple,list)) or len(camera_shift)!=2 or any(type(v) not in (int,float) or not math.isfinite(v) or abs(v)>.15 for v in camera_shift):raise ValueError("Invalid camera shift")
    if type(camera_scale) not in (int,float) or not math.isfinite(camera_scale) or not .75<=camera_scale<=1.5:raise ValueError("Invalid camera scale")
    if type(edge_bevel) not in (int,float) or not math.isfinite(edge_bevel) or not 0<=edge_bevel<=.1:raise ValueError("Invalid edge bevel")
    if surface_style not in ("default","metallic","matte_ceramic"):raise ValueError("Invalid surface style")
    if max_rendered_pixel_samples is not None and (type(max_rendered_pixel_samples) is not int or max_rendered_pixel_samples<1):raise ValueError("Invalid rendered pixel sample budget")
    high_res=isinstance(resolution,(tuple,list)) and len(resolution)==2 and all(type(v) is int for v in resolution) and max(resolution)>512
    guarded=high_res or any(v is not None for v in (max_raw_rgb_bytes,max_png_cache_bytes,max_pixel_samples,max_rendered_pixel_samples))
    if max_rendered_frames is not None and (type(max_rendered_frames) is not int or not 1<=max_rendered_frames<=frames):raise ValueError("Invalid rendered frame limit")
    if guarded:
        from .blender_smoke import plan_preview_resources
        resources=plan_preview_resources(frames=frames,resolution=resolution,png_cache_frames=png_cache_frames,max_raw_rgb_bytes=max_raw_rgb_bytes,max_png_cache_bytes=max_png_cache_bytes,samples=samples,max_pixel_samples=max_pixel_samples)
        resource_settings["png_cache_frames"]=resources["png_cache_frames"]
    if motion.get("format")=="packed_pose_v1":
        from .arm_ik3d import unpack_render_motion_windows
        motion=unpack_render_motion_windows(motion,[(start,end)])
    if type(reuse_repeated_frames) is not bool or (reuse_repeated_frames and not reuse_static_frames):raise ValueError("Repeated reuse requires static reuse")
    from math import isfinite
    if type(min_motion_change) not in (int,float) or not isfinite(min_motion_change) or not 0<=min_motion_change<1:raise ValueError("Invalid motion change threshold")
    sliced={"schema_version":1,"fps":fps,"poses":motion["poses"][start:end]}
    if motion.get("secondary_poses") is not None:sliced["secondary_poses"]=motion["secondary_poses"][start:end]
    settings={"frames":frames,"fps":fps,"motion":sliced,"resolution":list(resolution),"samples":samples,
              "camera":job.get("camera","wide"),"lighting":lighting,"persistent_data":persistent_data,"png_compression":png_compression,"reuse_static_frames":reuse_static_frames}
    settings.update(_orbit_job_settings(job,orbit_degrees,orbit_easing,max_orbit_step_degrees))
    if postprocess_png_compression is not None:settings["postprocess_png_compression"]=postprocess_png_compression
    if light_size_scale!=1:settings["light_size_scale"]=float(light_size_scale)
    if light_energy_scale!=1:settings["light_energy_scale"]=float(light_energy_scale)
    if exposure_ev:settings["exposure_ev"]=float(exposure_ev)
    if any(camera_shift):settings["camera_shift"]=[float(v) for v in camera_shift]
    if camera_scale!=1:settings["camera_scale"]=float(camera_scale)
    if surface_style!="default":settings["surface_style"]=surface_style
    if edge_bevel:settings["edge_bevel"]=float(edge_bevel)
    if max_rendered_pixel_samples is not None or max_rendered_frames is not None:
        from .blender_smoke import plan_render_geometry
        if settings["camera"]=="orbit" and reuse_static_frames:raise ValueError("Orbit camera requires rendering each frame")
        plan=plan_render_geometry(frames=frames,fps=fps,motion=sliced,reuse_static_frames=reuse_static_frames,reuse_repeated_frames=reuse_repeated_frames)
        if max_rendered_frames is not None and plan["planned_rendered_frames"]>max_rendered_frames:raise ValueError("Rendered frame limit exceeded")
        if max_rendered_pixel_samples is not None:
            per_frame=resources["pixel_samples"]//frames
            if plan["planned_rendered_frames"]*per_frame>max_rendered_pixel_samples:raise ValueError("Rendered pixel sample budget exceeded")
            settings["max_rendered_pixel_samples"]=max_rendered_pixel_samples
    if guarded:
        if max_raw_rgb_bytes is not None:settings["max_raw_rgb_bytes"]=max_raw_rgb_bytes
        if max_pixel_samples is not None:settings["max_pixel_samples"]=max_pixel_samples
    if type(denoise) is not bool:raise ValueError("Invalid denoise setting")
    if denoise_edge_threshold is not None and (not denoise or type(denoise_edge_threshold) is not int or not 0<=denoise_edge_threshold<=255):raise ValueError("Invalid denoise edge threshold")
    if max_bounces is not None:
        if type(max_bounces) is not int or not 1<=max_bounces<=12:raise ValueError("Invalid light bounce limit")
        settings["max_bounces"]=max_bounces
    if noise_threshold is not None:
        if type(noise_threshold) not in (int,float) or not isfinite(noise_threshold) or not 0<noise_threshold<=1:raise ValueError("Invalid adaptive noise threshold")
        settings["noise_threshold"]=noise_threshold
    if encode_preset is not None:
        if encode_preset not in ("ultrafast","superfast","veryfast","faster","fast","medium","slow"):raise ValueError("Invalid encoding preset")
        settings["encode_preset"]=encode_preset
    if crf is not None:
        if type(crf) is not int or not 0<=crf<=51:raise ValueError("Invalid encoding CRF")
        settings["crf"]=crf
    if denoise:settings["denoise"]=True
    if bilateral_sigma is not None:settings["bilateral_sigma"]=float(bilateral_sigma)
    if bilateral_stripe_rows!=64:settings["bilateral_stripe_rows"]=bilateral_stripe_rows
    if denoise_edge_threshold is not None:settings["denoise_edge_threshold"]=denoise_edge_threshold
    if reuse_repeated_frames:settings["reuse_repeated_frames"]=True
    if min_motion_change!=.001:settings["min_motion_change"]=min_motion_change
    if max_rendered_frames is not None:settings["max_rendered_frames"]=max_rendered_frames
    # Keep legacy cache identities for default resource settings.
    settings.update({k:v for k,v in resource_settings.items() if v!=2})
    # Nonvisual dialogue/transition metadata is deliberately not rendered here.
    return settings

def _visual_render_inputs(settings):
    """Preflight-only budgets do not alter image bytes; retain visual/effective settings."""
    guards={"max_orbit_step_degrees","max_raw_rgb_bytes","max_pixel_samples","max_rendered_pixel_samples","max_rendered_frames","bilateral_stripe_rows"}
    if not guards.intersection(settings):return settings
    return {k:v for k,v in settings.items() if k not in guards}


def _materialize_prepared(cache_root,version,settings,renderer,*,cache_only=False,max_output_bytes=None,key=None):
    if renderer is None and not cache_only:
        from .blender_smoke import render_blender_motion_smoke
        renderer=render_blender_motion_smoke
    render=lambda p:renderer(**settings,output_path=p,encode=True)
    inputs=_visual_render_inputs(settings)
    if key is None:return materialize_render_job(cache_root,version,inputs,render,cache_only=cache_only,max_output_bytes=max_output_bytes)
    if type(cache_only) is not bool:raise ValueError("Invalid cache-only policy")
    _validate_output_budget(max_output_bytes)
    root=Path(cache_root)
    if not cache_only:root.mkdir(parents=True,exist_ok=True)
    return _materialize_keyed(root,key,version,inputs,render,cache_only=cache_only,max_output_bytes=max_output_bytes)

def materialize_scene_job(cache_root,version,job,motion,*,renderer=None,cache_only=False,max_output_bytes=None,**settings):
    prepared=_prepare_scene_job(job,motion,**settings)
    return _materialize_prepared(cache_root,version,prepared,renderer,cache_only=cache_only,max_output_bytes=max_output_bytes)

def _prepare_batch(jobs,motion,max_jobs,max_total_frames,*,max_total_pixel_samples=None,resolution=(96,96),samples=2,max_raw_rgb_bytes=None,max_pixel_samples=None):
    from itertools import islice
    if type(max_jobs) is not int or not 1<=max_jobs<=32:raise ValueError("Invalid render job limit")
    if max_total_frames is not None and (type(max_total_frames) is not int or max_total_frames<1):raise ValueError("Invalid total frame budget")
    if max_total_pixel_samples is not None:
        if type(max_total_pixel_samples) is not int or max_total_pixel_samples<1:raise ValueError("Invalid total pixel sample budget")
        from .blender_smoke import plan_preview_resources
        # Same validation and units as renderer; count every requested output frame.
        per_frame=plan_preview_resources(frames=2,resolution=resolution,samples=samples,max_raw_rgb_bytes=max_raw_rgb_bytes,max_pixel_samples=max_pixel_samples)["pixel_samples"]//2
        sample_frame_limit=max_total_pixel_samples//per_frame
    else:sample_frame_limit=None
    if isinstance(jobs,dict) and jobs.get("format") in ("packed_scene_jobs_v1","packed_scene_jobs_v2"):
        if not isinstance(jobs.get("jobs"),list) or not 1<=len(jobs["jobs"])<=max_jobs:raise ValueError("Invalid render job batch")
        from .story_scene_contract import unpack_scene_render_plan
        jobs=unpack_scene_render_plan(jobs)
    jobs=list(islice(jobs,max_jobs+1))
    if not 1<=len(jobs)<=max_jobs:raise ValueError("Invalid render job batch")

    packed=isinstance(motion,dict) and motion.get("format")=="packed_pose_v1"
    total=0;windows=[] if packed else None
    for job in jobs:
        first,last,frames,_=_validate_scene_job(job,motion)
        if packed:windows.append((first,last))
        total+=frames
        if max_total_frames is not None and total>max_total_frames:raise ValueError("Total frame budget exceeded")
        if sample_frame_limit is not None and total>sample_frame_limit:raise ValueError("Total pixel sample budget exceeded")
    if packed:
        from .arm_ik3d import unpack_render_motion_windows
        motion=unpack_render_motion_windows(motion,windows)
    return jobs,motion


def _unique_render_work(prepared):
    """Exact cold-cache render work for one visual key, not output-frame cost."""
    from .blender_smoke import plan_render_geometry,plan_preview_resources
    if prepared["camera"]=="orbit" and prepared.get("reuse_static_frames"):raise ValueError("Orbit camera requires rendering each frame")
    resources=plan_preview_resources(frames=prepared["frames"],resolution=prepared["resolution"],samples=prepared["samples"],max_raw_rgb_bytes=prepared.get("max_raw_rgb_bytes"),max_pixel_samples=prepared.get("max_pixel_samples"))
    geom=plan_render_geometry(frames=prepared["frames"],fps=prepared["fps"],motion=prepared["motion"],reuse_static_frames=prepared.get("reuse_static_frames",False),reuse_repeated_frames=prepared.get("reuse_repeated_frames",False))
    n=geom["planned_rendered_frames"]
    return n,n*(resources["pixel_samples"]//prepared["frames"])


def _scene_job_identity(job,settings):
    """Cheap identity within one batch with common motion and render settings."""
    camera=job.get("camera","wide")
    if not isinstance(camera,str):raise ValueError("Invalid job camera")
    orbit=_orbit_job_settings(job,settings.get("orbit_degrees",45),settings.get("orbit_easing","linear"),settings.get("max_orbit_step_degrees"))
    return (job["start_frame"],job["end_frame_exclusive"],job["fps"],camera,tuple(orbit.items()))


def plan_scene_jobs(version,jobs,motion,*,max_jobs=32,max_total_frames=None,max_unique_jobs=None,max_total_pixel_samples=None,include_render_work=False,max_unique_rendered_pixel_samples=None,**settings):
    """Read-only deterministic grouping before rendering; no cache directory or artifact scan."""
    if max_unique_jobs is not None and (type(max_unique_jobs) is not int or max_unique_jobs<1):raise ValueError("Invalid unique job budget")
    jobs,motion=_prepare_batch(jobs,motion,max_jobs,max_total_frames,max_total_pixel_samples=max_total_pixel_samples,resolution=settings.get("resolution",(96,96)),samples=settings.get("samples",2),max_raw_rgb_bytes=settings.get("max_raw_rgb_bytes"),max_pixel_samples=settings.get("max_pixel_samples"))
    if type(include_render_work) is not bool:raise ValueError("Invalid render work reporting flag")
    if max_unique_rendered_pixel_samples is not None and (type(max_unique_rendered_pixel_samples) is not int or max_unique_rendered_pixel_samples<1):raise ValueError("Invalid unique rendered pixel sample budget")
    measure=include_render_work or max_unique_rendered_pixel_samples is not None
    identities={};groups={};keys=[];unique_frames=unique_samples=0
    for i,job in enumerate(jobs):
        identity=_scene_job_identity(job,settings)
        key=identities.get(identity)
        if key is None:
            prepared=_prepare_scene_job(job,motion,**settings)
            key=stage_cache_key("render",version,_visual_render_inputs(prepared))
            identities[identity]=key
            if measure and key not in groups:
                n,work=_unique_render_work(prepared);unique_frames+=n;unique_samples+=work
                if max_unique_rendered_pixel_samples is not None and unique_samples>max_unique_rendered_pixel_samples:raise ValueError("Unique rendered pixel sample budget exceeded")
        keys.append(key);groups.setdefault(key,[]).append(i)
        if max_unique_jobs is not None and len(groups)>max_unique_jobs:raise ValueError("Unique render job budget exceeded")
    result={"jobs":len(jobs),"unique_jobs":len(groups),"job_keys":keys,"groups":[{"key":key,"job_indices":indices} for key,indices in groups.items()]}
    if measure:result.update(unique_rendered_frames=unique_frames,unique_rendered_pixel_samples=unique_samples)
    return result


def iter_materialize_scene_jobs(cache_root,version,jobs,motion,*,max_jobs=32,max_total_frames=None,cache_only=False,max_output_bytes=None,max_total_output_bytes=None,max_cache_misses=None,reuse_verified_jobs=False,max_total_pixel_samples=None,max_unique_rendered_pixel_samples=None,**settings):
    """Bounded sequential batch; each clip can be resumed independently."""
    # Opt-in snapshot: caller must keep verified artifacts immutable during iteration.
    if type(reuse_verified_jobs) is not bool:raise ValueError("Invalid verified job reuse setting")
    _validate_output_budget(max_output_bytes);_validate_output_budget(max_total_output_bytes)
    if max_cache_misses is not None and (type(max_cache_misses) is not int or max_cache_misses<0):raise ValueError("Invalid cache miss budget")
    jobs,motion=_prepare_batch(jobs,motion,max_jobs,max_total_frames,max_total_pixel_samples=max_total_pixel_samples,resolution=settings.get("resolution",(96,96)),samples=settings.get("samples",2),max_raw_rgb_bytes=settings.get("max_raw_rgb_bytes"),max_pixel_samples=settings.get("max_pixel_samples"))
    renderer=settings.pop("renderer",None)
    preflight=None
    if max_unique_rendered_pixel_samples is not None:
        if type(max_unique_rendered_pixel_samples) is not int or max_unique_rendered_pixel_samples<1:raise ValueError("Invalid unique rendered pixel sample budget")
        # Bound cold-cache work before any output. Keep preflight keys and
        # prepared inputs so the materialization loop does not hash twice.
        preflight=[];seen=set();total=0;identities={}
        for job in jobs:
            identity=_scene_job_identity(job,settings)
            pair=identities.get(identity)
            if pair is None:
                prepared=_prepare_scene_job(job,motion,**settings)
                key=stage_cache_key("render",version,_visual_render_inputs(prepared))
                pair=identities[identity]=(prepared,key)
                if key not in seen:
                    _,work=_unique_render_work(prepared);total+=work;seen.add(key)
                    if total>max_unique_rendered_pixel_samples:raise ValueError("Unique rendered pixel sample budget exceeded")
            preflight.append(pair)
    remaining=max_total_output_bytes;misses=0;verified={}
    from copy import deepcopy
    for index,job in enumerate(jobs):
        if remaining is not None and remaining<=0:raise ValueError("Total output byte budget exhausted")
        limit=max_output_bytes
        if remaining is not None:limit=remaining if limit is None else min(limit,remaining)
        exhausted=max_cache_misses is not None and misses>=max_cache_misses
        if preflight is not None:prepared,key=preflight[index]
        else:
            prepared=_prepare_scene_job(job,motion,**settings)
            key=stage_cache_key("render",version,_visual_render_inputs(prepared)) if reuse_verified_jobs else None
        try:
            if reuse_verified_jobs and key in verified:
                result=deepcopy(verified[key]);result["cache_hit"]=True
                if limit is not None and result["manifest"]["artifact"]["bytes"]>limit:raise ValueError("Output byte budget exceeded")
            else:
                result=_materialize_prepared(cache_root,version,prepared,renderer,cache_only=cache_only or exhausted,max_output_bytes=limit,key=key)
                if reuse_verified_jobs:verified[key]=deepcopy(result)
        except FileNotFoundError as e:
            if exhausted and not cache_only:raise ValueError("Cache miss budget exhausted") from e
            raise
        misses+=not result["cache_hit"]
        if remaining is not None:remaining-=result["manifest"]["artifact"]["bytes"]
        yield result

def materialize_scene_jobs(cache_root,version,jobs,motion,*,max_jobs=32,max_total_frames=None,cache_only=False,**settings):
    """Compatibility list wrapper; iterator API permits incremental consumption."""
    return list(iter_materialize_scene_jobs(cache_root,version,jobs,motion,max_jobs=max_jobs,max_total_frames=max_total_frames,cache_only=cache_only,**settings))


def assemble_cached_scene_jobs(results,jobs,output_path,*,max_input_bytes=512*1024*1024,max_output_bytes=512*1024*1024,timeout=120,max_total_frames=768):
    """Stream-copy verified silent H.264 scene clips into a new CFR MP4.

    Trusted cache inputs only. Verify staged bytes, stream format, frame count
    and final cadence; publish atomically without replacing an existing file.
    """
    from itertools import islice
    from fractions import Fraction
    import shutil,subprocess,time
    from .story_scene_contract import summarize_scene_job_timeline
    from .frame_timing import timing_report
    from .blender_smoke import _publish_verified_mp4
    for limit in (max_input_bytes,max_output_bytes):
        if type(limit) is not int or not 1<=limit<=512*1024*1024:raise ValueError("Invalid assembly byte budget")
    if type(timeout) is not int or not 1<=timeout<=120:raise ValueError("Invalid assembly timeout")
    timeline=summarize_scene_job_timeline(jobs,max_total_frames=max_total_frames)
    rows=list(islice(results,timeline["jobs"]+1))
    if len(rows)!=timeline["jobs"]:raise ValueError("Assembly job count mismatch")
    output=Path(output_path)
    if output.suffix.lower()!=".mp4" or not output.parent.is_dir():raise ValueError("Invalid assembly destination")
    if output.exists() or output.is_symlink():raise FileExistsError(output)
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):raise RuntimeError("FFmpeg or ffprobe unavailable")
    deadline=time.monotonic()+timeout
    def remaining():
        t=deadline-time.monotonic()
        if t<=0:raise TimeoutError("Assembly time budget exceeded")
        return t
    def probe(path):
        meta=json.loads(subprocess.check_output(["ffprobe","-v","error","-count_frames","-show_entries","stream=codec_type,codec_name,width,height,pix_fmt,profile,level,time_base,avg_frame_rate,nb_read_frames","-of","json",str(path)],timeout=remaining()))
        streams=meta.get("streams",[])
        if len(streams)!=1 or streams[0].get("codec_type")!="video" or streams[0].get("codec_name")!="h264" or streams[0].get("pix_fmt")!="yuv420p":raise ValueError("Assembly requires silent H.264 yuv420p clips")
        s=streams[0]
        if Fraction(s["avg_frame_rate"])!=timeline["fps"]:raise ValueError("Assembly FPS mismatch")
        return tuple(s.get(k) for k in ("width","height","pix_fmt","profile","level","time_base")),int(s["nb_read_frames"])
    with tempfile.TemporaryDirectory(dir=output.parent) as d:
        root=Path(d);total=0;signature=None;lines=[]
        for index,(entry,n) in enumerate(zip(rows,timeline["job_frames"])):
            if not isinstance(entry,dict) or not isinstance(entry.get("manifest"),dict):raise ValueError("Expected verified render result")
            artifact=entry["manifest"].get("artifact")
            if not isinstance(artifact,dict) or type(artifact.get("bytes")) is not int or not 0<artifact["bytes"]<=max_input_bytes-total:raise ValueError("Assembly input byte budget exceeded")
            source=Path(entry["path"])
            if source.is_symlink() or not source.is_file() or source.stat().st_size!=artifact["bytes"]:raise ValueError("Invalid assembly source")
            clip=root/f"{index:03d}.mp4"
            try:os.link(source,clip)
            except OSError:shutil.copyfile(source,clip)
            if not verify_stage_artifact(clip,artifact,max_bytes=max_input_bytes-total):raise ValueError("Assembly source fingerprint mismatch")
            total+=artifact["bytes"]
            fmt,count=probe(clip)
            if count!=n:raise ValueError("Assembly source frame count mismatch")
            if signature is None:signature=fmt
            elif signature!=fmt:raise ValueError("Assembly stream format mismatch")
            lines.extend((f"file '{clip.name}'",f"duration {n/timeline['fps']:.12f}"))
        listing=root/"clips.txt";listing.write_text("\n".join(lines)+"\n",encoding="ascii")
        staged=root/"joined.mp4"
        subprocess.run(["ffmpeg","-nostdin","-v","error","-f","concat","-safe","1","-i",str(listing),"-map","0:v:0","-c","copy","-movflags","+faststart",str(staged)],timeout=remaining(),check=True,capture_output=True)
        _check_output_budget(staged,max_output_bytes)
        fmt,count=probe(staged)
        if fmt!=signature or count!=timeline["frames"]:raise ValueError("Assembly output format or frame count mismatch")
        # FFprobe stream metadata is insufficient to certify per-frame cadence.
        stamps=subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_frames","-show_entries","frame=best_effort_timestamp_time","-of","csv=p=0",str(staged)],timeout=remaining(),text=True)
        timing=timing_report((float(line.split(",",1)[0]) for line in stamps.splitlines() if line.strip()),expected_fps=timeline["fps"],expected_frames=count,max_frames=max_total_frames)
        if not timing["passed"]:raise ValueError("Assembly output cadence mismatch")
        publication=_publish_verified_mp4(staged,output)
        return {"status":"pass","path":str(output),"frames":count,"fps":timeline["fps"],"resolution":list(fmt[:2]),"input_bytes":total,"output_bytes":output.stat().st_size,"mode":"stream_copy","publication":publication,"timeline":timeline,"timing":timing}


def inspect_scene_cache(cache_root,version,job,motion,*,max_output_bytes=None,**settings):
    """Read-only verified hit/miss check using the same render identity; invalid data raises."""
    _validate_output_budget(max_output_bytes)
    prepared=_prepare_scene_job(job,motion,**settings)
    return _inspect_prepared(cache_root,version,prepared,max_output_bytes=max_output_bytes)

def _inspect_prepared(cache_root,version,prepared,*,max_output_bytes,key=None):
    if key is None:key=stage_cache_key("render",version,_visual_render_inputs(prepared))
    try:
        result=_materialize_keyed(Path(cache_root),key,version,_visual_render_inputs(prepared),None,cache_only=True,max_output_bytes=max_output_bytes)
    except FileNotFoundError:
        return {"cache_hit":False,"cache_key":key}
    return {"cache_hit":True,"cache_key":result["manifest"]["cache_key"],"bytes":result["manifest"]["artifact"]["bytes"]}


def inspect_scene_jobs_cache(cache_root,version,jobs,motion,*,max_jobs=32,max_total_frames=None,max_output_bytes=None,max_cached_bytes=None,max_missing_jobs=None,include_keys=False,max_unique_missing_jobs=None,reuse_verified_keys=False,max_total_pixel_samples=None,**settings):
    """Bounded read-only cache coverage summary; count bytes per requested job.

    Opt-in reuse_verified_keys treats verified hits as a snapshot for this call.
    Default mode re-verifies each request even for repeated keys.
    """
    if type(reuse_verified_keys) is not bool:raise ValueError("Invalid verification reuse setting")
    _validate_output_budget(max_output_bytes);_validate_output_budget(max_cached_bytes)
    if max_missing_jobs is not None and (type(max_missing_jobs) is not int or max_missing_jobs<0):raise ValueError("Invalid missing job budget")
    if type(include_keys) is not bool:raise ValueError("Invalid cache key detail setting")
    if max_unique_missing_jobs is not None and (type(max_unique_missing_jobs) is not int or max_unique_missing_jobs<0):raise ValueError("Invalid unique missing job budget")
    jobs,motion=_prepare_batch(jobs,motion,max_jobs,max_total_frames,max_total_pixel_samples=max_total_pixel_samples,resolution=settings.get("resolution",(96,96)),samples=settings.get("samples",2),max_raw_rgb_bytes=settings.get("max_raw_rgb_bytes"),max_pixel_samples=settings.get("max_pixel_samples"))
    hits=total_bytes=0;missing=[];keys=[];missing_keys=set();verified={}
    for index,job in enumerate(jobs):
        prepared=_prepare_scene_job(job,motion,**settings)
        remaining=None if max_cached_bytes is None else max_cached_bytes-total_bytes
        limit=max_output_bytes
        total_limited=remaining is not None and (limit is None or remaining<limit)
        if total_limited:limit=remaining
        key=stage_cache_key("render",version,_visual_render_inputs(prepared)) if reuse_verified_keys else None
        try:
            if key is not None and key in verified:
                r=verified[key]
                if limit is not None and r["bytes"]>limit:raise ValueError("Output byte budget exceeded")
            else:
                r=_inspect_prepared(cache_root,version,prepared,max_output_bytes=limit,key=key)
                if key is not None and r["cache_hit"]:verified[key]=r
        except ValueError as e:
            if total_limited and str(e)=="Output byte budget exceeded":raise ValueError("Total cached byte budget exceeded") from e
            raise
        if include_keys:keys.append(r["cache_key"])
        if r["cache_hit"]:
            hits+=1;total_bytes+=r["bytes"]
            if max_cached_bytes is not None and total_bytes>max_cached_bytes:raise ValueError("Total cached byte budget exceeded")
        else:
            missing.append(index)
            if include_keys or max_unique_missing_jobs is not None:missing_keys.add(r["cache_key"])
            if max_unique_missing_jobs is not None and len(missing_keys)>max_unique_missing_jobs:raise ValueError("Unique missing job budget exceeded")
            if max_missing_jobs is not None and len(missing)>max_missing_jobs:raise ValueError("Missing job budget exceeded")
    result={"jobs":len(jobs),"hits":hits,"misses":len(missing),"missing_job_indices":missing,"cached_bytes":total_bytes}
    if include_keys:result.update(job_keys=keys,unique_missing_keys=sorted(missing_keys))
    if reuse_verified_keys:result["verified_unique_hits"]=len(verified)
    return result


def mux_verified_scene_audio(video_path,audio_path,output_path,*,frames,fps,max_input_bytes=512*1024*1024,max_output_bytes=512*1024*1024,timeout=120,av_tolerance_ms=25.0):
    """Copy silent H.264 video and encode supplied exact-length PCM WAV to AAC.

    Bounded local trusted inputs only; verifies CFR and container boundaries.
    No video re-encoding, no overwriting, no claim of content-level lip sync.
    """
    import wave,subprocess,time
    from fractions import Fraction
    from .frame_timing import timing_report
    from .av_alignment import av_alignment_report
    from .blender_smoke import _publish_verified_mp4
    if type(frames) is not int or not 2<=frames<=768 or type(fps) is not int or not 24<=fps<=60:raise ValueError("Invalid mux timeline")
    for bound in (max_input_bytes,max_output_bytes):
        if type(bound) is not int or not 1<=bound<=512*1024*1024:raise ValueError("Invalid mux byte budget")
    if type(timeout) is not int or not 1<=timeout<=120:raise ValueError("Invalid mux timeout")
    if type(av_tolerance_ms) not in (int,float) or not math.isfinite(av_tolerance_ms) or av_tolerance_ms<0:raise ValueError("Invalid AV tolerance")
    video,audio,output=map(Path,(video_path,audio_path,output_path))
    if video.suffix.lower()!=".mp4" or audio.suffix.lower()!=".wav" or output.suffix.lower()!=".mp4":raise ValueError("Expected MP4 and WAV")
    if output.exists() or output.is_symlink():raise FileExistsError(output)
    if any(p.is_symlink() or not p.is_file() for p in (video,audio)):raise ValueError("Invalid input path")
    total=video.stat().st_size+audio.stat().st_size
    if total>max_input_bytes:raise ValueError("Mux input byte budget exceeded")
    with wave.open(str(audio),"rb") as w:
        rate,n=w.getframerate(),w.getnframes()
        if w.getcomptype()!="NONE" or w.getsampwidth()!=2 or w.getnchannels() not in (1,2) or not 8000<=rate<=48000:raise ValueError("Expected 16-bit mono/stereo PCM WAV")
        if n!=(frames*rate+fps//2)//fps:raise ValueError("WAV sample count mismatch")
        # Check actual data length with a small bounded read, not just header.
        w.setpos(n-1)
        if len(w.readframes(1))!=w.getnchannels()*2:raise ValueError("Truncated WAV")
    deadline=time.monotonic()+timeout
    def remaining():
        t=deadline-time.monotonic()
        if t<=0:raise TimeoutError("Mux time budget exceeded")
        return t
    def probe(path,with_audio):
        meta=json.loads(subprocess.check_output(["ffprobe","-v","error","-count_frames","-show_entries","stream=codec_type,codec_name,width,height,pix_fmt,avg_frame_rate,nb_read_frames,start_time,duration","-of","json",str(path)],timeout=remaining()))
        streams=meta.get("streams",[])
        if len(streams)!=(2 if with_audio else 1) or streams[0].get("codec_type")!="video":raise ValueError("Invalid mux streams")
        v=streams[0]
        if v.get("codec_name")!="h264" or v.get("pix_fmt")!="yuv420p" or Fraction(v["avg_frame_rate"])!=fps or int(v["nb_read_frames"])!=frames:raise ValueError("Invalid mux video format")
        if with_audio and (streams[1].get("codec_type")!="audio" or streams[1].get("codec_name")!="aac"):raise ValueError("Invalid mux audio")
        stamps=subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_frames","-show_entries","frame=best_effort_timestamp_time","-of","csv=p=0",str(path)],timeout=remaining(),text=True)
        timing=timing_report((float(line.split(",",1)[0]) for line in stamps.splitlines() if line.strip()),expected_fps=fps,expected_frames=frames,max_frames=frames)
        if not timing["passed"]:raise ValueError("Invalid mux cadence")
        return (v["width"],v["height"]),timing,streams
    fmt,_,_=probe(video,False)
    with tempfile.TemporaryDirectory(dir=output.parent) as d:
        staged=Path(d)/"muxed.mp4"
        subprocess.run(["ffmpeg","-nostdin","-v","error","-i",str(video.resolve()),"-i",str(audio.resolve()),"-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-b:a","128k","-movflags","+faststart",str(staged)],check=True,capture_output=True,timeout=remaining())
        _check_output_budget(staged,max_output_bytes)
        result_fmt,timing,streams=probe(staged,True)
        if result_fmt!=fmt:raise ValueError("Mux resolution changed")
        av=av_alignment_report(streams,tolerance_ms=av_tolerance_ms,require_audio=True)
        if not av["passed"]:raise ValueError("Mux AV boundary mismatch")
        publication=_publish_verified_mp4(staged,output)
        return {"status":"pass","path":str(output),"frames":frames,"fps":fps,"resolution":list(fmt),"audio_samples":n,"sample_rate":rate,"mode":"video_stream_copy","av_alignment":av,"timing":timing,"input_bytes":total,"output_bytes":output.stat().st_size,"publication":publication}


def mix_pcm_scene_cues(plan,sources,output_path,*,block_samples=4096,max_input_bytes=64*1024*1024,max_samples=1536000,max_cues=64,max_cached_pcm_bytes=256*1024,channels=1,skip_silent_blocks=True,max_output_bytes=None):
    """Mix supplied local PCM16 cues using bounded blocks and reusable source slices.

    Mono default stays compatible. Stereo accepts mono duplicated at center or
    stereo at native balance; pan attenuates the opposite channel. Explicit
    source_start_sample enables slicing, otherwise source length must match.
    Trusted local audio only; no generated music/effects.
    """
    import wave,struct
    from contextlib import ExitStack
    from .blender_smoke import _publish_verified_mp4
    if type(block_samples) is not int or not 1<=block_samples<=16384 or type(max_samples) is not int or not 1<=max_samples<=1536000 or type(max_cues) is not int or not 1<=max_cues<=64 or type(max_input_bytes) is not int or not 1<=max_input_bytes<=64*1024*1024 or type(max_cached_pcm_bytes) is not int or not 0<=max_cached_pcm_bytes<=4*1024*1024 or type(channels) is not int or channels not in (1,2):raise ValueError("Invalid mix budget")
    if type(skip_silent_blocks) is not bool or (max_output_bytes is not None and (type(max_output_bytes) is not int or max_output_bytes<44)):raise ValueError("Invalid silent block or output byte budget")
    if not isinstance(plan,dict) or not isinstance(sources,dict):raise ValueError("Invalid cue plan or sources")
    rate,total,cues=(plan.get(k) for k in ("sample_rate","total_samples","cues"))
    if type(rate) is not int or not 8000<=rate<=48000 or type(total) is not int or not 1<=total<=max_samples or not isinstance(cues,list) or len(cues)>max_cues:raise ValueError("Invalid mix timeline")
    if max_output_bytes is not None and 44+2*channels*total>max_output_bytes:raise ValueError("Mix output byte budget exceeded")
    output=Path(output_path)
    if output.suffix.lower()!=".wav":raise ValueError("Expected WAV output")
    if output.exists() or output.is_symlink():raise FileExistsError(output)
    rows=[];seen=set();requirements={}
    for c in cues:
        if not isinstance(c,dict):raise ValueError("Invalid cue")
        name,a,b=(c.get(k) for k in ("id","start_sample","end_sample_exclusive"))
        source=c.get("source_id",name);gain=c.get("gain_milli",1000);fi=c.get("fade_in_samples",0);fo=c.get("fade_out_samples",0)
        offset=c.get("source_start_sample",0);pan=c.get("pan_milli",0)
        if not isinstance(name,str) or not name or name in seen or not isinstance(source,str) or source not in sources or type(a) is not int or type(b) is not int or not 0<=a<b<=total or type(c.get("samples")) is not int or c["samples"]!=b-a:raise ValueError("Invalid cue bounds")
        if type(gain) is not int or not 0<=gain<=2000 or any(type(v) is not int or v<0 for v in (fi,fo)) or fi+fo>b-a:raise ValueError("Invalid cue gain or fade")
        if type(offset) is not int or not 0<=offset or offset+b-a>1536000 or type(pan) is not int or not -1000<=pan<=1000 or (channels==1 and pan):raise ValueError("Invalid cue source slice or pan")
        req=requirements.setdefault(source,{"first":offset,"last":offset+b-a,"reads":0,"count":0,"exact":None})
        req["first"]=min(req["first"],offset);req["last"]=max(req["last"],offset+b-a);req["reads"]+=b-a;req["count"]+=1
        if "source_start_sample" not in c:
            if req["exact"] is not None and req["exact"]!=b-a:raise ValueError("Shared source duration mismatch")
            req["exact"]=b-a
        seen.add(name);rows.append((a,b,name,source,gain,fi,fo,offset,pan))
    if set(requirements)!=set(sources):raise ValueError("Unexpected cue source")
    input_bytes=0;paths={}
    for source in requirements:
        p=Path(sources[source])
        if p.suffix.lower()!=".wav" or p.is_symlink() or not p.is_file():raise ValueError("Invalid cue source")
        input_bytes+=p.stat().st_size
        if input_bytes>max_input_bytes:raise ValueError("Mix input byte budget exceeded")
        paths[source]=p
    rows.sort();clipped=peak=processed=read_samples=cached_bytes=0;active=[];cursor=0;silent_blocks=skipped_frames=mixed_blocks=0
    def scaled(v,rel,n,gain,fi,fo,pan_factor=1000):
        numerator,denominator=gain*pan_factor,1000000
        if fi and rel<fi:numerator*=rel;denominator*=fi
        elif fo and rel>=n-fo:numerator*=n-1-rel;denominator*=fo
        magnitude=(abs(v)*numerator+denominator//2)//denominator
        return magnitude if v>=0 else -magnitude
    with tempfile.TemporaryDirectory(dir=output.parent) as d, ExitStack() as stack:
        staged=Path(d)/"mix.wav";opened={};cache={}
        for source,p in paths.items():
            w=stack.enter_context(wave.open(str(p),"rb"));req=requirements[source];src_ch=w.getnchannels();n=w.getnframes()
            if src_ch not in ((1,) if channels==1 else (1,2)) or (w.getsampwidth(),w.getframerate(),w.getcomptype())!=(2,rate,"NONE") or n<req["last"] or (req["exact"] is not None and n!=req["exact"]):raise ValueError("Cue WAV format or length mismatch")
            opened[source]=(w,src_ch)
            span=req["last"]-req["first"];size=2*src_ch*span
            if req["count"]>1 and span<=req["reads"] and size<=max_cached_pcm_bytes-cached_bytes:
                w.setpos(req["first"]);raw=w.readframes(span)
                if len(raw)!=size:raise ValueError("Truncated audio cue")
                cache[source]=(req["first"],raw);cached_bytes+=size;read_samples+=span
        with wave.open(str(staged),"wb") as out:
            out.setnchannels(channels);out.setsampwidth(2);out.setframerate(rate)
            for start in range(0,total,block_samples):
                end=min(total,start+block_samples)
                active=[item for item in active if item[1]>start]
                while cursor<len(rows) and rows[cursor][0]<end:
                    active.append(rows[cursor]);cursor+=1
                if not active and skip_silent_blocks:
                    out.writeframesraw(bytes((end-start)*channels*2));silent_blocks+=1;skipped_frames+=end-start
                    continue
                mixed_blocks+=1;acc=[0]*((end-start)*channels)
                for a,b,name,source,gain,fi,fo,source_offset,pan in active:
                    left,right=max(a,start),min(b,end);n=right-left;relative=left-a;offset=source_offset+relative
                    w,src_ch=opened[source];stride=2*src_ch
                    if source in cache:
                        first,raw_cache=cache[source];i=(offset-first)*stride;raw=raw_cache[i:i+n*stride]
                    else:
                        if w.tell()!=offset:w.setpos(offset)
                        raw=w.readframes(n);read_samples+=n
                    if len(raw)!=stride*n:raise ValueError("Truncated audio cue")
                    values=struct.unpack("<"+"h"*(n*src_ch),raw)
                    if channels==1:
                        if gain==1000 and not fi and not fo:
                            for i,v in enumerate(values,left-start):acc[i]+=v
                        else:
                            for i,v in enumerate(values):acc[left-start+i]+=scaled(v,relative+i,b-a,gain,fi,fo)
                    else:
                        lf=1000-max(0,pan);rf=1000+min(0,pan)
                        for i in range(n):
                            j=2*(left-start+i);lv=values[i*src_ch];rv=values[i*src_ch+src_ch-1]
                            if gain==1000 and not fi and not fo and not pan:acc[j]+=lv;acc[j+1]+=rv
                            else:
                                acc[j]+=scaled(lv,relative+i,b-a,gain,fi,fo,lf)
                                acc[j+1]+=scaled(rv,relative+i,b-a,gain,fi,fo,rf)
                    processed+=n
                for i,v in enumerate(acc):
                    peak=max(peak,abs(v))
                    if v>32767:acc[i]=32767;clipped+=1
                    elif v< -32768:acc[i]=-32768;clipped+=1
                out.writeframesraw(struct.pack("<"+"h"*len(acc),*acc))
        with wave.open(str(staged),"rb") as check:
            if check.getnframes()!=total or check.getnchannels()!=channels:raise ValueError("Mixed WAV length mismatch")
        _check_output_budget(staged,max_output_bytes)
        publication=_publish_verified_mp4(staged,output)
    return {"status":"pass","path":str(output),"samples":total,"sample_rate":rate,"channels":channels,"cues":len(rows),"unique_sources":len(paths),"processed_source_samples":processed,"read_source_samples":read_samples,"cached_pcm_bytes":cached_bytes,"silent_blocks":silent_blocks,"skipped_silent_sample_frames":skipped_frames,"mixed_blocks":mixed_blocks,"clipped_samples":clipped,"peak_before_clip":peak,"block_samples":block_samples,"input_bytes":input_bytes,"output_bytes":output.stat().st_size,"publication":publication}

def materialize_scene_audio_mix(cache_root,version,plan,sources,*,cache_only=False,require_provenance=False,**settings):
    """Cache a verified local PCM mix by exact plan, settings and source content.

    Trusted cache root; corrupt entries fail closed. Atomic directory publishing
    and before/after source fingerprints protect resumable artifact reuse.
    """
    from copy import deepcopy
    from .stage_artifact import fingerprint_stage_artifact
    if type(cache_only) is not bool or type(require_provenance) is not bool or not isinstance(plan,dict) or not isinstance(plan.get("cues"),list) or len(plan["cues"])>64 or not isinstance(sources,dict) or len(sources)>64 or any(not isinstance(k,str) or not k for k in sources):raise ValueError("Invalid mix cache inputs")
    limit=settings.get("max_input_bytes",64*1024*1024)
    if type(limit) is not int or not 1<=limit<=64*1024*1024:raise ValueError("Invalid mix input byte budget")
    output_limit=settings.get("max_output_bytes")
    _validate_output_budget(output_limit)
    frozen=deepcopy(plan);options=deepcopy(settings)
    def fingerprints():
        result={};remaining=limit
        for name,p in sorted(sources.items()):
            if remaining<1:raise ValueError("Mix input byte budget exceeded")
            fp=fingerprint_stage_artifact(p,max_bytes=remaining);remaining-=fp["bytes"];result[name]=fp
        return result
    inputs={"plan":frozen,"settings":options,"sources":fingerprints()}
    key=stage_cache_key("audio_mix",version,inputs);root=Path(cache_root);dest=root/key
    provenance={"schema_version":1,"stage":"audio_mix","version":version,"source_fingerprints":inputs["sources"],"plan_digest":stage_cache_key("audio_mix_plan",version,frozen),"settings_digest":stage_cache_key("audio_mix_settings",version,options)}
    def read():
        artifact=dest/"mix.wav";mp=dest/"manifest.json"
        if dest.is_symlink() or mp.is_symlink() or not mp.is_file() or mp.stat().st_size>65536:raise ValueError("Invalid cached audio mix")
        manifest=json.loads(mp.read_text(encoding="utf-8"))
        if not isinstance(manifest,dict) or manifest.get("schema_version")!=1 or manifest.get("cache_key")!=key or not verify_stage_artifact(artifact,manifest.get("artifact"),max_bytes=output_limit if output_limit is not None else 512*1024*1024):raise ValueError("Invalid cached audio mix")
        if "provenance" in manifest:
            if manifest["provenance"]!=provenance:raise ValueError("Audio mix provenance mismatch")
        elif require_provenance:raise ValueError("Audio mix provenance missing")
        return {"path":artifact,"manifest":manifest,"cache_hit":True}
    if dest.exists() or dest.is_symlink():return read()
    if cache_only:raise FileNotFoundError("Verified audio mix cache entry not found: "+key)
    root.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root) as d:
        staged=Path(d)/"entry";staged.mkdir();artifact=staged/"mix.wav"
        report=mix_pcm_scene_cues(frozen,sources,artifact,**options)
        if report.get("status")!="pass" or fingerprints()!=inputs["sources"]:raise ValueError("Audio source changed during mixing")
        manifest=build_stage_cache_manifest(artifact,"audio_mix",version,inputs)
        manifest["provenance"]=provenance
        (staged/"manifest.json").write_text(json.dumps(manifest),encoding="utf-8")
        try:os.rename(staged,dest)
        except OSError:
            if dest.exists() or dest.is_symlink():return read()
            raise
    report["path"]=str(dest/"mix.wav")
    return {"path":dest/"mix.wav","manifest":manifest,"cache_hit":False,"mix_report":report}
