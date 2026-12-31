"""Bounded per-character motion-preview adapter for the story renderer.

Select only requested animated jobs from the compact transport, fingerprint
the corresponding cached GLBs once, and hand off their exact clip offsets.
This is not multi-character scene composition. The renderer remains
responsible for snapshotting and verifying the actual GLB bytes again.
"""
from dataclasses import dataclass
from math import ceil, floor, isfinite, isclose
from pathlib import Path

from .story_animation_transport import _validate_compact_motion_transport
from .story_asset_animation import _hex_digest
from .story_cached_motion import verified_cached_motion_timing


@dataclass(frozen=True, slots=True)
class _Preview:
    job_id: str
    scene_id: str
    character_id: str
    asset_key: str
    asset_sha256: str
    path: str
    offset: int
    frames: int


def _clip_length(timing, fps):
    clips = timing.get("clips")
    if (type(timing.get("schema_version")) is not int or timing["schema_version"] != 1
            or not isinstance(clips, list) or len(clips) != 1
            or not isinstance(clips[0], dict)
            or set(clips[0]) != {"start_seconds", "end_seconds"}):
        raise ValueError("Invalid verified preview clip")
    a, b = clips[0]["start_seconds"], clips[0]["end_seconds"]
    if (any(type(v) not in (int,float) or not isfinite(v) or not 0 <= v <= 1000000
            for v in (a,b)) or a > b):
        raise ValueError("Invalid verified preview clip range")
    length = floor(b*fps)-ceil(a*fps)+1
    if not 1 <= length <= 100001:
        raise ValueError("Invalid verified preview clip length")
    return length


def _prepare(compact, dispatch_plan, verified_bundles, selection, resolution,
             samples, max_total_frames, max_total_pixel_samples, max_cached_bytes):
    if (not isinstance(resolution,(tuple,list)) or len(resolution)!=2
            or any(type(v) is not int or not 64<=v<=512 or v%2 for v in resolution)
            or type(samples) is not int or not 1<=samples<=16
            or type(max_total_frames) is not int or not 1<=max_total_frames<=768
            or type(max_total_pixel_samples) is not int or not 1<=max_total_pixel_samples<=100000000):
        raise ValueError("Invalid story preview budget")
    if (not isinstance(selection,(tuple,list)) or not 1<=len(selection)<=32
            or any(not isinstance(row,(tuple,list)) or len(row)!=2
                   or any(not isinstance(v,str) or not v for v in row) for row in selection)):
        raise ValueError("Invalid story preview selection")
    wanted = tuple(tuple(row) for row in selection)
    if len(set(wanted))!=len(wanted):
        raise ValueError("Duplicate story preview selection")
    packed,catalog,motions,_ = _validate_compact_motion_transport(compact,dispatch_plan)
    fps=packed["fps"]
    if not 24<=fps<=60:
        raise ValueError("Unsupported story preview frame rate")
    # Index selected jobs only, not expanded per-job character dictionaries.
    requested_jobs={jid for jid,_ in wanted}
    jobs={j["id"]:j for j in packed["jobs"] if j["id"] in requested_jobs}
    if jobs.keys()!=requested_jobs:
        raise ValueError("Unknown story preview job")
    chosen=[]
    used=set()
    count=pixels=0
    w,h=resolution
    for jid,cid in wanted:
        job=jobs[jid]
        idx=job["scene_index"]
        row=motions[idx].get(cid)
        if row is None:
            raise ValueError("Selected character has no verified motion")
        key,digest=catalog[row[0]]
        n=job["frames"]
        cost=n*w*h*samples
        count+=n
        pixels+=cost
        if count>max_total_frames or pixels>max_total_pixel_samples or cost>10000000:
            raise ValueError("Story preview workload budget exceeded")
        chosen.append((jid,packed["scenes"][idx]["scene_id"],cid,key,digest,
                       row[1]+job["scene_start_frame"],n))
        used.add(key)
    if not isinstance(verified_bundles,(tuple,list)) or not 1<=len(verified_bundles)<=4096:
        raise ValueError("Invalid preview asset bundles")
    bundles={}
    for bundle in verified_bundles:
        key=bundle.get("cache_key") if isinstance(bundle,dict) else None
        if not _hex_digest(key) or key in bundles:
            raise ValueError("Invalid or duplicate preview asset identity")
        bundles[key]=bundle
    if not used<=bundles.keys():
        raise ValueError("Missing selected preview asset")
    # Hash only selected assets; unused cached files incur no I/O.
    timing=verified_cached_motion_timing([bundles[key] for key in sorted(used)],
                                        max_total_bytes=max_cached_bytes)
    lengths={key:_clip_length(t,fps) for key,t in timing.items()}
    items=[]
    for jid,sid,cid,key,digest,offset,n in chosen:
        if timing[key]["asset_sha256"]!=digest:
            raise ValueError("Story preview asset fingerprint mismatch")
        if offset+n>lengths[key]:
            raise ValueError("Story preview exceeds verified clip")
        path=str(Path(bundles[key]["assets"]["character.glb"]).absolute())
        items.append(_Preview(jid,sid,cid,key,digest,path,offset,n))
    return fps,tuple(resolution),tuple(items)


