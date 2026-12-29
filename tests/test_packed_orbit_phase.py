import unittest,json
from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs,pack_scene_render_plan,unpack_scene_render_plan
class PackedOrbitPhase(unittest.TestCase):
    def test_phase_roundtrip(self):
        c=build_frame_scene_contract(["A"],[Scene(Shot("orb",.5,"orbit"),("A",)),Scene(Shot("wide",.25),("A",))])
        jobs=scene_render_jobs(c,max_frames_per_job=4,continuous_orbit=True)
        self.assertEqual([(j["orbit_frame_offset"],j["orbit_total_frames"]) for j in jobs if j["camera"]=="orbit"],[(0,12),(4,12),(8,12)])
        self.assertTrue(all("orbit_frame_offset" not in j for j in jobs if j["camera"]!="orbit"))
        for indexed in (False,True):
            self.assertEqual(unpack_scene_render_plan(json.loads(json.dumps(pack_scene_render_plan(jobs,indexed=indexed)))),jobs)
        self.assertTrue(all("orbit_frame_offset" not in j for j in scene_render_jobs(c,max_frames_per_job=4)))
    def test_invalid_policy(self):
        with self.assertRaises(ValueError):scene_render_jobs({},continuous_orbit=1)
