import unittest,shutil
from unittest.mock import patch
from video_engine.encoding_benchmark import benchmark_repeated,EncodingMeasurement
from video_engine.encoding_quality import RGBEncodingQuality
from video_engine.encode import CPUEncodingProfile

class RepeatedQualityTests(unittest.TestCase):
    def test_aggregation(self):
        p=CPUEncodingProfile();seq=iter((1.,4.,9.))
        def sample(factory,profiles,**kw):
            mse=next(seq)
            self.assertTrue(kw["measure_quality"])
            return (EncodingMeasurement(p,3,100,1.,"hash",RGBEncodingQuality(3,mse**.5,mse,None,mse**.5)),)
        with patch("video_engine.encoding_benchmark.benchmark_encoding",side_effect=sample):
            r=benchmark_repeated(None,[p],width=2,height=2,fps=2,measure_quality=True)[0]
        self.assertEqual(r.rgb_quality.median_mse,4)
        self.assertEqual(r.rgb_quality.median_mae,2)
        self.assertEqual(r.rgb_quality.worst_frame_mae,3)
    @unittest.skipUnless(shutil.which("ffmpeg"),"FFmpeg required")
    def test_real(self):
        r=benchmark_repeated(lambda:iter([bytes([10,25,100,255])*256]*2),[CPUEncodingProfile()],
            width=16,height=16,fps=2,repetitions=2,measure_quality=True)[0]
        self.assertIsNotNone(r.rgb_quality);self.assertLess(r.rgb_quality.median_mae,10)
