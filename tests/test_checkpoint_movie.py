import tempfile
import unittest
import shutil
from pathlib import Path
from unittest.mock import patch
from video_engine.checkpoint_movie import make_checkpointed_movie

class CheckpointMovieTests(unittest.TestCase):
    def opts(self):
        return dict(input_fingerprint="asset1",renderer_version="v1",width=4,height=4,
                    fps=4,duration=1,max_raw_bytes=1024)
    def test_interrupt_and_resume(self):
        with tempfile.TemporaryDirectory() as d, patch("video_engine.checkpoint_movie.encode_mp4",
                 side_effect=lambda frames,*a:len(list(frames))):
            db,out=Path(d)/"db",Path(d)/"a.mp4"
            def partial(i,t):
                if i==2: raise RuntimeError("interrupt")
                return bytes([i])*64
            with self.assertRaises(RuntimeError):make_checkpointed_movie(partial,out,db,**self.opts())
            calls=[]
            result=make_checkpointed_movie(lambda i,t:calls.append(i) or bytes([i])*64,out,db,**self.opts())
            self.assertEqual(calls,[2,3])
            self.assertEqual((result.frames,result.reused,result.rendered),(4,2,2))
            opts=self.opts();opts["renderer_version"]="v2"
            with self.assertRaises(ValueError):make_checkpointed_movie(partial,out,db,**opts)
    def test_quota_and_collision(self):
        with tempfile.TemporaryDirectory() as d:
            db,out=Path(d)/"db",Path(d)/"a.mp4"
            opts=self.opts();opts["max_raw_bytes"]=255
            with self.assertRaises(MemoryError):make_checkpointed_movie(None,out,db,**opts)
            self.assertFalse(db.exists())
            with self.assertRaises(ValueError):make_checkpointed_movie(None,db,db,**self.opts())
    @unittest.skipUnless(shutil.which("ffmpeg"),"FFmpeg required")
    def test_real_cached_mp4(self):
        with tempfile.TemporaryDirectory() as d:
            db,out=Path(d)/"db",Path(d)/"a.mp4"
            opts=self.opts();opts.update(width=64,height=64,max_raw_bytes=100000)
            result=make_checkpointed_movie(lambda i,t:bytes([i,90,80,255])*4096,out,db,**opts)
            self.assertEqual(result.rendered,4)
            r=make_checkpointed_movie(lambda *a:self.fail("unexpected rerender"),out,db,**opts)
            self.assertEqual(r.reused,4)
            self.assertGreater(out.stat().st_size,0)
