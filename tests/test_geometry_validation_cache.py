import unittest,shutil,math
from unittest.mock import patch
from video_engine.blender_smoke import render_blender_motion_smoke
class GeometryValidationCache(unittest.TestCase):
    def test_invalid_duplicate_metadata(self):
        p={"shoulder":[0,0,1.65],"elbow":[.1,0,1.15],"hand":[.4,0,.9]}
        bad=dict(p,shoulder=[False,0,1.65])
        with self.assertRaisesRegex(ValueError,"Invalid motion joint"):
            render_blender_motion_smoke(frames=2,motion=dict(schema_version=1,fps=24,poses=[p,bad]))
    @unittest.skipUnless(shutil.which("blender"),"Blender required")
    def test_bone_validation_once(self):
        p={"shoulder":[.6,0,1.65],"elbow":[.7,0,1.15],"hand":[1.,0,.9]}
        m=dict(schema_version=1,fps=24,poses=[dict(p,clamped=bool(i%2)) for i in range(4)])
        with patch("math.dist",wraps=math.dist) as d:
            r=render_blender_motion_smoke(frames=4,motion=m,reuse_static_frames=True,reuse_repeated_frames=True,max_rendered_frames=1,resolution=(64,64),samples=1)
            self.assertEqual(d.call_count,2)
        self.assertEqual((r["validated_motion_geometries"],r["rendered_frames"]),(1,1))
