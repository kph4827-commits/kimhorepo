import unittest
from unittest.mock import patch
import numpy as np
from PIL import Image
from video_engine.decoded_quality import inspect_mp4
class SharedDifferenceTests(unittest.TestCase):
    def test_one_abs_per_pair(self):
        frames=[Image.new("RGB",(16,16),(v,v,v)) for v in (40,80,120)]
        regions={"left":(0,0,.5,1),"right":(.5,0,1,1)}
        with patch("video_engine.decoded_quality._metadata",return_value=("x",16,16,"h264")),patch("video_engine.decoded_quality._decode_rgb",side_effect=lambda *_:(f for f in frames)),patch.object(np,"abs",wraps=np.abs) as diff:
            r=inspect_mp4("x",regions=regions,luminance=True)
            self.assertEqual(diff.call_count,2)
        self.assertAlmostEqual(r["regions"]["left"]["mean_change"],40/255)
