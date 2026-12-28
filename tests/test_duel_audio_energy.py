import unittest
import numpy as np
from video_engine.duel_audio_sync import assess_impact_onsets
class ImpactEnergyTests(unittest.TestCase):
    def test_contrast(self):
        c=[dict(contact_index=0,event_phase_seconds=.5,decoded_pts_seconds=.5)]
        x=np.full(16000,.02);x[8000:8400]=.03
        r=assess_impact_onsets(x,16000,0,c,min_energy_ratio=3)
        self.assertEqual(r["status"],"inconclusive")
        self.assertEqual(r["contacts"][0]["reason"],"low_energy_separation")
        x[8000:8400]=.2
        self.assertEqual(assess_impact_onsets(x,16000,0,c,min_energy_ratio=3)["status"],"pass")
        self.assertEqual(assess_impact_onsets(x,16000,0,c)["status"],"pass")
    def test_bad_metadata(self):
        c=[dict(contact_index=0,event_phase_seconds=.5,decoded_pts_seconds=float("nan"))]
        self.assertEqual(assess_impact_onsets(np.zeros(16000),16000,0,c)["status"],"inconclusive")
        with self.assertRaises(ValueError):assess_impact_onsets([],16000,0,[],min_energy_ratio=0)
