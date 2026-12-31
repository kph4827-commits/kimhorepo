"""Bridge trusted asset-cache inspector results into story motion timing.

Recheck each unique GLB's actual bounded bytes once before using its timing.
This verifies fingerprint consistency, not the authenticity of untrusted
metadata; callers must obtain bundles from the project's verified inspector.
The later renderer must independently check the same expected digest.
"""
import hashlib
import os
import stat
from copy import deepcopy
from pathlib import Path

from .story_asset_animation import _hex_digest
from .story_animation_transport import compile_compact_scene_asset_animation


def verified_cached_motion_timing(bundles, *, max_total_bytes=64*1024*1024):
    if (type(max_total_bytes) is not int or not 1 <= max_total_bytes <= 2**31
            or not isinstance(bundles, (tuple,list)) or not 1 <= len(bundles) <= 4096):
        raise ValueError("Invalid cached motion budget or bundles")
    result = {}
    remaining = max_total_bytes
    for bundle in bundles:
        if not isinstance(bundle, dict):
            raise ValueError("Invalid cached motion bundle")
        key = bundle.get("cache_key")
        manifest, paths = bundle.get("manifest"), bundle.get("assets")
        capabilities = bundle.get("glb_capabilities")
        if (not _hex_digest(key) or key in result
                or not isinstance(manifest, dict) or manifest.get("cache_key") != key
                or not isinstance(manifest.get("assets"), dict)
                or not isinstance(paths, dict) or not isinstance(capabilities, dict)):
            raise ValueError("Invalid or duplicate cached motion identity")
        entry = manifest["assets"].get("character.glb")
        timing = capabilities.get("animation_timing")
        path = paths.get("character.glb")
        if (not isinstance(entry, dict) or not _hex_digest(entry.get("sha256"))
                or type(entry.get("bytes")) is not int or entry["bytes"] < 1
                or not isinstance(timing, dict) or timing.get("asset_sha256") != entry["sha256"]
                or not isinstance(path, (str,Path))):
            raise ValueError("Missing verified cached motion fingerprint")
        size = entry["bytes"]
        if size > remaining:
            raise ValueError("Cached motion byte budget exceeded")
        target = Path(path)
        digest = hashlib.sha256()
        try:
            if target.suffix != ".glb" or target.is_symlink() or not target.is_file():
                raise ValueError("Invalid cached motion GLB path")
            with target.open("rb") as source:
                before = os.fstat(source.fileno())
                if not stat.S_ISREG(before.st_mode) or before.st_size != size:
                    raise ValueError("Cached motion GLB size mismatch")
                left = size
                while left:
                    block = source.read(min(left,65536))
                    if not block:
                        raise ValueError("Truncated cached motion GLB")
                    digest.update(block)
                    left -= len(block)
                if source.read(1):
                    raise ValueError("Cached motion GLB grew while reading")
                after = os.fstat(source.fileno())
                if (before.st_size,before.st_mtime_ns,before.st_ctime_ns) != (
                    after.st_size,after.st_mtime_ns,after.st_ctime_ns):
                    raise ValueError("Cached motion GLB changed while reading")
        except OSError as exc:
            raise ValueError("Cannot read cached motion GLB") from exc
        if digest.hexdigest() != entry["sha256"]:
            raise ValueError("Cached motion GLB fingerprint mismatch")
        remaining -= size
        result[key] = deepcopy(timing)
    return result


def compile_cached_scene_asset_animation(contract, asset_plan, dispatch_plan, *,
                                          verified_bundles, max_cached_bytes=64*1024*1024,
                                          **options):
    """Compile compact motion only after verifying actual inspector asset bytes."""
    if "animation_asset_timing" in options:
        raise ValueError("Cached motion timing must come from verified bundles")
    timing = verified_cached_motion_timing(verified_bundles,max_total_bytes=max_cached_bytes)
    return compile_compact_scene_asset_animation(contract,asset_plan,dispatch_plan,
                                                 animation_asset_timing=timing,**options)