def _fixed_camera_policy(bounds, items, margin, scope="asset"):
    if type(margin) not in (int,float) or not isfinite(margin) or not 0<=margin<=.25:
        raise ValueError("Invalid fixed story camera margin")
    if scope not in ("asset","scene") or (scope=="scene" and bounds is None):
        raise ValueError("Invalid fixed story camera scope")
    if bounds is None:
        return {}
    keys={item.asset_key for item in items}
    if not isinstance(bounds,dict) or set(bounds)!=keys:
        raise ValueError("Fixed story camera requires bounds for every selected asset")
    result={}
    for key,box in bounds.items():
        if (not isinstance(box,(list,tuple)) or len(box)!=2
                or any(not isinstance(row,(list,tuple)) or len(row)!=3
                       or any(type(v) not in (int,float) or not isfinite(v) or abs(v)>1e6
                              for v in row) for row in box)):
            raise ValueError("Invalid fixed story camera bounds")
        lo,hi=map(tuple,box)
        if any(a>b for a,b in zip(lo,hi)) or not 0<max(b-a for a,b in zip(lo,hi))<=1e5:
            raise ValueError("Invalid fixed story camera bounds")
        result[key]=(lo,hi)
    if scope=="asset":return result
    grouped={}
    for item in items:
        lo,hi=result[item.asset_key]
        if item.scene_id in grouped:
            a,b=grouped[item.scene_id]
            lo=tuple(min(x,y) for x,y in zip(a,lo));hi=tuple(max(x,y) for x,y in zip(b,hi))
        grouped[item.scene_id]=(lo,hi)
    if any(max(b-a for a,b in zip(lo,hi))>1e5 for lo,hi in grouped.values()):
        raise ValueError("Invalid combined story camera bounds")
    return grouped


def _verify_camera_report(report, item, box, margin, prior):
    lo,hi=box
    tolerance=max(1e-7,max(b-a for a,b in zip(lo,hi))*1e-6)
    def point(row):
        return (isinstance(row,(list,tuple)) and len(row)==3
                and all(type(v) in (int,float) and isfinite(v) for v in row))
    def close(a,b):
        return point(a) and all(abs(x-y)<=tolerance for x,y in zip(a,b))
    coverage=report.get("camera_coverage")
    scale=report.get("camera_ortho_scale")
    target=report.get("camera_target")
    actual=report.get("evaluated_pose_bounds")
    center=tuple((a+b)/2 for a,b in zip(lo,hi))
    if (report.get("bounds_fit_verified") is not True
            or type(report.get("bounds_scan_frames")) is not int
            or report["bounds_scan_frames"]!=item.frames
            or not close(report.get("bounds_min"),lo) or not close(report.get("bounds_max"),hi)
            or not close(target,center)
            or type(scale) not in (int,float) or not isfinite(scale) or not 0<scale<=1e7
            or not isinstance(actual,(list,tuple)) or len(actual)!=2
            or not all(point(row) for row in actual)
            or any(a>b or a<l-tolerance or b>h+tolerance
                   for a,b,l,h in zip(actual[0],actual[1],lo,hi))
            or not isinstance(coverage,dict)
            or type(coverage.get("frames_checked")) is not int or coverage["frames_checked"]!=item.frames
            or type(coverage.get("min_margin")) not in (int,float)
            or not isfinite(coverage["min_margin"]) or coverage["min_margin"]+1e-6<margin
            or coverage["min_margin"]>.5):
        raise ValueError("Unverified fixed story camera report")
    if prior is not None and not isclose(scale,prior,rel_tol=1e-6,abs_tol=1e-7):
        raise ValueError("Fixed story camera scale changed across jobs")
    return scale,coverage["min_margin"]


