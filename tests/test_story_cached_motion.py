import hashlib
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

import test_story_asset_animation as fixtures
from video_engine.story_cached_motion import (
    verified_cached_motion_timing, compile_cached_scene_asset_animation)
from video_engine.story_animation_transport import expand_compact_scene_asset_animation


class StoryCachedMotionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.f = fixtures.StoryAssetAnimationTests()
        self.f.setUp()
        f = self.f
        self.asset = Path(self.temp.name)/"character.glb"
        # Byte-level unit fixture only; real inspected GLB is in integration test.
        self.asset.write_bytes(b"fixture bytes")
        digest = hashlib.sha256(self.asset.read_bytes()).hexdigest()
        self.timing = deepcopy(f.timing[f.key])
        self.timing["asset_sha256"] = digest
        self.bundle = {"cache_key":f.key,"manifest":{"cache_key":f.key,
            "assets":{"character.glb":{"bytes":self.asset.stat().st_size,"sha256":digest}}},
            "assets":{"character.glb":self.asset},
            "glb_capabilities":{"animation_timing":self.timing}}
        self.profiles = {aid:{f.key:digest} for aid in f.profiles}

    def test_compiles_and_isolates_verified_timing(self):
        f = self.f
        result = verified_cached_motion_timing([self.bundle])
        result[f.key]["clips"][0]["end_seconds"]=0
        self.assertEqual(self.timing["clips"][0]["end_seconds"],3)
        compact = compile_cached_scene_asset_animation(f.contract,f.asset_plan,f.dispatch,
            verified_bundles=[self.bundle],animation_bindings=f.bindings,design_motion_profiles=self.profiles)
        expected = f.compile(animation_asset_timing={f.key:self.timing},design_motion_profiles=self.profiles)
        self.assertEqual(expand_compact_scene_asset_animation(compact,f.dispatch),expected)

    def test_same_size_tampering_and_truncation(self):
        original = self.asset.read_bytes()
        self.asset.write_bytes(b"X"+original[1:])
        with self.assertRaisesRegex(ValueError,"fingerprint mismatch"):
            verified_cached_motion_timing([self.bundle])
        self.asset.write_bytes(original[:-1])
        with self.assertRaisesRegex(ValueError,"size mismatch"):
            verified_cached_motion_timing([self.bundle])

    def test_budget_duplicates_and_metadata_mismatch(self):
        with self.assertRaisesRegex(ValueError,"byte budget"):
            verified_cached_motion_timing([self.bundle],max_total_bytes=1)
        with self.assertRaisesRegex(ValueError,"duplicate"):
            verified_cached_motion_timing([self.bundle,self.bundle])
        bad = deepcopy(self.bundle)
        bad["glb_capabilities"]["animation_timing"]["asset_sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"fingerprint"):
            verified_cached_motion_timing([bad])

    def test_reject_symlink_and_direct_timing_injection(self):
        alias = self.asset.with_name("alias.glb")
        alias.symlink_to(self.asset)
        bad = deepcopy(self.bundle)
        bad["assets"]["character.glb"] = alias
        with self.assertRaisesRegex(ValueError,"GLB path"):
            verified_cached_motion_timing([bad])
        bad["assets"]["character.glb"] = self.asset.with_name("missing.glb")
        with self.assertRaisesRegex(ValueError,"GLB path"):
            verified_cached_motion_timing([bad])
        f=self.f
        with self.assertRaisesRegex(ValueError,"must come from"):
            compile_cached_scene_asset_animation(f.contract,f.asset_plan,f.dispatch,
                verified_bundles=[self.bundle],animation_asset_timing={})
