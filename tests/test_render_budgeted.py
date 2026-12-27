import unittest
from unittest.mock import patch
from video_engine.render_budgeted import plan_buffers, render_budgeted

class BufferTests(unittest.TestCase):
    @patch("video_engine.render_budgeted.os.cpu_count", return_value=8)
    def test_scratch_reduces_workers(self, _):
        frame = 1920*1080*4
        a = plan_buffers(1920,1080,frame*40,supersampling=1)
        b = plan_buffers(1920,1080,frame*40,supersampling=2)
        self.assertLess(b.workers,a.workers)
        self.assertLessEqual(b.estimated_bytes,frame*40)
        self.assertGreaterEqual(b.pending,b.workers)
    def test_too_little(self):
        with self.assertRaises(MemoryError):
            plan_buffers(10,10,399)
        with self.assertRaises(ValueError):
            plan_buffers(10,10,9999,scratch_buffers=-1)
    def test_order_and_validation(self):
        frames = list(render_budgeted(lambda i,t: bytes([i])*16,1,5,2,2,1024))
        self.assertEqual(frames,[bytes([n])*16 for n in range(5)])
        with self.assertRaisesRegex(ValueError,"frame 0"):
            list(render_budgeted(lambda i,t:b"bad",1,5,2,2,1024))
