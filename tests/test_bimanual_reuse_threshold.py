import shutil,unittest
from video_engine.blender_smoke import render_blender_motion_smoke
class BimanualReuseThreshold(unittest.TestCase):
    def test_invalid_threshold(self):
        for value in (-1,1,float("nan"),True):
            with self.assertRaisesRegex(ValueError,"threshold"):render_blender_motion_smoke(min_motion_change=value)
    @unittest.skipUnless(shutil.which("blender"),"Blender required")
    def test_secondary_geometry_drives_render(self):
        p={"shoulder":[.6,0,1.65],"elbow":[.7,0,1.15],"hand":[1.,0,.9]}
        q={"shoulder":[-.6,0,1.65],"elbow":[-.7,0,1.15],"hand":[-1.,0,.9]}
        q2=dict(q,hand=[-.9,0,1.55])
        m={"schema_version":1,"fps":24,"poses":[p,p,p],"secondary_poses":[q,dict(q,tag="hold"),q2]}
        r=render_blender_motion_smoke(frames=3,motion=m,reuse_static_frames=True,resolution=(64,64),samples=1,min_motion_change=0)
        self.assertEqual((r["rendered_frames"],r["reused_frames"],r["arms"]),(2,1,2))
        self.assertGreater(r["mean_frame_change"],0)
