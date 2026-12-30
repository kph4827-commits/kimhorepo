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


def iter_gpu_dispatches(plan):
    """Expand only one command per timeline job, never one per tile."""
    gx, gy = plan["groups_xy"]
    for job in plan["render_plan"]["jobs"]:
        yield {
            "job_id": job["id"],
            "start_frame": job["start_frame"],
            "group_counts": [gx, gy, job["frames"]],
        }


def reference_pixel_coordinates(plan, *, max_invocations=1000000):
    """Bounded CPU reference for lane coverage; not GPU execution."""
    if type(max_invocations) is not int or max_invocations < 1:
        raise ValueError("Invalid CPU reference budget")
    if plan["padded_invocations"] > max_invocations:
        raise ValueError("CPU reference invocation budget exceeded")
    width, height = plan["resolution"]
    tx, ty, _ = plan["workgroup_size"]
    for command in iter_gpu_dispatches(plan):
        gx, gy, gz = command["group_counts"]
        for z, by, bx, ly, lx in product(range(gz), range(gy), range(gx), range(ty), range(tx)):
            x, y = bx * tx + lx, by * ty + ly
            if x < width and y < height:
                yield command["start_frame"] + z, y, x
