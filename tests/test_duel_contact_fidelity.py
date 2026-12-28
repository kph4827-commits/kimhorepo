import unittest
from video_engine.damping_cli import original_cases,render_smoke
from video_engine.duel_render_fidelity import contact_sample_indices
class ContactFidelityTests(unittest.TestCase):
    def test_contact_regions_actual(self):
        r=render_smoke(original_cases()[:1],seconds=2,contact_regions=True)
        self.assertTrue(r["passed"],r)
        for row in r["renders"]:
            f=row["fidelity"];self.assertEqual(f["contact_coverage"],{"contacts":2,"sampled_contacts":2})
            self.assertTrue(any("contact_zone" in s["regions"] for s in f["samples"]))
            self.assertTrue(any(s["regions"]["blue_suit"]["pixels"]>=100 for s in f["samples"]))
        print("CONTACT_FIDELITY",[(x["variant"],len(x["fidelity"]["samples"]),max(v["mae"] for s in x["fidelity"]["samples"] for v in s["regions"].values() if v["mae"] is not None)) for x in r["renders"]])
    def test_bounded(self):
        indices,total,sampled=contact_sample_indices(original_cases()[0][1],48);self.assertLessEqual(len(indices),8);self.assertEqual(total,sampled)
        with self.assertRaises(ValueError):contact_sample_indices(original_cases()[0][1],49)
