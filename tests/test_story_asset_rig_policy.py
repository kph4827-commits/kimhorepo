import unittest
from copy import deepcopy

import test_story_asset_animation as fixtures
from video_engine.story_animation_transport import (
    compile_compact_scene_asset_animation, expand_compact_scene_asset_animation)


class StoryAssetRigPolicyTests(unittest.TestCase):
    def setUp(self):
        self.f = fixtures.StoryAssetAnimationTests()
        self.f.setUp()
        f = self.f
        self.timing = deepcopy(f.timing)
        skin0 = {"skin_index":0,"channels":{"rotation":[1]}}
        skin1 = {"skin_index":1,"channels":{"rotation":[4]}}
        self.timing[f.key].update({
            "clip_channel_paths":[["rotation"]],
            "clip_channel_nodes":[{"rotation":[1,4]}],
            "clip_joint_channel_nodes":[{"rotation":[1,4]}],
            "clip_skin_joint_channel_nodes":[[skin0,skin1]],
            "verified_skin_mesh_nodes":[{"skin_index":0,"mesh_node_ids":[0,2]},
                                        {"skin_index":1,"mesh_node_ids":[3]}]})
        self.policies = {
            f.ids[0]:{"paths":["rotation"],"joint_channels":{"rotation":[1]},
                      "skin_joint_channels":[{**skin0,"mesh_node_ids":[0,2]}]},
            f.ids[2]:{"paths":["rotation"],"joint_channels":{"rotation":[4]},
                      "skin_joint_channels":[{**skin1,"mesh_node_ids":[3]}]}}

    def compile(self, **options):
        opts = dict(animation_asset_timing=self.timing,design_rig_policies=self.policies)
        opts.update(options)
        return self.f.compile(**opts)

    def test_variant_specific_rigs_compact_roundtrip(self):
        f = self.f
        start = deepcopy((self.policies,self.timing,f.bindings))
        expanded = self.compile()
        compact = compile_compact_scene_asset_animation(f.contract,f.asset_plan,f.dispatch,
            animation_bindings=f.bindings,animation_asset_timing=self.timing,
            design_motion_profiles=f.profiles,design_rig_policies=self.policies)
        self.assertEqual(expand_compact_scene_asset_animation(compact,f.dispatch),expanded)
        self.assertEqual(expanded,f.compile())
        self.assertEqual(start,(self.policies,self.timing,f.bindings))

    def test_same_motion_does_not_authorize_wrong_skin_or_mesh(self):
        f = self.f
        for key, value, error in [
            ("skin_joint_channels",[{"skin_index":0,"channels":{"rotation":[4]}}],"skin joint channels"),
            ("skin_joint_channels",[{"skin_index":1,"channels":{"rotation":[4]},"mesh_node_ids":[0]}],"skin mesh nodes"),
            ("joint_channels",{"rotation":[8]},"joint channels"),
            ("paths",["scale"],"animation paths"),
        ]:
            with self.subTest(key=key,value=value):
                policy = deepcopy(self.policies)
                policy[f.ids[2]][key] = value
                with self.assertRaisesRegex(ValueError,"Missing required scene "+error):
                    self.compile(design_rig_policies=policy)

    def test_missing_or_unused_active_policy(self):
        f = self.f
        with self.assertRaisesRegex(ValueError,"Missing active presentation"):
            self.compile(design_rig_policies={f.ids[0]:self.policies[f.ids[0]]})
        binding=deepcopy(f.bindings)
        del binding[f.sids[2]]
        with self.assertRaisesRegex(ValueError,"Unused presentation"):
            self.compile(animation_bindings=binding)

    def test_policy_fields_and_missing_verified_metadata(self):
        f = self.f
        for bad in ({"paths":["rotation"]},{"joint_channels":None},{"skin_joint_channels":[]},
                    {"joint_channels":{"rotation":[1]},"unsupported":True}):
            policy = deepcopy(self.policies)
            policy[f.ids[0]]=bad
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                self.compile(design_rig_policies=policy)
        timing=deepcopy(self.timing)
        del timing[f.key]["verified_skin_mesh_nodes"]
        with self.assertRaisesRegex(ValueError,"Missing required scene skin mesh nodes"):
            self.compile(animation_asset_timing=timing)