def render_selected_story_motion_previews(compact,dispatch_plan,*,verified_bundles,
        selection,renderer=None,resolution=(96,96),samples=1,
        max_total_frames=96,max_total_pixel_samples=4000000,max_cached_bytes=64*1024*1024,
        fixed_camera_bounds=None,camera_margin=.1,fixed_camera_scope="asset"):
    """Render and validate small previews, without leaving temporary videos.

    Default renderer comes from the project's render role, which runs Blender
    and FFmpeg. Tests or another compatible role may supply an explicit callable.
    All selections, budgets and source fingerprints are checked before rendering.
    Reports remain one per character/job, not a composed multi-character scene.
    Optional fixed_camera_bounds map each selected cache key to a shared
    world-space AABB; actual evaluated geometry coverage and camera scale
    must be verified for every selected job. Scope "scene" unions the
    selected assets within each scene and verifies one scale across characters.
    Separate preview clips still are not multi-character scene composition.
    """
    if renderer is not None and not callable(renderer):
        raise ValueError("Invalid story preview renderer")
    fps,resolution,items=_prepare(compact,dispatch_plan,verified_bundles,selection,
        resolution,samples,max_total_frames,max_total_pixel_samples,max_cached_bytes)
    cameras=_fixed_camera_policy(fixed_camera_bounds,items,camera_margin,fixed_camera_scope)
    if renderer is None:
        from .glb_preview import render_glb_character_preview as renderer
    reports=[]
    origins={}
    scales={}
    for item in items:
        settings={}
        camera_key=item.scene_id if fixed_camera_scope=="scene" else item.asset_key
        if camera_key in cameras:
            settings=dict(camera_bounds=[list(row) for row in cameras[camera_key]],
                          verify_fixed_camera_bounds=True,
                          camera_fit_margin=camera_margin,camera_min_margin=camera_margin)
        report=renderer(item.path,expected_sha256=item.asset_sha256,
                        resolution=resolution,samples=samples,frames=item.frames,fps=fps,
                        animate=True,animation_offset_frames=item.offset,orbit_degrees=0,**settings)
        if (not isinstance(report,dict) or report.get("status")!="pass"
                or report.get("asset_sha256")!=item.asset_sha256
                or report.get("codec")!="h264" or report.get("animated") is not True
                or type(report.get("frames")) is not int or report["frames"]!=item.frames
                or type(report.get("fps")) is not int or report["fps"]!=fps
                or report.get("resolution")!=list(resolution)
                or type(report.get("rendered_frames")) is not int or report["rendered_frames"]!=item.frames
                or type(report.get("animation_start_frame")) is not int
                or type(report.get("unique_rgb_frames")) is not int
                or not 1<=report["unique_rgb_frames"]<=item.frames
                or type(report.get("encoded_bytes")) is not int or report["encoded_bytes"]<1):
            raise ValueError("Unverified story motion preview report")
        origin=report["animation_start_frame"]-item.offset
        if item.asset_key in origins and origins[item.asset_key]!=origin:
            raise ValueError("Inconsistent imported animation frame origin")
        origins[item.asset_key]=origin
        row={"job_id":item.job_id,"scene_id":item.scene_id,
            "character_id":item.character_id,"asset_key":item.asset_key,
            "asset_sha256":item.asset_sha256,"frames":item.frames,"fps":fps,
            "clip_offset_frames":item.offset,"imported_animation_start_frame":report["animation_start_frame"],
            "unique_rgb_frames":report["unique_rgb_frames"],"encoded_bytes":report["encoded_bytes"],
            "animated_pose_frames":report.get("animated_pose_frames"),
            "device":report.get("device")}
        if camera_key in cameras:
            scale,margin=_verify_camera_report(report,item,cameras[camera_key],camera_margin,
                                               scales.get(camera_key))
            scales[camera_key]=scale
            row.update(camera_ortho_scale=scale,camera_min_margin=margin,bounds_fit_verified=True)
        reports.append(row)
    return {"schema_version":1,"type":"kimho_story_motion_previews",
            "resolution":list(resolution),"reports":reports}
