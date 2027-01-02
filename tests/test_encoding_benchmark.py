import unittest,shutil
from unittest.mock import patch
from pathlib import Path
from video_engine.encode import CPUEncodingProfile
from video_engine.encoding_benchmark import benchmark_encoding

class EncodingBenchmarkTests(unittest.TestCase):
    def setUp(self):
        self.profiles=(CPUEncodingProfile(18,"fast"),CPUEncodingProfile(32,"fast"))
    def fake(self,frames,dest,*args,**kw):
        frames=list(frames)
        Path(dest).write_bytes(b"x"*len(frames))
        return len(frames)
    def test_replay_digest_and_cleanup(self):
        made=[]
        def factory():
            made.append(1)
            return iter([b"a"*16,b"b"*16])
        paths=[]
        def fake(frames,dest,*a,**kw):
            paths.append(dest)
            return self.fake(frames,dest,*a,**kw)
        with patch("video_engine.encoding_benchmark.encode_mp4",side_effect=fake):
            results=benchmark_encoding(factory,self.profiles,width=2,height=2,fps=2)
        self.assertEqual(len(made),2)
        self.assertEqual(results[0].input_sha256,results[1].input_sha256)
        self.assertTrue(all(r.frames==2 and r.output_bytes==2 for r in results))
        self.assertTrue(all(not p.exists() for p in paths))
    def test_different_stream_and_limit(self):
        inputs=iter([b"a"*16,b"b"*16])
        with patch("video_engine.encoding_benchmark.encode_mp4",side_effect=self.fake):
            with self.assertRaisesRegex(ValueError,"input changed"):
                benchmark_encoding(lambda:iter([next(inputs)]),self.profiles,width=2,height=2,fps=2)
            with self.assertRaisesRegex(ValueError,"frame limit"):
                benchmark_encoding(lambda:iter([b"a"*16]*2),self.profiles,width=2,height=2,fps=2,max_frames=1)
    @unittest.skipUnless(shutil.which("ffmpeg"),"FFmpeg required")
    def test_actual(self):
        results=benchmark_encoding(lambda:iter([b"\x00\x55\x77\xff"*256]*3),self.profiles,width=16,height=16,fps=3)
        self.assertTrue(all(r.frames==3 and r.output_bytes>0 for r in results))
