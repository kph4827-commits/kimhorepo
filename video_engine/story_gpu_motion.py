"""Kimho GPU motion-index kernel handoff and CPU reference implementation.

Each linear invocation writes one uint32 animation frame index. Padded lanes
must perform no writes. Output is frame-major, then animated character order.
This contract is suitable for a future independent compute/RTL backend; it
does not implement skinning, rasterization or a physical GPU.
"""
from dataclasses import dataclass
from struct import pack_into

from .story_animation_transport import expand_compact_scene_asset_animation


@dataclass(frozen=True, slots=True)
class _MotionCommand:
    job_id: str
    frames: int
    character_ids: tuple
    offsets: tuple
    asset_keys: tuple
    fingerprints: tuple
    lanes: int

    @property
    def invocations(self):
        return self.frames * len(self.character_ids)

    @property
    def groups(self):
        return (self.invocations + self.lanes - 1) // self.lanes

    def wire(self):
        return {"schema_version": 1, "kernel": "kimho_motion_frame_u32le_v1",
                "job_id": self.job_id, "frames": self.frames,
                "character_ids": list(self.character_ids), "offsets": list(self.offsets),
                "asset_keys": list(self.asset_keys), "fingerprints": list(self.fingerprints),
                "workgroup_size": [self.lanes, 1, 1], "group_counts": [self.groups, 1, 1],
                "active_invocations": self.invocations, "output_bytes": self.invocations * 4}


def _commands(compact, dispatch_plan, lanes, max_output_bytes, max_job_bindings):
    if (type(lanes) is not int or lanes not in (4, 8, 16, 32, 64, 128, 256)
            or type(max_output_bytes) is not int or not 1 <= max_output_bytes <= 2**31):
        raise ValueError("Invalid motion GPU limits")
    expanded = expand_compact_scene_asset_animation(compact, dispatch_plan,
                                                     max_job_bindings=max_job_bindings)
    commands = []
    total_bytes = 0
    packed = dispatch_plan["render_plan"]
    for job in packed["jobs"]:
        rows = expanded["animation_jobs"].get(job["id"])
        if not rows:
            continue
        cast = tuple(c for c in packed["scenes"][job["scene_index"]]["character_ids"] if c in rows)
        cmd = _MotionCommand(job["id"], job["frames"], cast,
                             tuple(rows[c]["animation_offset_frames"] for c in cast),
                             tuple(rows[c]["asset_key"] for c in cast),
                             tuple(rows[c]["expected_sha256"] for c in cast), lanes)
        total_bytes += cmd.invocations * 4
        if total_bytes > max_output_bytes:
            raise ValueError("Motion GPU output byte budget exceeded")
        commands.append(cmd)
    return commands


def iter_motion_gpu_commands(compact, dispatch_plan, *, lanes=32,
                             max_output_bytes=32*1024*1024, max_job_bindings=65536):
    """Yield bounded immutable-snapshot kernel commands in render order."""
    for cmd in _commands(compact, dispatch_plan, lanes, max_output_bytes, max_job_bindings):
        yield cmd.wire()


def _reference(cmd):
    raw = bytearray(cmd.invocations * 4)
    count = len(cmd.offsets)
    for frame in range(cmd.frames):
        for character, base in enumerate(cmd.offsets):
            pack_into("<I", raw, (frame * count + character) * 4, base + frame)
    return bytes(raw)


def iter_motion_gpu_buffers(compact, dispatch_plan, *, submit=None, lanes=32,
                            max_output_bytes=32*1024*1024, max_job_bindings=65536):
    """Execute reference or synchronous external kernel with exact verification.

    The optional backend must return tightly packed uint32 little-endian bytes.
    Reject mismatches without silently retrying external side effects.
    """
    if submit is not None and not callable(submit):
        raise ValueError("Invalid motion GPU backend")
    commands = _commands(compact, dispatch_plan, lanes, max_output_bytes, max_job_bindings)
    for cmd in commands:
        expected = _reference(cmd)
        raw = expected if submit is None else submit(cmd.wire())
        if type(raw) is not bytes or raw != expected:
            raise ValueError("Invalid motion GPU backend buffer: " + cmd.job_id)
        yield {"job_id": cmd.job_id, "character_ids": list(cmd.character_ids),
               "frames": cmd.frames, "backend": "cpu_reference" if submit is None else "external",
               "buffer": raw}
