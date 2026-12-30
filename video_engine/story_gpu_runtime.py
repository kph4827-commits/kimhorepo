"""Versioned scene-tag compute handoff for the story GPU pipeline.

The runtime receives explicit workgroup dimensions and a simple diagnostic
kernel: write the one-based scene tag into every in-bounds pixel of every
frame. Output is tightly packed frame-major uint32 little-endian data.
The CPU implementation is a reference, not physical GPU execution.
"""
from dataclasses import dataclass
from .story_gpu_dispatch import validate_scene_gpu_dispatch


@dataclass(frozen=True, slots=True)
class _SceneTagCommand:
    job_id: str
    scene_id: str
    scene_tag: int
    start_frame: int
    frames: int
    resolution: tuple
    workgroup_size: tuple
    groups_xy: tuple

    @property
    def output_bytes(self):
        return self.frames * self.resolution[0] * self.resolution[1] * 4

    def wire(self):
        return {
            "schema_version": 1, "kernel": "scene_tag_u32le_v1",
            "job_id": self.job_id, "scene_id": self.scene_id, "scene_tag": self.scene_tag,
            "start_frame": self.start_frame, "frames": self.frames,
            "resolution": list(self.resolution), "workgroup_size": list(self.workgroup_size),
            "group_counts": [*self.groups_xy, self.frames],
            "output_bytes": self.output_bytes,
        }


def _preflight(plan, device_limits, max_total_bytes, max_job_bytes, max_jobs):
    for n, cap, label in (
        (max_total_bytes, 2**63-1, "total output byte budget"),
        (max_job_bytes, 2**63-1, "job output byte budget"),
        (max_jobs, 100000, "job count budget"),
    ):
        if type(n) is not int or not 1 <= n <= cap:
            raise ValueError("Invalid " + label)
    if device_limits is not None and not isinstance(device_limits, dict):
        raise ValueError("Invalid device limits")
    validate_scene_gpu_dispatch(plan, **(device_limits or {}))
    width, height = plan["resolution"]
    if plan["frame_count"] * width * height * 4 > max_total_bytes:
        raise ValueError("Total scene-tag output byte budget exceeded")
    packed = plan["render_plan"]
    if len(packed["jobs"]) > max_jobs:
        raise ValueError("Scene-tag job count budget exceeded")
    # Snapshot compact immutable commands before invoking external code.
    # A callback changing the original plan cannot alter later commands.
    resolution = (width, height)
    local = tuple(plan["workgroup_size"])
    grid = tuple(plan["groups_xy"])
    commands = []
    for row in packed["jobs"]:
        idx = row["scene_index"]
        cmd = _SceneTagCommand(row["id"], packed["scenes"][idx]["scene_id"],
                               idx + 1, row["start_frame"], row["frames"],
                               resolution, local, grid)
        if cmd.output_bytes > max_job_bytes:
            raise ValueError("Scene-tag job output byte budget exceeded")
        commands.append(cmd)
    return commands


def iter_scene_tag_commands(plan, *, device_limits=None, max_total_bytes=64*1024*1024,
                            max_job_bytes=16*1024*1024, max_jobs=4096):
    """Yield JSON-ready commands after whole-plan and output-budget validation."""
    for command in _preflight(plan, device_limits, max_total_bytes, max_job_bytes, max_jobs):
        yield command.wire()


def iter_scene_tag_buffers(plan, *, submit=None, device_limits=None,
                           max_total_bytes=64*1024*1024, max_job_bytes=16*1024*1024,
                           max_jobs=4096):
    """Stream one verified buffer at a time.

    submit is an optional synchronous callable returning bytes for a wire
    command. External output is verified without allocating another full
    buffer. Failure stops execution; there is no silent retry or fallback
    after externally visible side effects. None selects the CPU reference.
    """
    if submit is not None and not callable(submit):
        raise ValueError("Invalid scene-tag backend")
    commands = _preflight(plan, device_limits, max_total_bytes, max_job_bytes, max_jobs)
    for command in commands:
        pattern = command.scene_tag.to_bytes(4, "little")
        count = command.output_bytes // 4
        if submit is None:
            raw = pattern * count
        else:
            raw = submit(command.wire())
            if (type(raw) is not bytes or len(raw) != command.output_bytes
                    or raw.count(pattern) != count):
                raise ValueError("Invalid scene-tag backend buffer: " + command.job_id)
        yield {
            "job_id": command.job_id, "scene_id": command.scene_id,
            "scene_tag": command.scene_tag, "start_frame": command.start_frame,
            "frames": command.frames, "backend": "cpu_reference" if submit is None else "external",
            "buffer": raw,
        }
