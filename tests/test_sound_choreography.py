import tempfile,unittest,wave
from pathlib import Path
from video_engine.sound_design import write_impacts
from video_engine.choreography import Beat,sample_beats

class SoundChoreographyTests(unittest.TestCase):
    def test_sound(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"hit.wav"
            self.assertEqual(write_impacts(p,[.1],1,8000),8000)
            with wave.open(str(p),"rb") as f:
                self.assertEqual(f.getnframes(),8000)
                self.assertNotEqual(f.readframes(8000),bytes(16000))
    def test_beats(self):
        self.assertEqual(sample_beats([Beat(0,0,0,1),Beat(1,1,0,0)],.5),Beat(.5,.5,0,.5))
