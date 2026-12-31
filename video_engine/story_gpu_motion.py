"""Kimho GPU motion-index kernel handoff and CPU reference implementation.

Each linear invocation writes one uint32 animation frame index. Padded lanes
must perform no writes. Output is frame-major, then animated character order.
This contract is suitable for a future independent compute/RTL backend; it
does not implement skinning, rasterization or a physical GPU.
"""
from dataclasses import dataclass
from struct import Struct, pack_into

from .story_animation_transport import _validate_compact_motion_transport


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
    packed, catalog, motions, _ = _validate_compact_motion_transport(
        compact, dispatch_plan, max_job_bindings=max_job_bindings)
    # Snapshot immutable shared metadata once per scene. No expanded job
    # dictionaries, and every callback sees the same original command plan.
    scene_commands = []
    for scene, rows in zip(packed["scenes"], motions):
        cast = tuple(c for c in scene["character_ids"] if c in rows)
        scene_commands.append((cast, tuple(rows[c][1] for c in cast),
                               tuple(catalog[rows[c][0]][0] for c in cast),
                               tuple(catalog[rows[c][0]][1] for c in cast)))
    commands = []
    total_bytes = 0
    for job in packed["jobs"]:
        cast, bases, keys, fingerprints = scene_commands[job["scene_index"]]
        if not cast:
            continue
        local = job["scene_start_frame"]
        cmd = _MotionCommand(job["id"], job["frames"], cast,
                             tuple(base + local for base in bases), keys, fingerprints, lanes)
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
    if count >= 8:
        # One little-endian struct operation per frame, not per character.
        row = Struct("<" + "I" * count)
        for frame in range(cmd.frames):
            row.pack_into(raw, frame * row.size, *(base + frame for base in cmd.offsets))
    else:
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
