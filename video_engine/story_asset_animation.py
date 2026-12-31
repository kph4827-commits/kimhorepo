"""Bind authored animation clips to exact character presentation assets.

This is a story-to-renderer contract; it neither loads a GLB nor executes a
physical GPU. Motion fingerprints come from the verified asset inspector.
"""
from .story_character_assets import compile_scene_asset_dispatch_bindings
from .story_scene_contract import bind_scene_expression_jobs, unpack_scene_render_plan


def _hex_digest(value):
    return isinstance(value, str) and len(value) == 64 and all(c in "0123456789abcdef" for c in value)


def compile_scene_asset_animation(contract, asset_plan, dispatch_plan, *,
                                  animation_bindings, animation_asset_timing,
                                  design_motion_profiles, design_rig_policies=None,
                                  max_motion_links=4096,
                                  max_job_bindings=65536):
    """Compile motion jobs only when the exact design asset permits the clip.

    design_motion_profiles maps design asset ID -> {motion asset key: SHA256}.
    The matching SHA256 must also be present in the upstream verified timing
    metadata. A continuation cannot cross a changed presentation asset,
    even when the same clip appears in both profiles; an explicit offset
    starts that changed asset. All resource budgets are checked before the
    existing timing compiler allocates per-job binding maps.
    When design_rig_policies is supplied, every actively animated design
    asset must have a policy (and unused policies are rejected). Per-design
    paths, joint_channels, and skin_joint_channels bind to the exact variant
    instead of a character-wide default. Existing timing validators enforce
    channel coverage, skin membership and optional mesh-node membership.
    """
    for limit, name in ((max_motion_links, "motion link"), (max_job_bindings, "job binding")):
        if type(limit) is not int or not 1 <= limit <= 65536:
            raise ValueError("Invalid " + name + " budget")
    scene_assets = compile_scene_asset_dispatch_bindings(asset_plan, dispatch_plan)
    assets = asset_plan["assets"]
    packed = dispatch_plan["render_plan"]
    if (not isinstance(design_motion_profiles, dict) or not design_motion_profiles
            or set(design_motion_profiles)-assets.keys()
            or not isinstance(animation_asset_timing, dict)
            or not 1 <= len(animation_asset_timing) <= 4096):
        raise ValueError("Invalid design motion profiles")
    links = 0
    for aid, profile in design_motion_profiles.items():
        if (assets[aid]["request"].get("dimension") != "3d" or not isinstance(profile, dict)
                or not profile or len(profile) > max_motion_links):
            raise ValueError("Invalid 3D design motion profile")
        links += len(profile)
        if links > max_motion_links:
            raise ValueError("Motion link budget exceeded")
        for key, digest in profile.items():
            if not _hex_digest(key) or not _hex_digest(digest):
                raise ValueError("Invalid motion profile fingerprint")
            timing = animation_asset_timing.get(key)
            if not isinstance(timing, dict) or timing.get("asset_sha256") != digest:
                raise ValueError("Motion profile fingerprint differs from verified timing")

    by_scene = {
        row["scene_id"]: dict(zip(gpu["character_ids"], row["asset_ids"]))
        for row, gpu in zip(scene_assets["scenes"], packed["scenes"])
    }
    if (not isinstance(animation_bindings, dict) or not animation_bindings
            or set(animation_bindings)-by_scene.keys()):
        raise ValueError("Invalid asset animation scene mapping")
    if design_rig_policies is not None:
        if (not isinstance(design_rig_policies, dict) or not design_rig_policies
                or set(design_rig_policies)-design_motion_profiles.keys()):
            raise ValueError("Invalid design rig policies")
        for policy in design_rig_policies.values():
            if (not isinstance(policy, dict) or set(policy)-{"paths", "joint_channels", "skin_joint_channels"}
                    or not ({"joint_channels", "skin_joint_channels"} & policy.keys())):
                raise ValueError("Invalid design rig policy fields")
    active_assets = set()
    rig_paths, rig_joints, rig_skins = {}, {}, {}
    prior = {}
    for row in scene_assets["scenes"]:
        sid = row["scene_id"]
        if sid not in animation_bindings:
            prior = {}
            continue
        authored = animation_bindings[sid]
        if (not isinstance(authored, dict) or not authored
                or set(authored)-by_scene[sid].keys()):
            raise ValueError("Invalid asset animation character mapping")
        active = {}
        for cid, binding in authored.items():
            aid = by_scene[sid][cid]
            if (not isinstance(binding, dict) or not _hex_digest(binding.get("asset_key"))
                    or binding["asset_key"] not in design_motion_profiles.get(aid, {})):
                raise ValueError("Motion is not verified for this character presentation asset")
            if binding.get("continue_previous") is True and prior.get(cid) != aid:
                raise ValueError("Motion continuation requires adjacent matching presentation asset")
            active[cid] = aid
            if design_rig_policies is not None:
                active_assets.add(aid)
                policy = design_rig_policies.get(aid)
                if policy is None:
                    raise ValueError("Missing active presentation rig policy")
                for key, target in (("paths", rig_paths), ("joint_channels", rig_joints),
                                    ("skin_joint_channels", rig_skins)):
                    if key in policy:
                        target.setdefault(sid, {})[cid] = policy[key]
        prior = active
    if design_rig_policies is not None and active_assets != design_rig_policies.keys():
        raise ValueError("Unused presentation rig policy")

    # Count only animated characters in each packed job, before expanding.
    count = 0
    for job in packed["jobs"]:
        sid = packed["scenes"][job["scene_index"]]["scene_id"]
        count += len(animation_bindings.get(sid, {}))
        if count > max_job_bindings:
            raise ValueError("Animation job binding budget exceeded")

    # The legacy compiler uses requests for membership for animation-only
    # jobs. Exact variant authorization has already been enforced above.
    requests = {entry["character_id"]: entry["request"] for entry in assets.values()}
    result = bind_scene_expression_jobs(
        contract, unpack_scene_render_plan(packed), requests, {},
        animation_bindings=animation_bindings,
        animation_asset_timing=animation_asset_timing,
        require_animation_fingerprint=True,
        required_scene_animation_paths=rig_paths or None,
        required_scene_joint_channels=rig_joints or None,
        required_scene_skin_joint_channels=rig_skins or None,
    )
    return {"schema_version": 1, "type": "kimho_scene_asset_animation",
            "fps": result["fps"], "frames": result["frames"],
            "scene_asset_bindings": scene_assets,
            "animation_jobs": result["animation_jobs"]}
