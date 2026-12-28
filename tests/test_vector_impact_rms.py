import unittest
from unittest.mock import patch
import numpy as np
from video_engine.duel_audio_sync import assess_impact_onsets
class VectorImpactRMS(unittest.TestCase):
    def test_one_reduction_for_all_blocks(self):
        rate=16000;x=np.zeros(rate);x[8000:8300]=.2
        contact=[dict(contact_index=0,event_phase_seconds=.5,decoded_pts_seconds=.5)]
        with patch("video_engine.duel_audio_sync.np.mean",wraps=np.mean) as mean:
            result=assess_impact_onsets(x,rate,0,contact)
        self.assertEqual(result["status"],"pass")
        self.assertAlmostEqual(result["contacts"][0]["audio_onset_seconds"],.5)
        self.assertEqual(mean.call_count,3)
