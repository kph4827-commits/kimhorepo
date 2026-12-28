import unittest
from video_engine.damping_cli import original_cases,render_smoke
class DuelFidelityTests(unittest.TestCase):
    def test_decoded_pair(self):
        r=render_smoke(original_cases()[:1],seconds=2,verify_pixels=True)
        self.assertTrue(r["passed"],r);self.assertEqual(len(r["renders"]),2)
        self.assertEqual([x["frame"] for x in r["renders"][0]["fidelity"]["samples"]],[0,24,47])
        print("DUEL_FIDELITY",[(x["variant"],x["fidelity"]["max_frame_mae"]) for x in r["renders"]])
