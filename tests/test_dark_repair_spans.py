import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from video_engine.temporal_quality import LuminanceAccumulator
from video_engine import decoded_quality as q
from video_engine.encode import encode_mp4

class DarkRepairSpansTests(unittest.TestCase):
    def test_trailing_run_and_bounded_report_without_mutation(self):
        acc=LuminanceAccumulator(dark_span_limit=2)
        for v in (0,0,80,0,80,0,0):acc.add(Image.new("RGB",(4,4),(v,)*3))
        r=acc.report()
        self.assertEqual(r["dark_spans"],[(0,2),(3,4)])
        self.assertEqual(r["dark_span_count"],3)
        self.assertTrue(r["dark_spans_truncated"])
        self.assertEqual(r,acc.report())
        acc.add(Image.new("RGB",(4,4),(80,)*3))
        self.assertEqual(acc.report()["dark_span_count"],3)
    def test_actual_mp4_one_decode_with_half_open_repair_windows(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"spans.mp4";values=(90,0,0,90,0,90,0,0)
            encode_mp4([bytes([v,v,v,255])*256 for v in values],p,16,16,24)
            with patch.object(q,"_decode_rgb",wraps=q._decode_rgb) as decode:
                r=q.validate_render_delivery(p,width=16,height=16,frames=8,fps=24,
                    max_dark_fraction=1,max_flicker_candidates=8,dark_span_limit=3)
            self.assertEqual(decode.call_count,1)
            self.assertEqual(r["inspection"]["luminance"]["dark_spans"],[(1,3),(4,5),(6,8)])
            self.assertFalse(r["inspection"]["luminance"]["dark_spans_truncated"])
            for bad in (True,0,257):
                with self.assertRaisesRegex(ValueError,"dark span"):q.inspect_mp4("missing.mp4",luminance=True,dark_span_limit=bad)
