"""Scene-local character presentation variants with stable asset identities."""
import json
from hashlib import sha256
from .story_scene_contract import build_character_generation_requests

# Presentation variants do not silently change the persistent character's
# face, body, backend, seed, reference or authored base identity.
_VARIANT_FIELDS = frozenset(("outfit", "outfit_color", "expression", "palette", "views", "preview_profile"))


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
        data = json.dumps([cid, request], sort_keys=True, separators=(",", ":"),
                          ensure_ascii=False, allow_nan=False)
        key = "story_asset_" + sha256(data.encode("utf-8")).hexdigest()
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
