import shutil,unittest
from video_engine.blender_smoke import render_blender_motion_smoke
class RenderMetadataReuse(unittest.TestCase):
    @unittest.skipUnless(shutil.which("blender"),"Blender required")
    def test_metadata_changes_do_not_render_identical_geometry(self):
        p={"shoulder":[.6,0,1.65],"elbow":[.7,0,1.15],"hand":[1.,0,.9]}
        m={"schema_version":1,"fps":24,"poses":[dict(p,clamped=False),dict(p,clamped=True)]}
        result=render_blender_motion_smoke(frames=2,motion=m,reuse_static_frames=True,resolution=(64,64),samples=1)
        self.assertEqual(result["rendered_frames"],1)
        self.assertEqual(result["reused_frames"],1)
