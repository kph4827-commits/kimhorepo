"""Scene-local character presentation variants with stable asset identities."""
import json
from hashlib import sha256
from .story_scene_contract import build_character_generation_requests

# Presentation variants do not silently change the persistent character's
# face, body, backend, seed, reference or authored base identity.
_VARIANT_FIELDS = frozenset(("outfit", "outfit_color", "expression", "palette", "views", "preview_profile"))


def _asset_key(cid, request):
    data = json.dumps([cid, request], sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False)
    return "story_asset_" + sha256(data.encode("utf-8")).hexdigest()


def build_scene_character_asset_plan(contract, designs, *, scene_overrides=None,
                                     project_seed=0, max_assets=4096):
    """Compile and deduplicate procedural character requests across scenes.

    Overrides are local to the named scene, not inherited by later scenes.
    Every asset keeps the persistent character ID and original derived seed.
    No images or meshes are generated. Asset IDs identify the exact normalized
    request, not visually verified equivalence of different prompts.
    """
    if type(max_assets) is not int or not 1 <= max_assets <= 65536:
        raise ValueError("Invalid character asset budget")
    base = build_character_generation_requests(contract, designs, project_seed=project_seed)
    scenes = contract["scenes"]
    chars = {c["id"]: c for c in contract["characters"]}
    overrides = {} if scene_overrides is None else scene_overrides
    if not isinstance(overrides, dict) or len(overrides) > len(scenes):
        raise ValueError("Invalid scene character overrides")
    cast_by_scene = {}
    for scene in scenes:
        sid = scene.get("id")
        if not isinstance(sid, str) or not sid or sid in cast_by_scene:
            raise ValueError("Invalid character asset scene identity")
        cast_by_scene[sid] = set(scene["character_ids"])
    if set(overrides)-cast_by_scene.keys():
        raise ValueError("Unknown character asset scene")
    for sid, changes in overrides.items():
        if (not isinstance(changes, dict) or set(changes)-cast_by_scene[sid]
                or any(not isinstance(change, dict) or set(change)-_VARIANT_FIELDS
                       for change in changes.values())):
            raise ValueError("Invalid scene presentation override")

    assets = {}
    scene_rows = []
    base_keys = {}

    def intern(cid, request):
        key = _asset_key(cid, request)
        if key not in assets:
            if len(assets) >= max_assets:
                raise ValueError("Character asset budget exceeded")
            assets[key] = {"id": key, "character_id": cid, "request": request}
        return key

    for scene in scenes:
        sid = scene["id"]
        changes = overrides.get(sid, {})
        bindings = []
        for cid in scene["character_ids"]:
            if not changes.get(cid):
                if cid not in base_keys:
                    base_keys[cid] = intern(cid, base[cid])
                key = base_keys[cid]
            else:
                # Reuse the existing request validator/compiler; the reduced
                # cast is sufficient because only one presentation changes.
                single = {"schema_version": 1, "type": "kimho_scene_contract",
                          "characters": [chars[cid]], "scenes": [{"character_ids": [cid]}]}
                effective = {**designs[cid], **changes[cid]}
                request = build_character_generation_requests(
                    single, {cid: effective}, project_seed=project_seed)[cid]
                key = intern(cid, request)
            bindings.append({"character_id": cid, "asset_id": key})
        scene_rows.append({"scene_id": sid, "characters": bindings})
    return {"schema_version": 1, "type": "kimho_scene_character_assets",
            "assets": assets, "scenes": scene_rows}


def compile_scene_asset_dispatch_bindings(asset_plan, dispatch_plan, *,
                                          max_assets=4096, max_bindings=65536):
    """Validate exact asset/request identity and bind to the GPU scene index.

    Return one compact binding row per GPU scene, never one per job.
    The caller retains the original asset catalog and GPU dispatch plan;
    this descriptor carries only immutable scene/character/asset references.
    Hashes verify consistency, not authorization or actual visual quality.
    """
    from .story_gpu_dispatch import validate_scene_gpu_dispatch
    for value, limit in ((max_assets, 65536), (max_bindings, 65536)):
        if type(value) is not int or not 1 <= value <= limit:
            raise ValueError("Invalid scene asset binding budget")
    validate_scene_gpu_dispatch(dispatch_plan)
    if (not isinstance(asset_plan, dict) or type(asset_plan.get("schema_version")) is not int
            or asset_plan["schema_version"] != 1
            or asset_plan.get("type") != "kimho_scene_character_assets"):
        raise ValueError("Invalid character asset plan")
    assets, scenes = asset_plan.get("assets"), asset_plan.get("scenes")
    gpu_scenes = dispatch_plan["render_plan"]["scenes"]
    if (not isinstance(assets, dict) or len(assets) > max_assets
            or not isinstance(scenes, list) or len(scenes) != len(gpu_scenes)):
        raise ValueError("Invalid character asset plan bounds")
    # Verify each catalog item exactly once, even if shared by many jobs.
    for key, entry in assets.items():
        if (not isinstance(key, str) or not isinstance(entry, dict)
                or set(entry) != {"id", "character_id", "request"} or entry["id"] != key
                or not isinstance(entry["character_id"], str) or not entry["character_id"]
                or not isinstance(entry["request"], dict)):
            raise ValueError("Invalid character asset catalog entry")
        try:
            expected = _asset_key(entry["character_id"], entry["request"])
        except (TypeError, ValueError, OverflowError, RecursionError) as exc:
            raise ValueError("Noncanonical character asset request") from exc
        if key != expected:
            raise ValueError("Character asset request fingerprint mismatch")
    rows = {}
    used = set()
    count = 0
    for row in scenes:
        if (not isinstance(row, dict) or not isinstance(row.get("scene_id"), str)
                or not row["scene_id"] or row["scene_id"] in rows
                or not isinstance(row.get("characters"), list) or len(row["characters"]) > 128):
            raise ValueError("Invalid scene asset binding")
        cast = {}
        for ref in row["characters"]:
            if (not isinstance(ref, dict) or set(ref) != {"character_id", "asset_id"}
                    or not isinstance(ref["character_id"], str)
                    or not isinstance(ref["asset_id"], str) or ref["character_id"] in cast
                    or ref["asset_id"] not in assets
                    or assets[ref["asset_id"]]["character_id"] != ref["character_id"]):
                raise ValueError("Invalid character asset reference")
            count += 1
            if count > max_bindings:
                raise ValueError("Scene asset binding budget exceeded")
            cast[ref["character_id"]] = ref["asset_id"]
            used.add(ref["asset_id"])
        rows[row["scene_id"]] = cast
    if used != assets.keys():
        raise ValueError("Unreferenced character asset")
    result = []
    for index, scene in enumerate(gpu_scenes):
        sid, characters = scene["scene_id"], scene.get("character_ids")
        refs = rows.get(sid)
        if (refs is None or not isinstance(characters, list)
                or any(not isinstance(cid, str) for cid in characters)
                or len(set(characters)) != len(characters) or set(characters) != refs.keys()):
            raise ValueError("GPU scene and character asset cast mismatch")
        result.append({"scene_index": index, "scene_id": sid,
                       "asset_ids": [refs[cid] for cid in characters]})
    return {"schema_version": 1, "type": "kimho_gpu_scene_asset_bindings",
            "scenes": result}
