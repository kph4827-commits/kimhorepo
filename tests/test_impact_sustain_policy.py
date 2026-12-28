import unittest
import numpy as np
from video_engine.duel_audio_sync import assess_impact_onsets
class SustainPolicy(unittest.TestCase):
    def test_configurable_persistence(self):
        x=np.zeros(16000);x[8000:8064]=.2
        c=[dict(contact_index=0,event_phase_seconds=.5,decoded_pts_seconds=.5)]
        self.assertEqual(assess_impact_onsets(x,16000,0,c)["status"],"pass")
        self.assertEqual(assess_impact_onsets(x,16000,0,c,sustain_blocks=3)["status"],"fail")
        x[8064:8096]=.2
        self.assertEqual(assess_impact_onsets(x,16000,0,c,sustain_blocks=3)["status"],"pass")
    def test_bounded_contacts(self):
        def rows():
            for i in range(18):
                if i==17:raise AssertionError("read past bound")
                yield {}
        with self.assertRaisesRegex(ValueError,"Too many"):assess_impact_onsets([],16000,0,rows())
        with self.assertRaisesRegex(ValueError,"sustain"):assess_impact_onsets([],16000,0,[],sustain_blocks=True)
