import unittest,shutil
from unittest.mock import patch
from video_engine.encode import CPUEncodingProfile
from video_engine.encoding_benchmark import benchmark_repeated,EncodingMeasurement

class RepeatedEncodingTests(unittest.TestCase):
    def setUp(self):
        self.profiles=(CPUEncodingProfile(18,"fast"),CPUEncodingProfile(28,"fast"))
    def test_rotation_and_medians(self):
        orders=[]
        def measure(factory,profiles,**kw):
            orders.append(profiles)
            return tuple(EncodingMeasurement(p,3,100+i, float(len(orders)), "hash") for i,p in enumerate(profiles))
        with patch("video_engine.encoding_benchmark.benchmark_encoding",side_effect=measure):
            result=benchmark_repeated(lambda:iter(()),self.profiles,width=2,height=2,fps=2)
        self.assertEqual(orders,[self.profiles,self.profiles[::-1],self.profiles])
        self.assertEqual(result[0].median_seconds,2.)
        self.assertEqual(result[0].minimum_seconds,1.)
        self.assertEqual(result[0].maximum_seconds,3.)
        self.assertEqual(result[0].median_frames_per_second,1.5)
    def test_mismatch_between_repetitions(self):
        calls=[]
        def measure(factory,profiles,**kw):
            calls.append(1)
            return tuple(EncodingMeasurement(p,2,100,1.,str(len(calls))) for p in profiles)
        with patch("video_engine.encoding_benchmark.benchmark_encoding",side_effect=measure):
            with self.assertRaisesRegex(ValueError,"between repetitions"):
                benchmark_repeated(lambda:iter(()),self.profiles,width=2,height=2,fps=2)
    @unittest.skipUnless(shutil.which("ffmpeg"),"FFmpeg required")
    def test_actual(self):
        r=benchmark_repeated(lambda:iter([bytes([0,80,100,255])*256]*3),self.profiles,width=16,height=16,fps=3,repetitions=2)
        self.assertEqual(r[0].input_sha256,r[1].input_sha256)
        self.assertTrue(all(x.repetitions==2 and x.median_output_bytes>0 for x in r))
