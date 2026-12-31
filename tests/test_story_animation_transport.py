import json
import unittest
from copy import deepcopy

import test_story_asset_animation as fixtures
from video_engine.story_animation_transport import (
    compile_compact_scene_asset_animation, expand_compact_scene_asset_animation)
from video_engine.story_gpu_dispatch import build_scene_gpu_dispatch


class StoryAnimationTransportTests(unittest.TestCase):
    def setUp(self):
        self.f = fixtures.StoryAssetAnimationTests()
        self.f.setUp()

    def compact(self, **options):
        f = self.f
        opts = dict(animation_bindings=f.bindings, animation_asset_timing=f.timing,
                    design_motion_profiles=f.profiles)
        opts.update(options)
        return compile_compact_scene_asset_animation(f.contract, f.asset_plan, f.dispatch, **opts)

    def expand(self, compact, **options):
        return expand_compact_scene_asset_animation(compact, self.f.dispatch, **options)

    def test_identical_roundtrip_and_transport_reduction(self):
        compact = self.compact()
        expanded = self.f.compile()
        self.assertEqual(self.expand(compact), expanded)
        self.assertEqual(len(compact["motion_catalog"]), 1)
        size = lambda value: len(json.dumps(value, separators=(",", ":")).encode())
        self.assertLess(size(compact), size(expanded))
        print("Motion payload: %d -> %d bytes" % (size(expanded), size(compact)))

    def test_sparse_scenes_and_independent_outputs(self):
        f = self.f
        b = deepcopy(f.bindings)
        del b[f.sids[1]]
        compact = self.compact(animation_bindings=b)
        expected = f.compile(animation_bindings=b)
        self.assertEqual(self.expand(compact), expected)
        result = self.expand(compact)
        result["scene_asset_bindings"]["scenes"][0]["asset_ids"].clear()
        self.assertEqual(self.expand(compact), expected)

    def test_reject_changed_dispatch_even_with_identical_fps_frames(self):
        f = self.f
        other = build_scene_gpu_dispatch(f.contract, resolution=(4,4), max_frames_per_dispatch=8)
        with self.assertRaisesRegex(ValueError, "dispatch mismatch"):
            expand_compact_scene_asset_animation(self.compact(), other)

    def test_reject_bad_catalog_and_scene_descriptors(self):
        for change, regex in [
            (lambda c: c["motion_catalog"].append(c["motion_catalog"][0]), "fingerprint"),
            (lambda c: c["motion_catalog"].append(["c"*64,"d"*64]), "Unreferenced"),
            (lambda c: c["scene_motions"][0].update({"unknown":[0,0]}), "animated cast"),
            (lambda c: c["scene_motions"][0][self.f.cid].__setitem__(0,True), "motion descriptor"),
            (lambda c: c["scene_asset_bindings"]["scenes"][0]["asset_ids"].__setitem__(0,"bogus"), "scene assets"),
        ]:
            with self.subTest(regex=regex):
                c = self.compact()
                change(c)
                with self.assertRaisesRegex(ValueError, regex):
                    self.expand(c)

    def test_reject_budget_and_offset_overflow(self):
        with self.assertRaisesRegex(ValueError, "budget exceeded"):
            self.expand(self.compact(), max_job_bindings=5)
        compact = self.compact()
        compact["scene_motions"][0][self.f.cid][1] = 100000
        with self.assertRaisesRegex(ValueError, "bounds"):
            self.expand(compact)
