import unittest
from PIL import Image
from video_engine.temporal_quality import luminance_diagnostics
def frames(v):return (Image.new("RGB",(16,16),(x,x,x)) for x in v)
class LuminanceTests(unittest.TestCase):
    def test_dark_flicker(self):
        r=luminance_diagnostics(frames([0,0,180,20,180]))
        self.assertEqual(r["dark_frames"],2);self.assertEqual(r["longest_dark_run"],2)
        self.assertEqual(r["alternating_brightness_candidates"],2)
    def test_smooth_fade(self):
        self.assertEqual(luminance_diagnostics(frames([20,60,100,140]))["alternating_brightness_candidates"],0)
    def test_invalid(self):
        with self.assertRaises(ValueError):luminance_diagnostics([])
