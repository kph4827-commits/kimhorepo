import unittest
from copy import deepcopy

import test_story_cached_motion as fixtures
from video_engine.story_cached_motion import compile_cached_scene_asset_animation
from video_engine.story_motion_preview import render_selected_story_motion_previews


class StoryMotionPreviewTests(unittest.TestCase):
    def setUp(self):
        self.f=fixtures.StoryCachedMotionTests()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        f=self.f.f
        self.compact=compile_cached_scene_asset_animation(f.contract,f.asset_plan,f.dispatch,
            verified_bundles=[self.f.bundle],animation_bindings=f.bindings,design_motion_profiles=self.f.profiles)
        self.jobs=f.dispatch["render_plan"]["jobs"]
        self.calls=[]

    def render(self,path,**kw):
        self.calls.append((path,kw))
        return {"status":"pass","asset_sha256":kw["expected_sha256"],"codec":"h264",
                "animated":True,"frames":kw["frames"],"fps":kw["fps"],
                "resolution":list(kw["resolution"]),"rendered_frames":kw["frames"],
                "animation_start_frame":1+kw["animation_offset_frames"],
                "unique_rgb_frames":kw["frames"],"encoded_bytes":100}

    def run_preview(self, **options):
        f=self.f.f
        args=dict(verified_bundles=[self.f.bundle],selection=[(self.jobs[1]["id"],f.cid),
            (self.jobs[2]["id"],f.cid)],renderer=self.render,resolution=(64,64))
        args.update(options)
        return render_selected_story_motion_previews(self.compact,f.dispatch,**args)

    def test_exact_selected_offsets_and_fingerprints(self):
        result=self.run_preview()
        self.assertEqual([r["clip_offset_frames"] for r in result["reports"]],[12,24])
        self.assertEqual([r["imported_animation_start_frame"] for r in result["reports"]],[13,25])
        self.assertEqual(len(self.calls),2)
        self.assertTrue(all(kw["expected_sha256"]==self.f.timing["asset_sha256"] for _,kw in self.calls))

    def test_budget_invalid_selection_and_tampering_before_render(self):
        f=self.f.f
        for options in ({"max_total_frames":12},{"max_total_pixel_samples":1},
                        {"selection":[("unknown",f.cid)]},{"selection":[(self.jobs[0]["id"],"unknown")]},
                        {"selection":[(self.jobs[0]["id"],f.cid)]*2}):
            with self.subTest(options=options),self.assertRaises(ValueError):
                self.run_preview(**options)
        self.assertEqual(self.calls,[])
        self.f.asset.write_bytes(b"x"*self.f.asset.stat().st_size)
        with self.assertRaisesRegex(ValueError,"fingerprint"):
            self.run_preview()
        self.assertEqual(self.calls,[])

    def test_unselected_bundle_not_read(self):
        b=deepcopy(self.f.bundle)
        b["cache_key"]="f"*64
        b["manifest"]["cache_key"]=b["cache_key"]
        b["assets"]["character.glb"]=self.f.asset.with_name("missing.glb")
        self.assertEqual(len(self.run_preview(verified_bundles=[self.f.bundle,b])["reports"]),2)

    def test_inconsistent_report_and_origin_rejected(self):
        def wrong(path,**kw):
            r=self.render(path,**kw)
            r["frames"]+=1
            return r
        with self.assertRaisesRegex(ValueError,"Unverified"):
            self.run_preview(renderer=wrong)
        self.calls.clear()
        def wrong_origin(path,**kw):
            r=self.render(path,**kw)
            if len(self.calls)==2:r["animation_start_frame"]+=1
            return r
        with self.assertRaisesRegex(ValueError,"origin"):
            self.run_preview(renderer=wrong_origin)

    def test_clip_range_revalidated(self):
        self.f.timing["clips"][0]["end_seconds"]=1
        with self.assertRaisesRegex(ValueError,"exceeds verified clip"):
            self.run_preview()
        self.assertEqual(self.calls,[])
