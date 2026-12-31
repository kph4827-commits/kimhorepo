import unittest
from video_engine.story_motion_preview import _Preview,_fixed_camera_policy
import test_story_motion_fixed_camera as fixtures

class SceneCameraTests(unittest.TestCase):
    def test_two_characters_and_separate_scene_union(self):
        a=_Preview("j1","s1","a","x","0","unused",0,2)
        b=_Preview("j1","s1","b","y","0","unused",0,2)
        c=_Preview("j2","s2","a","x","0","unused",2,2)
        bounds={"x":[[-2,-1,0],[0,1,2]],"y":[[0,-1,0],[3,1,3]]}
        union=_fixed_camera_policy(bounds,[a,b,c],.1,"scene")
        self.assertEqual(union,{"s1":((-2,-1,0),(3,1,3)),"s2":((-2,-1,0),(0,1,2))})
        bounds["x"][0][0]=-99
        self.assertEqual(union["s1"][0][0],-2)
        with self.assertRaisesRegex(ValueError,"combined"):
            _fixed_camera_policy({"x":[[-100000,-1,0],[-99999,1,2]],"y":[[100000,-1,0],[100001,1,2]]},[a,b],.1,"scene")
    def test_actual_adapter_scope_with_verified_camera_report(self):
        f=fixtures.StoryFixedCameraTests();f.setUp()
        self.addCleanup(f.doCleanups)
        r=f.f.run_preview(renderer=f.fixed_render,fixed_camera_bounds={f.key:f.box},fixed_camera_scope="scene")
        self.assertEqual(len(r["reports"]),2)
        self.assertTrue(all(x["bounds_fit_verified"] for x in r["reports"]))
        self.assertEqual(len({x["camera_ortho_scale"] for x in r["reports"]}),1)
