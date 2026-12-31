import tempfile,unittest,wave
from pathlib import Path
from array import array
from video_engine.duel_contact import contact_entries
from video_engine.sound_design import write_impacts

class ContactStrengthTests(unittest.TestCase):
    def test_scale_invariant_strength(self):
        def event(scale,dt):
            return contact_entries([(0,(-4*scale,0),(0,0)),(dt,(4*scale,0),(0,0))],scale)[0]
        fast=event(1,.1);slow=event(1,2)
        self.assertEqual(fast.kind,"heavy")
        self.assertEqual(slow.kind,"glancing")
        self.assertGreater(fast.strength,slow.strength)
        self.assertAlmostEqual(event(1,2).strength,event(4,2).strength)
    def test_gain(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"hit.wav"
            def peak(gain):
                write_impacts(p,[0.],.25,8000,gains=[gain])
                with wave.open(str(p),"rb") as f:
                    data=array("h");data.frombytes(f.readframes(f.getnframes()))
                    return max(map(abs,data))
            self.assertGreater(peak(1),peak(.25)*3.9)
            self.assertEqual(peak(0),0)
            with self.assertRaises(ValueError):write_impacts(p,[0.],.25,8000,gains=[])
