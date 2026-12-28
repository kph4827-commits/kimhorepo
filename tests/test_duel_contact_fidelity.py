import unittest
from video_engine.damping_cli import original_cases,render_smoke
from video_engine.duel_render_fidelity import contact_sample_indices
class ContactFidelityTests(unittest.TestCase):
    def test_contact_regions_actual(self):
        r=render_smoke(original_cases()[:1],seconds=2,contact_regions=True)
        self.assertTrue(r["passed"],r)
        for row in r["renders"]:
            f=row["fidelity"];self.assertEqual(f["contact_coverage"],{"contacts":2,"sampled_contacts":2})
            zones=[s["regions"]["contact_zone"] for s in f["samples"] if "contact_zone" in s["regions"]]
            self.assertTrue(zones)
            self.assertTrue(all(0<z["visible_fraction"]<=1 and len(z["center_xy"])==2 for z in zones))
            self.assertTrue(all(z["pixels"]>0 for z in zones))
            self.assertTrue(any(s["regions"]["blue_suit"]["pixels"]>=100 for s in f["samples"]))
        print("CONTACT_FIDELITY",[(x["variant"],len(x["fidelity"]["samples"]),max(v["mae"] for s in x["fidelity"]["samples"] for v in s["regions"].values() if v["mae"] is not None)) for x in r["renders"]])
    def test_bounded(self):
        indices,total,sampled=contact_sample_indices(original_cases()[0][1],48);self.assertLessEqual(len(indices),8);self.assertEqual(total,sampled)
        with self.assertRaises(ValueError):contact_sample_indices(original_cases()[0][1],49)
    def test_camera_projection(self):
        from video_engine.anime_duel import duel_contact_screen_point,duel_camera_parameters
        from video_engine.duel_contact import duel_contacts
        style=original_cases()[0][1];event=duel_contacts(1280,720,True,style=style)[0]
        x,y=duel_contact_screen_point(event.phase-.01,event,style=style)
        self.assertAlmostEqual(x,event.x/2);self.assertAlmostEqual(y,event.y/2)
        zoom,px,py=duel_camera_parameters(event.phase,640,360,ik=True,contact_vfx=True,style=style)
        x,y=duel_contact_screen_point(event.phase,event,style=style)
        self.assertGreater(zoom,1)
        self.assertAlmostEqual(x/zoom+(640-640/zoom)*px,event.x/2)
        self.assertAlmostEqual(y/zoom+(360-360/zoom)*py,event.y/2)
