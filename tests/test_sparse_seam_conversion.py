import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
from PIL import Image
from video_engine.decoded_quality import inspect_clip_seams
class SparseSeams(unittest.TestCase):
    def test_only_adjacent_frames_converted(self):
        frames=[Image.new("RGB",(4,4),(i,i,i)) for i in range(10)]
        with patch("video_engine.decoded_quality._metadata",return_value=(Path("x"),4,4,"h264")),patch("video_engine.decoded_quality._decode_rgb",side_effect=lambda *a:(f for f in frames)):
            with patch("video_engine.decoded_quality.np.asarray",wraps=np.asarray) as conv:
                result=inspect_clip_seams("x",[3,7],max_frames=10)
                self.assertEqual(conv.call_count,4)
            self.assertEqual(result["frames"],10)
            self.assertAlmostEqual(result["seams"][0]["change"],1/255)
            with self.assertRaisesRegex(ValueError,"frame limit exceeded"):inspect_clip_seams("x",[3],max_frames=9)
