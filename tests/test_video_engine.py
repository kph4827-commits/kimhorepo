import unittest
from video_engine.timing import frame_times, interpolate
from video_engine.cache import FrameCache
from video_engine.parallel import render_ordered
from video_engine.resources import render_budget
from video_engine.validation import validate_frames

class EngineTests(unittest.TestCase):
    def test_timing(self):
        self.assertEqual(list(frame_times(1, 2)), [(0, 0.0), (1, 0.5)])
        self.assertEqual(interpolate(0, 10, 0.5), 5)
        with self.assertRaises(ValueError):
            list(frame_times(1, 0))

    def test_cache(self):
        cache = FrameCache(4)
        cache.put("a", b"aa")
        cache.put("b", b"bb")
        cache.get("a")
        cache.put("c", b"cc")
        self.assertIsNone(cache.get("b"))
        self.assertEqual(cache.size_bytes, 4)

    def test_parallel_order(self):
        self.assertEqual(list(render_ordered(lambda x: x*x, range(10))), [x*x for x in range(10)])

    def test_budget(self):
        budget = render_budget(10, 10, 800, cpu_limit=2)
        self.assertLessEqual(budget["max_pending"], 2)
        self.assertEqual(budget["frame_bytes"], 400)

    def test_validation(self):
        self.assertEqual(validate_frames([bytes(4)], 1, 1, expected_count=1)["frames"], 1)
        with self.assertRaises(ValueError):
            validate_frames([bytes(3)], 1, 1)

if __name__ == "__main__":
    unittest.main()
