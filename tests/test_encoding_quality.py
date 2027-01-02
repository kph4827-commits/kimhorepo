import unittest,shutil
from video_engine.encode import CPUEncodingProfile
from video_engine.encoding_benchmark import benchmark_encoding

@unittest.skipUnless(shutil.which("ffmpeg"),"FFmpeg required")
class EncodingQualityTests(unittest.TestCase):
    def test_actual_rgb(self):
        r=benchmark_encoding(lambda:iter([bytes([0,80,100,255])*256]*3),
            [CPUEncodingProfile(18,"fast"),CPUEncodingProfile(32,"fast")],width=16,height=16,fps=3,measure_quality=True)
        self.assertEqual(r[0].input_sha256,r[1].input_sha256)
        for x in r:
            self.assertEqual(x.rgb_quality.frames,3)
            self.assertLess(x.rgb_quality.mean_absolute_error,12)
            self.assertGreaterEqual(x.rgb_quality.worst_frame_mae,x.rgb_quality.mean_absolute_error-1e-8)
    def test_modified_replay(self):
        calls=[]
        def factory():
            calls.append(1)
            return iter([bytes([len(calls),80,100,255])*256])
        with self.assertRaisesRegex(ValueError,"replay input changed"):
            benchmark_encoding(factory,[CPUEncodingProfile()],width=16,height=16,fps=3,measure_quality=True)
