import unittest
from unittest.mock import patch
import numpy as np
from PIL import Image
from video_engine.temporal_quality import LuminanceAccumulator
from video_engine.decoded_quality import inspect_mp4
class SharedLuminanceRGB(unittest.TestCase):
    def test_exact_level_and_no_extra_conversion(self):
        rng=np.random.default_rng(43);a=rng.integers(0,256,(13,17,3),dtype=np.uint8)
        acc=LuminanceAccumulator();acc.add_rgb(a)
        f=a.astype(np.float32)
        self.assertEqual(acc.previous,float(np.mean(f[:,:,0]*.2126+f[:,:,1]*.7152+f[:,:,2]*.0722)/255))
        frames=[Image.fromarray(a),Image.fromarray(255-a)]
        with patch("video_engine.decoded_quality._metadata",return_value=("x",17,13,"h264")),patch("video_engine.decoded_quality._decode_rgb",side_effect=lambda *_:(x for x in frames)),patch.object(LuminanceAccumulator,"add",side_effect=AssertionError("duplicate RGB conversion")):
            r=inspect_mp4("x",luminance=True)
        self.assertEqual(r["luminance"]["frames"],2)
