import unittest,shutil
from video_engine.encoding_suite import BenchmarkScene,benchmark_scene_suite
from video_engine.encode import CPUEncodingProfile

class EncodingSuiteTests(unittest.TestCase):
    def test_duplicate(self):
        s=BenchmarkScene("same",lambda:iter(()),16,16,2)
        with self.assertRaises(ValueError):benchmark_scene_suite([s,s],[CPUEncodingProfile()])
    @unittest.skipUnless(shutil.which("ffmpeg"),"FFmpeg required")
    def test_actual_two_scenes(self):
        a=BenchmarkScene("a",lambda:iter([bytes([20,60,100,255])*256]*2),16,16,2)
        b=BenchmarkScene("b",lambda:iter([bytes([90,10,40,255])*512]*3),32,16,3)
        rows,summary=benchmark_scene_suite([a,b],[CPUEncodingProfile()],repetitions=2)
        self.assertEqual((len(rows),summary[0].frames),(2,5))
        self.assertEqual(summary[0].scenes,2)
        values=[x.measurements[0].rgb_quality.median_mse for x in rows]
        self.assertAlmostEqual(summary[0].pixel_weighted_median_mse,(values[0]*512+values[1]*1536)/2048)
