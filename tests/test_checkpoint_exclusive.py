import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from threading import Event,Thread
import sqlite3
import shutil
from video_engine.checkpoint_movie import make_checkpointed_movie
from video_engine.work_lease import LeaseBusy,LeaseLost

class ExclusiveMovieTests(unittest.TestCase):
    def opts(self):
        return dict(input_fingerprint="asset",renderer_version="r1",width=16,height=16,fps=2,duration=1,
            max_raw_bytes=65536,exclusive=True)
    def fake_encode(self,frames,dest,*args):
        n=len(list(frames));Path(dest).write_bytes(b"new");return n
    def test_duplicate_job_blocked(self):
        with tempfile.TemporaryDirectory() as d,patch("video_engine.checkpoint_movie.encode_mp4",side_effect=self.fake_encode):
            db=Path(d)/"cache.db";out=Path(d)/"out.mp4"
            entered,finish=Event(),Event();errors=[]
            def source(i,t):
                entered.set()
                if not finish.wait(5):raise RuntimeError("timeout")
                return bytes([i])*1024
            def work():
                try:make_checkpointed_movie(source,out,db,**self.opts())
                except Exception as e:errors.append(e)
            worker=Thread(target=work);worker.start()
            try:
                self.assertTrue(entered.wait(5))
                with self.assertRaises(LeaseBusy):make_checkpointed_movie(source,out,db,**self.opts())
            finally:finish.set();worker.join(5)
            self.assertFalse(worker.is_alive());self.assertEqual(errors,[])
            self.assertEqual(out.read_bytes(),b"new")
    def test_expired_lease_cannot_publish(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"cache.db";out=Path(d)/"out.mp4";out.write_bytes(b"old")
            def lose(frames,dest,*a):
                n=self.fake_encode(frames,dest,*a)
                with sqlite3.connect(db) as con:con.execute("UPDATE work_lease SET expires=0")
                return n
            with patch("video_engine.checkpoint_movie.encode_mp4",side_effect=lose):
                with self.assertRaises(LeaseLost):make_checkpointed_movie(lambda i,t:bytes([i])*1024,out,db,**self.opts())
            self.assertEqual(out.read_bytes(),b"old")
    @unittest.skipUnless(shutil.which("ffmpeg"),"FFmpeg required")
    def test_real_export_and_reuse(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"out.mp4";db=Path(d)/"cache.db"
            a=make_checkpointed_movie(lambda i,t:bytes([i,40,50,255])*256,p,db,**self.opts())
            b=make_checkpointed_movie(lambda *a:self.fail("unexpected render"),p,db,**self.opts())
            self.assertEqual((a.rendered,b.reused),(2,2))
            self.assertGreater(p.stat().st_size,0)
