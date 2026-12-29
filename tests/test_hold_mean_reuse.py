import unittest
from unittest.mock import patch
import numpy as np
from PIL import Image
from video_engine.decoded_quality import inspect_mp4
from video_engine.temporal_quality import rgb_difference
class HoldMeanReuse(unittest.TestCase):
    def test_shared_mean_and_limit(self):
        class Counted(np.ndarray):
            calls=0
            def mean(self,*a,**kw):Counted.calls+=1;return super().mean(*a,**kw)
        frames=[Image.new("RGB",(8,8),(v,v,v)) for v in (0,0,10,10)]
        def diff(*a,**kw):return rgb_difference(*a,**kw).view(Counted)
        with patch("video_engine.decoded_quality._metadata",return_value=("x",8,8,"h264")),patch("video_engine.decoded_quality._decode_rgb",side_effect=lambda *_:(f for f in frames)),patch("video_engine.temporal_quality.rgb_difference",side_effect=diff):
            r=inspect_mp4("x",hold_ranges=[[0,4]],max_frames=4)
            self.assertEqual(Counted.calls,3);self.assertEqual(r["holds"]["bad_pairs"],1)
            with self.assertRaisesRegex(ValueError,"frame limit"):inspect_mp4("x",max_frames=3)
