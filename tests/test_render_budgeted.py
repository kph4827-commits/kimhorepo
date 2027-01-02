import unittest
from unittest.mock import patch
from video_engine.render_budgeted import plan_buffers, render_budgeted

class BufferTests(unittest.TestCase):
    @patch("video_engine.render_budgeted._available_cpu_count", return_value=8)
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

    def test_affinity_limits_workers_without_host_query(self):
        with patch("video_engine.render_budgeted.os.sched_getaffinity", return_value={2, 5}, create=True) as affinity, patch("video_engine.render_budgeted.os.cpu_count", return_value=64) as host:
            plan = plan_buffers(10, 10, 100_000)
            self.assertEqual(plan.workers, 2)
            affinity.assert_called_once_with(0)
            host.assert_not_called()
            self.assertLessEqual(plan.estimated_bytes, 100_000)

    def test_legacy_cpu_snapshot_and_explicit_cap(self):
        with patch("video_engine.render_budgeted.os.sched_getaffinity", None, create=True), patch("video_engine.render_budgeted.os.process_cpu_count", None, create=True), patch("video_engine.render_budgeted.os.cpu_count", return_value=8) as host:
            self.assertEqual(plan_buffers(10, 10, 100_000).workers, 8)
            host.assert_called_once_with()
            host.reset_mock()
            self.assertEqual(plan_buffers(10, 10, 100_000, cpu_limit=3).workers, 3)
            host.assert_called_once_with()
            host.reset_mock()
            host.return_value = None
            self.assertEqual(plan_buffers(10, 10, 100_000).workers, 1)
            host.assert_called_once_with()

    def test_failed_affinity_uses_process_count(self):
        with patch("video_engine.render_budgeted.os.sched_getaffinity", side_effect=OSError("unsupported"), create=True), patch("video_engine.render_budgeted.os.process_cpu_count", return_value=4, create=True) as process_count, patch("video_engine.render_budgeted.os.cpu_count") as host:
            self.assertEqual(plan_buffers(10, 10, 100_000).workers, 4)
            process_count.assert_called_once_with()
            host.assert_not_called()
