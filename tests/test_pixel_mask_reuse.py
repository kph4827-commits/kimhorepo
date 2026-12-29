import unittest
from unittest.mock import patch
from pathlib import Path
import numpy as np
from PIL import Image
from video_engine.decoded_quality import compare_mp4
class PixelMaskReuse(unittest.TestCase):
    def test_reuse_and_worst(self):
        refs=[Image.new("RGB",(4,4)) for _ in range(3)]
        actual=[x.copy() for x in refs]
        actual[1].paste((100,0,0),(0,0,2,2))
        actual[2].putpixel((0,0),(0,100,0))
        buffers=[];original=np.greater
        def greater(*a,**kw):
            if "out" in kw:buffers.append(kw["out"])
            return original(*a,**kw)
        with patch("video_engine.decoded_quality._metadata",return_value=(Path("x"),4,4,"h264")),patch("video_engine.decoded_quality._decode_rgb",side_effect=lambda *a:(x for x in actual)),patch("video_engine.decoded_quality.np.greater",side_effect=greater):
            r=compare_mp4("x",refs,pixel_error_threshold=20,max_error_pixel_fraction=.2)
        self.assertEqual((r["error_pixels"],r["worst_error_pixel_fraction"],r["worst_error_pixel_frame"]),(5,.25,1))
        self.assertEqual((len(buffers),len({id(x) for x in buffers})),(2,1))
