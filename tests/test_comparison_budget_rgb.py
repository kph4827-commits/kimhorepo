import unittest
from unittest.mock import patch
from pathlib import Path
from PIL import Image
from video_engine.decoded_quality import compare_mp4
class ComparisonBudget(unittest.TestCase):
    def test_rgb_copy_removed_and_limit(self):
        frames=[Image.new("RGB",(4,4),(i,i,i)) for i in (0,20)]
        with patch("video_engine.decoded_quality._metadata",return_value=(Path("x.mp4"),4,4,"h264")),patch("video_engine.decoded_quality._decode_rgb",side_effect=lambda *a:(f for f in frames)):
            with patch.object(Image.Image,"convert",side_effect=AssertionError("extra conversion")):
                self.assertTrue(compare_mp4("x",frames,max_frames=2)["exact"])
            with self.assertRaisesRegex(ValueError,"limit exceeded"):compare_mp4("x",frames,max_frames=1)
            self.assertTrue(compare_mp4("x",[f.convert("RGBA") for f in frames])["exact"])
        with self.assertRaises(ValueError):compare_mp4("x",frames,max_frames=True)
