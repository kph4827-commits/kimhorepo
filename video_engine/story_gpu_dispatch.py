"""Compact, versioned scene-to-compute dispatch contract.

Independent Python implementation. Workgroup dimensions follow the public
Vulkan dispatch concept (Khronos Vulkan-Docs, chapters/dispatch.adoc);
no Vulkan code or GPU runtime is imported. This is a workload descriptor,
not a GPU driver or renderer.
"""
from itertools import product
from .story_scene_contract import scene_render_jobs, pack_scene_render_plan


def _pair(value, upper, label):
    if (not isinstance(value, (tuple, list)) or len(value) != 2
            or any(type(n) is not int or not 1 <= n <= upper for n in value)):
        raise ValueError("Invalid " + label)
    return tuple(value)


def build_scene_gpu_dispatch(contract, *, resolution=(192, 192),
                             workgroup_size=(8, 8), max_groups_per_dispatch=65535,
                             max_frames_per_dispatch=24, max_total_invocations=2**34):
    """Use existing timeline splitting; share XY grid across all dispatches.

    The consumer must bounds-check padded X/Y lanes, add job.start_frame to
    Z, and negotiate these planner limits against the actual device.
    Each invocation represents one pixel coordinate in one frame, not a
    guarantee of a particular shader, rendering cost, or GPU throughput.
    """
    width, height = _pair(resolution, 8192, "resolution")
    tx, ty = _pair(workgroup_size, 32, "workgroup size")
    if tx * ty > 256:
        raise ValueError("Workgroup invocation limit exceeded")
    for value, ceiling, label in (
        (max_groups_per_dispatch, 2**31 - 1, "dispatch group budget"),
        (max_frames_per_dispatch, 240, "dispatch frame limit"),
        (max_total_invocations, 2**63 - 1, "invocation budget"),
    ):
        if type(value) is not int or not 1 <= value <= ceiling:
            raise ValueError("Invalid " + label)
    gx, gy = (width + tx - 1) // tx, (height + ty - 1) // ty
    groups_per_frame = gx * gy
    cap = min(max_frames_per_dispatch, max_groups_per_dispatch // groups_per_frame)
    if cap < 1:
        raise ValueError("Single frame exceeds dispatch group budget")
    frames = contract.get("frame_count") if isinstance(contract, dict) else None
    if type(frames) is not int or not 1 <= frames <= 100000:
        raise ValueError("Invalid frame scene contract")
    padded = frames * groups_per_frame * tx * ty
    if padded > max_total_invocations:
        raise ValueError("Total padded invocation budget exceeded")
    jobs = scene_render_jobs(contract, max_frames_per_job=cap, resolution=resolution)
    return {
        "schema_version": 1,
        "type": "kimho_scene_gpu_dispatch",
        "resolution": [width, height],
        "workgroup_size": [tx, ty, 1],
        "groups_xy": [gx, gy],
        "frame_count": frames,
        "padded_invocations": padded,
        "useful_invocations": frames * width * height,
        "render_plan": pack_scene_render_plan(jobs, indexed=True),
    }


def validate_scene_gpu_dispatch(plan, *, max_group_counts=(65535, 65535, 65535),
                                max_workgroup_size=(32, 32, 1),
                                max_workgroup_invocations=256,
                                max_groups_per_dispatch=2**31 - 1):
    """Check serialized dispatch metadata and device limits before execution.

    One pass over compact jobs, without expanding scene metadata or tiles.
    Device limits are caller-supplied ceilings; defaults are planner limits,
    not a query of actual GPU capability. Returns verified padded lanes.
    """
    if (not isinstance(plan, dict) or type(plan.get("schema_version")) is not int
            or plan["schema_version"] != 1 or plan.get("type") != "kimho_scene_gpu_dispatch"):
        raise ValueError("Invalid GPU dispatch contract")
    width, height = _pair(plan.get("resolution"), 8192, "resolution")
    local = plan.get("workgroup_size")
    if not isinstance(local, (list, tuple)) or len(local) != 3 or type(local[2]) is not int or local[2] != 1:
        raise ValueError("Invalid workgroup size")
    tx, ty = _pair(local[:2], 32, "workgroup size")
    for limits in (max_group_counts, max_workgroup_size):
        if (not isinstance(limits, (list, tuple)) or len(limits) != 3
                or any(type(n) is not int or not 1 <= n <= 2**31-1 for n in limits)):
            raise ValueError("Invalid GPU device limits")
    for limit in (max_workgroup_invocations, max_groups_per_dispatch):
        if type(limit) is not int or not 1 <= limit <= 2**31-1:
            raise ValueError("Invalid GPU device limits")
    if (tx * ty > min(256, max_workgroup_invocations)
            or any(n > limit for n, limit in zip(local, max_workgroup_size))):
        raise ValueError("Workgroup exceeds device limits")
    gx, gy = (width + tx - 1) // tx, (height + ty - 1) // ty
    if _pair(plan.get("groups_xy"), 8192, "XY group count") != (gx, gy):
        raise ValueError("Inconsistent XY group count")
    frames = plan.get("frame_count")
    if type(frames) is not int or not 1 <= frames <= 100000:
        raise ValueError("Invalid dispatch frame count")
    padded = frames * gx * gy * tx * ty
    if (type(plan.get("padded_invocations")) is not int or plan["padded_invocations"] != padded
            or type(plan.get("useful_invocations")) is not int
            or plan["useful_invocations"] != frames * width * height):
        raise ValueError("Inconsistent invocation count")
    packed = plan.get("render_plan")
    if (not isinstance(packed, dict) or type(packed.get("schema_version")) is not int
            or packed["schema_version"] != 1 or packed.get("format") != "packed_scene_jobs_v2"
            or type(packed.get("fps")) is not int or not 1 <= packed["fps"] <= 120):
        raise ValueError("Invalid packed GPU timeline")
    scenes, jobs = packed.get("scenes"), packed.get("jobs")
    if (not isinstance(scenes, list) or not 1 <= len(scenes) <= 512
            or not isinstance(jobs, list) or not 1 <= len(jobs) <= frames):
        raise ValueError("Invalid packed GPU timeline")
    ids = set()
    for scene in scenes:
        sid = scene.get("scene_id") if isinstance(scene, dict) else None
        if not isinstance(sid, str) or not sid or sid in ids:
            raise ValueError("Invalid GPU scene identity")
        ids.add(sid)
    cursor, previous_index, scene_base = 0, -1, 0
    seen = set()
    for job in jobs:
        if not isinstance(job, dict):
            raise ValueError("Invalid GPU job")
        jid, a, b, n, index, lo, hi = (job.get(k) for k in
            ("id", "start_frame", "end_frame_exclusive", "frames", "scene_index",
             "scene_start_frame", "scene_end_frame_exclusive"))
        if (not isinstance(jid, str) or not jid or jid in seen
                or any(type(v) is not int for v in (a, b, n, index, lo, hi))
                or a != cursor or b != a+n or not 1 <= n <= 240 or b > frames
                or not 0 <= index < len(scenes) or index not in (previous_index, previous_index+1)):
            raise ValueError("Invalid contiguous GPU job")
        if index != previous_index:
            scene_base = a
        if lo != a-scene_base or hi != b-scene_base:
            raise ValueError("Invalid scene-relative GPU job bounds")
        if any(v > limit for v, limit in zip((gx, gy, n), max_group_counts)) or gx*gy*n > max_groups_per_dispatch:
            raise ValueError("Dispatch exceeds device limits")
        seen.add(jid)
        cursor, previous_index = b, index
    if cursor != frames or previous_index != len(scenes)-1:
        raise ValueError("Incomplete GPU timeline")
    return padded


def _iter_validated_dispatches(plan):
    gx, gy = plan["groups_xy"]
    for job in plan["render_plan"]["jobs"]:
        yield {
            "job_id": job["id"],
            "start_frame": job["start_frame"],
            "group_counts": [gx, gy, job["frames"]],
        }


def iter_gpu_dispatches(plan, **device_limits):
    """Validate entire descriptor, then expand one command per timeline job."""
    validate_scene_gpu_dispatch(plan, **device_limits)
    yield from _iter_validated_dispatches(plan)


def reference_pixel_coordinates(plan, *, max_invocations=1000000):
    """Bounded CPU reference for lane coverage; not GPU execution."""
    if type(max_invocations) is not int or max_invocations < 1:
        raise ValueError("Invalid CPU reference budget")
    if validate_scene_gpu_dispatch(plan) > max_invocations:
        raise ValueError("CPU reference invocation budget exceeded")
    width, height = plan["resolution"]
    tx, ty, _ = plan["workgroup_size"]
    for command in _iter_validated_dispatches(plan):
        gx, gy, gz = command["group_counts"]
        for z, by, bx, ly, lx in product(range(gz), range(gy), range(gx), range(ty), range(tx)):
            x, y = bx * tx + lx, by * ty + ly
            if x < width and y < height:
                yield command["start_frame"] + z, y, x


def build_device_scene_gpu_dispatch(contract, *, device_limits,
                                    resolution=(192, 192),
                                    preferred_workgroup_size=(8, 8),
                                    max_frames_per_dispatch=24,
                                    max_total_invocations=2**34):
    """Choose a legal local tile and frame cap from explicit device limits.

    No hardware probing; the runtime must supply verified capabilities.
    Preserve resolution and scene timing. Prefer a tile closest to the
    requested size, then lower padding, then larger local area. Reject
    devices that would require spatial dispatch splitting (not in v1).
    """
    fields = {"max_group_counts", "max_workgroup_size", "max_workgroup_invocations",
              "max_groups_per_dispatch"}
    if not isinstance(device_limits, dict) or set(device_limits) != fields:
        raise ValueError("Invalid GPU device capability fields")
    counts, sizes = device_limits["max_group_counts"], device_limits["max_workgroup_size"]
    lanes, total_groups = (device_limits[k] for k in
                           ("max_workgroup_invocations", "max_groups_per_dispatch"))
    for vector in (counts, sizes):
        if (not isinstance(vector, (list, tuple)) or len(vector) != 3
                or any(type(n) is not int or not 1 <= n <= 2**31-1 for n in vector)):
            raise ValueError("Invalid GPU device limits")
    for limit in (lanes, total_groups):
        if type(limit) is not int or not 1 <= limit <= 2**31-1:
            raise ValueError("Invalid GPU device limits")
    width, height = _pair(resolution, 8192, "resolution")
    px, py = _pair(preferred_workgroup_size, 32, "preferred workgroup size")
    if type(max_frames_per_dispatch) is not int or not 1 <= max_frames_per_dispatch <= 240:
        raise ValueError("Invalid dispatch frame limit")
    frames = contract.get("frame_count") if isinstance(contract, dict) else None
    if type(frames) is not int or not 1 <= frames <= 100000:
        raise ValueError("Invalid frame scene contract")
    if type(max_total_invocations) is not int or not 1 <= max_total_invocations <= 2**63-1:
        raise ValueError("Invalid invocation budget")
    best = None
    device_can_fit = False
    for tx in range(1, min(sizes[0], 32)+1):
        for ty in range(1, min(sizes[1], 32)+1):
            if tx*ty > min(lanes, 256):
                continue
            gx, gy = (width+tx-1)//tx, (height+ty-1)//ty
            if gx > counts[0] or gy > counts[1] or gx*gy > total_groups:
                continue
            device_can_fit = True
            if frames*gx*gy*tx*ty > max_total_invocations:
                continue
            rank = (abs(tx-px)+abs(ty-py), gx*gy*tx*ty-width*height, -tx*ty, tx, ty)
            if best is None or rank < best[0]:
                best = rank, (tx, ty)
    if best is None:
        if device_can_fit:
            raise ValueError("Total padded invocation budget exceeded")
        raise ValueError("Device requires unsupported spatial dispatch splitting")
    plan = build_scene_gpu_dispatch(
        contract, resolution=resolution, workgroup_size=best[1],
        max_groups_per_dispatch=total_groups,
        max_frames_per_dispatch=min(max_frames_per_dispatch, counts[2]),
        max_total_invocations=max_total_invocations,
    )
    validate_scene_gpu_dispatch(plan, **device_limits)
    return plan
