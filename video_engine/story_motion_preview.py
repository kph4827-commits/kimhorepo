"""Bounded per-character motion-preview adapter for the story renderer.

Select only requested animated jobs from the compact transport, fingerprint
the corresponding cached GLBs once, and hand off their exact clip offsets.
This is not multi-character scene composition. The renderer remains
responsible for snapshotting and verifying the actual GLB bytes again.
"""
from dataclasses import dataclass
from math import ceil, floor, isfinite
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


def render_selected_story_motion_previews(compact,dispatch_plan,*,verified_bundles,
        selection,renderer=None,resolution=(96,96),samples=1,
        max_total_frames=96,max_total_pixel_samples=4000000,max_cached_bytes=64*1024*1024):
    """Render and validate small previews, without leaving temporary videos.

    Default renderer comes from the project's render role, which runs Blender
    and FFmpeg. Tests or another compatible role may supply an explicit callable.
    All selections, budgets and source fingerprints are checked before rendering.
    Reports remain one per character/job, not a composed multi-character scene.
    """
    if renderer is not None and not callable(renderer):
        raise ValueError("Invalid story preview renderer")
    fps,resolution,items=_prepare(compact,dispatch_plan,verified_bundles,selection,
        resolution,samples,max_total_frames,max_total_pixel_samples,max_cached_bytes)
    if renderer is None:
        from .glb_preview import render_glb_character_preview as renderer
    reports=[]
    origins={}
    for item in items:
        report=renderer(item.path,expected_sha256=item.asset_sha256,
                        resolution=resolution,samples=samples,frames=item.frames,fps=fps,
                        animate=True,animation_offset_frames=item.offset,orbit_degrees=0)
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
        reports.append({"job_id":item.job_id,"scene_id":item.scene_id,
            "character_id":item.character_id,"asset_key":item.asset_key,
            "asset_sha256":item.asset_sha256,"frames":item.frames,"fps":fps,
            "clip_offset_frames":item.offset,"imported_animation_start_frame":report["animation_start_frame"],
            "unique_rgb_frames":report["unique_rgb_frames"],"encoded_bytes":report["encoded_bytes"],
            "animated_pose_frames":report.get("animated_pose_frames"),
            "device":report.get("device")})
    return {"schema_version":1,"type":"kimho_story_motion_previews",
            "resolution":list(resolution),"reports":reports}
