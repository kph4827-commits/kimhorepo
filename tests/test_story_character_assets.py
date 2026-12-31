import json
import unittest
from copy import deepcopy

from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
from video_engine.story_scene_contract import build_scene_contract, build_character_generation_requests
from video_engine.story_character_assets import build_scene_character_asset_plan


class StoryCharacterAssetTests(unittest.TestCase):
    def setUp(self):
        self.contract = build_scene_contract(
            ["A", "B"], [Scene(Shot("one",1), ("A","B")),
                         Scene(Shot("two",1), ("A",)),
                         Scene(Shot("three",1), ("A","B")),
                         Scene(Shot("four",1), ("A",))])
        self.a, self.b = [x["id"] for x in self.contract["characters"]]
        self.sids = [s["id"] for s in self.contract["scenes"]]
        self.designs = {self.a: {"prompt":"original courier","outfit":"coat",
                                "model_id":"kimho-procedural-3d","dimension":"3d"},
                        self.b: {"prompt":"original engineer"}}

    def test_local_override_reuse_and_reversion(self):
        p = build_scene_character_asset_plan(self.contract,self.designs,project_seed=19,
            scene_overrides={self.sids[1]:{self.a:{"outfit":"armor"}},
                             self.sids[3]:{self.a:{"outfit":"armor"}}})
        self.assertEqual(len(p["assets"]),3)
        a0,a1,a2,a3 = [s["characters"][0]["asset_id"] for s in p["scenes"]]
        self.assertEqual(a0,a2)
        self.assertEqual(a1,a3)
        self.assertNotEqual(a0,a1)
        a,b = p["assets"][a0],p["assets"][a1]
        self.assertEqual(a["character_id"],b["character_id"])
        self.assertEqual(a["request"]["seed"],b["request"]["seed"])
        self.assertIn("armor",b["request"]["prompt"])

    def test_same_normalized_request_deduplicates(self):
        baseline = build_scene_character_asset_plan(self.contract,self.designs)
        result = build_scene_character_asset_plan(self.contract,self.designs,
            scene_overrides={self.sids[1]:{self.a:{"outfit":" coat ","views":["back","side","front"]}}})
        self.assertEqual(baseline,result)
        self.assertEqual(result,json.loads(json.dumps(result)))

    def test_invalid_scene_cast_and_identity_overrides(self):
        for mapping in ({"unknown":{self.a:{"outfit":"armor"}}},
                        {self.sids[1]:{self.b:{"outfit":"armor"}}},
                        {self.sids[0]:{self.a:{"seed":5}}},
                        {self.sids[0]:{self.a:{"face":"new face"}}}):
            with self.subTest(mapping=mapping), self.assertRaises(ValueError):
                build_scene_character_asset_plan(self.contract,self.designs,scene_overrides=mapping)

    def test_asset_budget_and_compiler_validation(self):
        with self.assertRaisesRegex(ValueError,"asset budget"):
            build_scene_character_asset_plan(self.contract,self.designs,max_assets=2,
                scene_overrides={self.sids[1]:{self.a:{"outfit":"armor"}}})
        with self.assertRaisesRegex(ValueError,"preview profile"):
            build_scene_character_asset_plan(self.contract,self.designs,
                scene_overrides={self.sids[1]:{self.a:{"preview_profile":{"resolution":[3,5]}}}})

    def test_base_requests_match_existing_compiler_and_no_mutation(self):
        before = deepcopy((self.contract,self.designs))
        p = build_scene_character_asset_plan(self.contract,self.designs,project_seed=22)
        requests = build_character_generation_requests(self.contract,self.designs,project_seed=22)
        self.assertEqual({v["character_id"]:v["request"] for v in p["assets"].values()},requests)
        self.assertEqual((self.contract,self.designs),before)

    def test_asset_plan_integrates_with_scene_gpu_timeline(self):
        from video_engine.story_scene_contract import build_frame_scene_contract
        from video_engine.story_gpu_dispatch import build_scene_gpu_dispatch
        from video_engine.story_gpu_runtime import iter_scene_tag_buffers
        frame_contract = build_frame_scene_contract(["A","B"],
            [Scene(Shot("one",1),("A","B")),Scene(Shot("two",1),("A",)),
             Scene(Shot("three",1),("A","B")),Scene(Shot("four",1),("A",))],fps=24)
        p = build_scene_character_asset_plan(frame_contract,self.designs,
            scene_overrides={self.sids[1]:{self.a:{"outfit":"armor"}}})
        asset_scenes = {s["scene_id"]:s for s in p["scenes"]}
        jobs = build_scene_gpu_dispatch(frame_contract,resolution=(4,4),max_frames_per_dispatch=8)
        outputs = list(iter_scene_tag_buffers(jobs))
        self.assertEqual(sum(row["frames"] for row in outputs),96)
        for row in outputs:
            scene = asset_scenes[row["scene_id"]]
            self.assertTrue(all(b["asset_id"] in p["assets"] for b in scene["characters"]))
            self.assertEqual(len(row["buffer"]),row["frames"]*4*4*4)
        self.assertEqual(len(p["assets"]),3)

    def test_compact_gpu_asset_bindings_keep_cast_order(self):
        from video_engine.story_character_assets import compile_scene_asset_dispatch_bindings
        from video_engine.story_scene_contract import build_frame_scene_contract
        from video_engine.story_gpu_dispatch import build_scene_gpu_dispatch
        c = build_frame_scene_contract(["A","B"],
            [Scene(Shot("one",1),("A","B")),Scene(Shot("two",1),("A",)),
             Scene(Shot("three",1),("A","B")),Scene(Shot("four",1),("A",))],fps=24)
        p = build_scene_character_asset_plan(c,self.designs,
            scene_overrides={self.sids[1]:{self.a:{"outfit":"armor"}}})
        g = build_scene_gpu_dispatch(c,resolution=(4,4),max_frames_per_dispatch=4)
        bound = compile_scene_asset_dispatch_bindings(p,g)
        self.assertEqual(len(bound["scenes"]),4)
        self.assertEqual(len(g["render_plan"]["jobs"]),24)
        self.assertEqual(bound["scenes"][0]["asset_ids"], [r["asset_id"] for r in p["scenes"][0]["characters"]])
        self.assertEqual(bound["scenes"][0]["asset_ids"],bound["scenes"][2]["asset_ids"])
        self.assertNotEqual(bound["scenes"][0]["asset_ids"][0],bound["scenes"][1]["asset_ids"][0])
        reordered = {**p,"scenes":list(reversed(p["scenes"]))}
        self.assertEqual(bound,compile_scene_asset_dispatch_bindings(reordered,g))

    def test_dispatch_binding_rejects_tampered_catalog_and_wrong_character(self):
        from video_engine.story_character_assets import compile_scene_asset_dispatch_bindings
        from video_engine.story_scene_contract import build_frame_scene_contract
        from video_engine.story_gpu_dispatch import build_scene_gpu_dispatch
        c = build_frame_scene_contract(["A","B"],
            [Scene(Shot("one",1),("A","B")),Scene(Shot("two",1),("A",)),
             Scene(Shot("three",1),("A","B")),Scene(Shot("four",1),("A",))])
        p = build_scene_character_asset_plan(c,self.designs)
        g = build_scene_gpu_dispatch(c,resolution=(4,4))
        bad = deepcopy(p)
        first = bad["scenes"][0]["characters"][0]["asset_id"]
        bad["assets"][first]["request"]["prompt"] = "tampered"
        with self.assertRaisesRegex(ValueError,"fingerprint"):
            compile_scene_asset_dispatch_bindings(bad,g)
        bad = deepcopy(p)
        bad["scenes"][0]["characters"][0]["asset_id"] = bad["scenes"][0]["characters"][1]["asset_id"]
        with self.assertRaisesRegex(ValueError,"reference"):
            compile_scene_asset_dispatch_bindings(bad,g)

    def test_dispatch_binding_rejects_wrong_cast_and_budget(self):
        from video_engine.story_character_assets import compile_scene_asset_dispatch_bindings
        from video_engine.story_scene_contract import build_frame_scene_contract
        from video_engine.story_gpu_dispatch import build_scene_gpu_dispatch
        c = build_frame_scene_contract(["A","B"],
            [Scene(Shot("one",1),("A","B")),Scene(Shot("two",1),("A",)),
             Scene(Shot("three",1),("A","B")),Scene(Shot("four",1),("A",))])
        p = build_scene_character_asset_plan(c,self.designs)
        g = build_scene_gpu_dispatch(c,resolution=(4,4))
        bad = deepcopy(g)
        bad["render_plan"]["scenes"][0]["character_ids"] = [self.a]
        with self.assertRaisesRegex(ValueError,"cast mismatch"):
            compile_scene_asset_dispatch_bindings(p,bad)
        with self.assertRaisesRegex(ValueError,"binding budget"):
            compile_scene_asset_dispatch_bindings(p,g,max_bindings=1)
