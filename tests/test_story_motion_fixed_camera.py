import unittest

import test_story_motion_preview as fixtures


class StoryFixedCameraTests(unittest.TestCase):
    def setUp(self):
        self.f=fixtures.StoryMotionPreviewTests()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        self.key=self.f.f.f.key
        self.box=[[-2,-2,-2],[2,2,2]]

    def fixed_render(self,path,**kw):
        r=self.f.render(path,**kw)
        lo,hi=kw["camera_bounds"]
        self.assertTrue(kw["verify_fixed_camera_bounds"])
        r.update(bounds_fit_verified=True,bounds_scan_frames=kw["frames"],
                 bounds_min=lo,bounds_max=hi,camera_target=[(a+b)/2 for a,b in zip(lo,hi)],
                 camera_ortho_scale=6.5,evaluated_pose_bounds=[[-1,-1,-1],[1,1,1]],
                 camera_coverage={"frames_checked":kw["frames"],"min_margin":.11})
        return r

    def test_shared_bounds_and_scale_verified(self):
        result=self.f.run_preview(renderer=self.fixed_render,fixed_camera_bounds={self.key:self.box})
        self.assertEqual([r["camera_ortho_scale"] for r in result["reports"]],[6.5,6.5])
        self.assertTrue(all(r["bounds_fit_verified"] for r in result["reports"]))
        self.assertEqual([kw["camera_bounds"] for _,kw in self.f.calls],[self.box,self.box])

    def test_invalid_preflight_camera_policy(self):
        for bounds in ({},{self.key:[[1,0,0],[0,1,1]]},
                       {self.key:[[0,0,0],[0,0,0]]},{self.key:self.box,"f"*64:self.box},
                       {self.key:[[0,0,0],[float("nan"),1,1]]}):
            with self.subTest(bounds=bounds),self.assertRaises(ValueError):
                self.f.run_preview(renderer=self.fixed_render,fixed_camera_bounds=bounds)
        self.assertEqual(self.f.calls,[])

    def test_report_coverage_and_scale_drift_rejected(self):
        for field,value in [("bounds_fit_verified",False),("bounds_scan_frames",0),
                            ("evaluated_pose_bounds",[[-10,0,0],[1,1,1]]),
                            ("camera_coverage",{"frames_checked":12,"min_margin":.01}),
                            ("camera_ortho_scale",7.5)]:
            self.f.calls.clear()
            def bad(path,**kw):
                row=self.fixed_render(path,**kw)
                if len(self.f.calls)==2:row[field]=value
                return row
            with self.subTest(field=field),self.assertRaisesRegex(ValueError,"camera"):
                self.f.run_preview(renderer=bad,fixed_camera_bounds={self.key:self.box})

    def test_fixed_bounds_snapshot_ignores_callback_mutation(self):
        def mutate(path,**kw):
            row=self.fixed_render(path,**kw)
            self.box[0][0]=-99
            return row
        result=self.f.run_preview(renderer=mutate,fixed_camera_bounds={self.key:self.box})
        self.assertEqual(len(result["reports"]),2)
        self.assertEqual(self.f.calls[1][1]["camera_bounds"][0][0],-2)
