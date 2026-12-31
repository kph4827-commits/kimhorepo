import unittest
from copy import deepcopy

from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
from video_engine.story_scene_contract import build_frame_scene_contract
from video_engine.story_gpu_dispatch import build_scene_gpu_dispatch
from video_engine.story_character_assets import build_scene_character_asset_plan
from video_engine.story_asset_animation import compile_scene_asset_animation


class StoryAssetAnimationTests(unittest.TestCase):
    def setUp(self):
        self.contract = build_frame_scene_contract(["A"], [
            Scene(Shot("one", 1), ("A",)), Scene(Shot("two", 1), ("A",)),
            Scene(Shot("three", 1), ("A",))], fps=24)
        self.cid = self.contract["characters"][0]["id"]
        self.sids = [r["id"] for r in self.contract["scenes"]]
        self.designs = {self.cid: {"prompt":"original courier","outfit":"coat",
                                  "model_id":"kimho-procedural-3d","dimension":"3d"}}
        self.asset_plan = build_scene_character_asset_plan(self.contract,self.designs,
            scene_overrides={self.sids[2]:{self.cid:{"outfit":"armor"}}})
        self.ids = [s["characters"][0]["asset_id"] for s in self.asset_plan["scenes"]]
        self.dispatch = build_scene_gpu_dispatch(self.contract,resolution=(4,4),max_frames_per_dispatch=12)
        self.key = "a"*64
        self.digest = "b"*64
        self.timing = {self.key:{"schema_version":1,"unique_time_accessors":1,"time_keys_checked":2,
            "clips":[{"start_seconds":0.0,"end_seconds":3.0}],"asset_sha256":self.digest}}
        self.profiles = {self.ids[0]:{self.key:self.digest},self.ids[2]:{self.key:self.digest}}
        self.bindings = {self.sids[0]:{self.cid:{"asset_key":self.key,"animation_offset_frames":0}},
                         self.sids[1]:{self.cid:{"asset_key":self.key,"continue_previous":True}},
                         self.sids[2]:{self.cid:{"asset_key":self.key,"animation_offset_frames":0}}}

    def compile(self, **kwargs):
        opts = dict(animation_bindings=self.bindings,animation_asset_timing=self.timing,
                    design_motion_profiles=self.profiles)
        opts.update(kwargs)
        return compile_scene_asset_animation(self.contract,self.asset_plan,self.dispatch,**opts)

    def test_offsets_and_fingerprints_across_exact_assets(self):
        p = self.compile()
        jobs = self.dispatch["render_plan"]["jobs"]
        rows = [p["animation_jobs"][j["id"]][self.cid] for j in jobs]
        self.assertEqual([r["animation_offset_frames"] for r in rows],[0,12,24,36,0,12])
        self.assertTrue(all(r["expected_sha256"]==self.digest for r in rows))
        self.assertEqual([r["asset_ids"][0] for r in p["scene_asset_bindings"]["scenes"]],self.ids)

    def test_reject_unverified_variant_even_with_valid_motion(self):
        with self.assertRaisesRegex(ValueError,"not verified for"):
            self.compile(design_motion_profiles={self.ids[0]:{self.key:self.digest}})

    def test_reject_changed_asset_continuation(self):
        b = deepcopy(self.bindings)
        b[self.sids[2]][self.cid]={"asset_key":self.key,"continue_previous":True}
        with self.assertRaisesRegex(ValueError,"matching presentation asset"):
            self.compile(animation_bindings=b)

    def test_reject_fingerprint_drift_and_clip_overrun(self):
        with self.assertRaisesRegex(ValueError,"fingerprint differs"):
            self.compile(design_motion_profiles={self.ids[0]:{self.key:"c"*64}})
        t = deepcopy(self.timing)
        t[self.key]["clips"][0]["end_seconds"]=1.0
        with self.assertRaisesRegex(ValueError,"exceeds clip length"):
            self.compile(animation_asset_timing=t)

    def test_budgets_and_original_inputs_unchanged(self):
        original = deepcopy((self.contract,self.asset_plan,self.dispatch,self.bindings,self.timing,self.profiles))
        self.compile()
        self.assertEqual(original,(self.contract,self.asset_plan,self.dispatch,self.bindings,self.timing,self.profiles))
        for k in ("max_job_bindings","max_motion_links"):
            with self.subTest(k=k), self.assertRaisesRegex(ValueError,"budget exceeded"):
                self.compile(**{k:1})

    def test_reject_null_scene_binding(self):
        b = deepcopy(self.bindings)
        b[self.sids[0]] = None
        with self.assertRaisesRegex(ValueError, "character mapping"):
            self.compile(animation_bindings=b)

    def test_reject_altered_asset_catalog(self):
        self.asset_plan["assets"][self.ids[0]]["request"]["prompt"]="changed"
        with self.assertRaisesRegex(ValueError,"fingerprint mismatch"):
            self.compile()
