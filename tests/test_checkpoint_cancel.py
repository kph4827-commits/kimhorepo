import unittest,tempfile
from pathlib import Path
from unittest.mock import patch
from video_engine.checkpoint_movie import make_checkpointed_movie,RenderCancelled
from video_engine.checkpoint_storage import cache_stats

class CancelTests(unittest.TestCase):
    def opts(self):
        return dict(input_fingerprint="a",renderer_version="v",width=4,height=4,fps=4,duration=1,max_raw_bytes=256)
    def test_already_cancelled(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"db";out=Path(d)/"out"
            with self.assertRaises(RenderCancelled):make_checkpointed_movie(None,out,db,cancel_requested=lambda:True,**self.opts())
            self.assertFalse(db.exists())
    def test_midway_then_resume(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"db";out=Path(d)/"out";out.write_bytes(b"old");calls=[]
            def render(i,t):calls.append(i);return b"x"*64
            def encode(frames,path,*args):
                n=len(list(frames));Path(path).write_bytes(b"new");return n
            with patch("video_engine.checkpoint_movie.encode_mp4",side_effect=encode):
                with self.assertRaises(RenderCancelled):make_checkpointed_movie(render,out,db,cancel_requested=lambda:len(calls)>=2,**self.opts())
                self.assertEqual(out.read_bytes(),b"old");self.assertEqual(cache_stats(db).saved_frames,2)
                r=make_checkpointed_movie(render,out,db,cancel_requested=lambda:False,**self.opts())
            self.assertEqual((r.reused,r.rendered),(2,2));self.assertEqual(out.read_bytes(),b"new")
    def test_late_cancellation(self):
        for exclusive in (False,True):
            with tempfile.TemporaryDirectory() as d:
                db=Path(d)/"db";out=Path(d)/"out";out.write_bytes(b"old");flag=[]
                def encode(frames,path,*args):
                    n=len(list(frames));Path(path).write_bytes(b"new");flag.append(1);return n
                with patch("video_engine.checkpoint_movie.encode_mp4",side_effect=encode):
                    with self.assertRaises(RenderCancelled):make_checkpointed_movie(lambda *_:b"x"*64,out,db,cancel_requested=lambda:bool(flag),exclusive=exclusive,**self.opts())
                self.assertEqual(out.read_bytes(),b"old");self.assertEqual(cache_stats(db).saved_frames,4)
