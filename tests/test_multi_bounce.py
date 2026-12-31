import unittest
from video_engine.arm_ik3d import sample_contact_particles,sample_contact_particle_window

class MultiBounceTests(unittest.TestCase):
    def setUp(self):
        self.plan={"schema_version":1,"fps":24,"frames":24,"vfx_events":[
            {"id":"hit","start_frame":0,"end_frame_exclusive":24,"position":[0.,0.,.025]}]}
        self.opts=dict(particles_per_event=8,speed=3.,gravity=9.81,floor_z=0.,floor_restitution=.65,floor_friction=.35)
    def window(self,a=0,b=24,**kw):
        return sample_contact_particle_window(self.plan,a,b,**{**self.opts,**kw})["particle_frames"]
    def test_extra_rebounds_no_penetration_and_exact_chunk_parity(self):
        legacy=self.window();self.assertEqual(legacy,self.window(floor_bounces=1))
        multiple=self.window(floor_bounces=4)
        self.assertEqual(multiple,self.window(0,11,floor_bounces=4)+self.window(11,24,floor_bounces=4))
        self.assertEqual(multiple[17],sample_contact_particles(self.plan,17,**self.opts,floor_bounces=4))
        extra=0
        for a,b in zip(legacy,multiple):
            for p,q in zip(a["particles"],b["particles"]):
                self.assertGreaterEqual(q["position"][2],0)
                extra+=p["position"][2]==0 and q["position"][2]>1e-8
        self.assertGreater(extra,0)
        print("Additional above-floor rebound samples:",extra)
    def test_zero_restitution_and_validation(self):
        self.assertEqual(self.window(floor_restitution=0),self.window(floor_restitution=0,floor_bounces=8))
        for bad in (False,0,9,1.5):
            with self.assertRaisesRegex(ValueError,"floor bounce"):self.window(floor_bounces=bad)
        with self.assertRaisesRegex(ValueError,"floor bounce"):self.window(floor_z=None,floor_friction=0,floor_bounces=2)
