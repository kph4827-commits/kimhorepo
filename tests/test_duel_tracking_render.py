import shutil,unittest
from video_engine.blender_smoke import render_blender_motion_smoke
class DuelTrackingRender(unittest.TestCase):
    def test_secondary_required(self):
        p={"shoulder":[.6,0,1.65],"elbow":[.7,0,1.15],"hand":[1.,0,.9]}
        with self.assertRaisesRegex(ValueError,"secondary"):render_blender_motion_smoke(frames=2,camera="duel_tracking",motion=dict(schema_version=1,fps=24,poses=[p,p]))
    @unittest.skipUnless(shutil.which("blender"),"Blender required")
    def test_bimanual_tracking_reuses_static_frames(self):
        p={"shoulder":[.6,0,1.65],"elbow":[.7,0,1.15],"hand":[1.,0,.9]}
        q={"shoulder":[-.6,0,1.65],"elbow":[-.7,0,1.15],"hand":[-1.,0,.9]}
        q2=dict(q,hand=[-.9,0,1.55])
        m=dict(schema_version=1,fps=24,poses=[p,p,p],secondary_poses=[q,q,q2])
        r=render_blender_motion_smoke(frames=3,motion=m,camera="duel_tracking",reuse_static_frames=True,resolution=(64,64),samples=1,min_motion_change=0)
        self.assertEqual((r["camera"],r["rendered_frames"],r["reused_frames"]),("duel_tracking",2,1))
