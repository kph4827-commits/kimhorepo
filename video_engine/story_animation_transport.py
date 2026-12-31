"""Compact motion transport for validated story render dispatches.

The producer reuses the full verified asset/timing compiler; the consumer
checks transport structure and dispatch identity, not external asset bytes.
"""
import hashlib
import json
from copy import deepcopy

from .story_asset_animation import compile_scene_asset_animation, _hex_digest
from .story_gpu_dispatch import validate_scene_gpu_dispatch


def _dispatch_digest(packed):
    return hashlib.sha256(json.dumps(packed, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=False, allow_nan=False).encode("utf-8")).hexdigest()


def compile_compact_scene_asset_animation(contract, asset_plan, dispatch_plan, **options):
    """Factor repeated clip fingerprints and per-job offsets into scene metadata."""
    expanded = compile_scene_asset_animation(contract, asset_plan, dispatch_plan, **options)
    packed = dispatch_plan["render_plan"]
    catalog = []
    indices = {}
    scene_motions = [{} for _ in packed["scenes"]]
    for job in packed["jobs"]:
        rows = expanded["animation_jobs"].get(job["id"], {})
        if job["scene_start_frame"] != 0:
            continue  # The full compiler already validated continuity for each job.
        for cid, row in sorted(rows.items()):
            key = (row["asset_key"], row["expected_sha256"])
            if key not in indices:
                indices[key] = len(catalog)
                catalog.append(list(key))
            scene_motions[job["scene_index"]][cid] = [
                indices[key], row["animation_offset_frames"]]
    return {"schema_version": 1, "type": "kimho_compact_scene_asset_animation",
            "fps": expanded["fps"], "frames": expanded["frames"],
            "dispatch_sha256": _dispatch_digest(packed),
            "scene_asset_bindings": expanded["scene_asset_bindings"],
            "motion_catalog": catalog, "scene_motions": scene_motions}


def _validate_compact_motion_transport(compact, dispatch_plan, *, max_job_bindings=65536):
    """Validate the complete bounded transport once without expanding jobs.

    Internal callers consume returned references synchronously before callbacks.
    The dispatch digest detects mismatches, not authentication.
    """
    if type(max_job_bindings) is not int or not 1 <= max_job_bindings <= 65536:
        raise ValueError("Invalid animation job binding budget")
    validate_scene_gpu_dispatch(dispatch_plan)
    packed = dispatch_plan["render_plan"]
    scenes, jobs = packed["scenes"], packed["jobs"]
    if (not isinstance(compact, dict) or type(compact.get("schema_version")) is not int
            or compact["schema_version"] != 1
            or compact.get("type") != "kimho_compact_scene_asset_animation"
            or type(compact.get("fps")) is not int or compact["fps"] != packed["fps"]
            or type(compact.get("frames")) is not int
            or compact["frames"] != jobs[-1]["end_frame_exclusive"]
            or compact.get("dispatch_sha256") != _dispatch_digest(packed)):
        raise ValueError("Compact animation dispatch mismatch")
    catalog, motions = compact.get("motion_catalog"), compact.get("scene_motions")
    if (not isinstance(catalog, list) or not 1 <= len(catalog) <= 4096
            or not isinstance(motions, list) or len(motions) != len(scenes)):
        raise ValueError("Invalid compact motion catalog")
    seen = set()
    for pair in catalog:
        if (not isinstance(pair, list) or len(pair) != 2
                or not all(_hex_digest(v) for v in pair) or tuple(pair) in seen):
            raise ValueError("Invalid compact motion fingerprint")
        seen.add(tuple(pair))
    shared = compact.get("scene_asset_bindings")
    if (not isinstance(shared, dict) or type(shared.get("schema_version")) is not int
            or shared["schema_version"] != 1 or shared.get("type") != "kimho_gpu_scene_asset_bindings"
            or not isinstance(shared.get("scenes"), list) or len(shared["scenes"]) != len(scenes)):
        raise ValueError("Invalid compact scene assets")
    used = set()
    for idx, (scene, rows, assets) in enumerate(zip(scenes, motions, shared["scenes"])):
        cast = scene.get("character_ids")
        if (not isinstance(cast, list) or len(cast) > 128
                or any(not isinstance(cid, str) or not cid for cid in cast)
                or len(set(cast)) != len(cast)):
            raise ValueError("Invalid compact dispatch cast")
        if (not isinstance(assets, dict) or type(assets.get("scene_index")) is not int
                or assets["scene_index"] != idx or assets.get("scene_id") != scene["scene_id"]
                or not isinstance(assets.get("asset_ids"), list)
                or len(assets["asset_ids"]) != len(cast)
                or any(not isinstance(a, str) or not a.startswith("story_asset_")
                       or not _hex_digest(a[12:]) for a in assets["asset_ids"])
                or len(set(assets["asset_ids"])) != len(cast)):
            raise ValueError("Invalid compact scene assets")
        if not isinstance(rows, dict) or not set(rows) <= set(cast):
            raise ValueError("Invalid compact animated cast")
        for row in rows.values():
            if (not isinstance(row, list) or len(row) != 2
                    or type(row[0]) is not int or not 0 <= row[0] < len(catalog)
                    or type(row[1]) is not int or not 0 <= row[1] <= 100000):
                raise ValueError("Invalid compact motion descriptor")
            used.add(row[0])
    if used != set(range(len(catalog))):
        raise ValueError("Unreferenced compact motion")
    # Validate allocation and every derived job offset before materializing rows.
    count = 0
    for job in jobs:
        rows = motions[job["scene_index"]]
        count += len(rows)
        if count > max_job_bindings:
            raise ValueError("Animation job binding budget exceeded")
        if rows and (not 2 <= job["frames"] <= 24 or
                     any(r[1] + job["scene_end_frame_exclusive"] > 100001 for r in rows.values())):
            raise ValueError("Invalid compact job animation bounds")
    return packed, catalog, motions, shared


def expand_compact_scene_asset_animation(compact, dispatch_plan, *, max_job_bindings=65536):
    """Restore exact legacy job maps after shared whole-transport validation."""
    packed, catalog, motions, shared = _validate_compact_motion_transport(
        compact, dispatch_plan, max_job_bindings=max_job_bindings)
    expanded = {}
    for job in packed["jobs"]:
        rows = motions[job["scene_index"]]
        if rows:
            expanded[job["id"]] = {
                cid: {"asset_key": catalog[row[0]][0], "expected_sha256": catalog[row[0]][1],
                      "animation_offset_frames": row[1] + job["scene_start_frame"]}
                for cid, row in rows.items()}
    return {"schema_version": 1, "type": "kimho_scene_asset_animation",
            "fps": compact["fps"], "frames": compact["frames"],
            "scene_asset_bindings": deepcopy(shared), "animation_jobs": expanded}
