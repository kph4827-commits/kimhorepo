import unittest
import numpy as np
from PIL import Image
from video_engine.temporal_quality import rgb_difference,TemporalAccumulator
class Uint8DifferenceTests(unittest.TestCase):
    def test_exact_unsigned_extremes(self):
        a=np.array([0,255,100],dtype=np.uint8);b=np.array([255,0,200],dtype=np.uint8)
        np.testing.assert_array_equal(rgb_difference(a,b),[255,255,100])
        self.assertEqual(rgb_difference(a,b).dtype,np.int16)
    def test_stored_frame_bytes(self):
        a=TemporalAccumulator();a.add(Image.new("RGB",(16,16)))
        self.assertEqual(a.previous.nbytes,16*16*3)
