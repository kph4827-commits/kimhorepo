import unittest
from video_engine.blender_smoke import render_blender_motion_smoke
class BimanualValidation(unittest.TestCase):
    def test_mismatched_count(self):
        p={"shoulder":[0,0,0],"elbow":[0,0,1],"hand":[0,1,1]}
        with self.assertRaises(ValueError):render_blender_motion_smoke(frames=2,motion={"schema_version":1,"fps":24,"poses":[p,p],"secondary_poses":[p]})
    def test_bad_secondary_joint(self):
        p={"shoulder":[0,0,0],"elbow":[0,0,1],"hand":[0,1,1]}
        with self.assertRaises(ValueError):render_blender_motion_smoke(frames=2,motion={"schema_version":1,"fps":24,"poses":[p,p],"secondary_poses":[p,{}]})
