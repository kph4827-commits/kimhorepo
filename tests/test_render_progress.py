import unittest,tempfile
from pathlib import Path
from unittest.mock import patch
from video_engine.checkpoint_movie import make_checkpointed_movie,RenderCancelled
from video_engine.checkpoint_storage import cache_stats
class ProgressTests(unittest.TestCase):
    def opts(self):
        return dict(input_fingerprint="a",renderer_version="v",width=4,height=4,fps=4,duration=1,max_raw_bytes=256)
    def encode(self,frames,path,*args):
        n=len(list(frames));Path(path).write_bytes(b"new");return n
    def test_cancel_and_resume_events(self):
        with tempfile.TemporaryDirectory() as d,patch("video_engine.checkpoint_movie.encode_mp4",side_effect=self.encode):
            db=Path(d)/"db";out=Path(d)/"out";out.write_bytes(b"old");events=[]
            with self.assertRaises(RenderCancelled):
                make_checkpointed_movie(lambda *_:b"x"*64,out,db,progress=events.append,cancel_requested=lambda:bool(events and events[-1].prepared>=2),**self.opts())
            self.assertEqual(out.read_bytes(),b"old");self.assertEqual(events[-1].prepared,2)
            events.clear();r=make_checkpointed_movie(lambda *_:b"x"*64,out,db,progress=events.append,**self.opts())
            self.assertEqual([x.prepared for x in events],[0,1,2,3,4,4]);self.assertEqual(events[-1].stage,"ready_to_publish")
            self.assertEqual((r.reused,r.rendered),(2,2))
    def test_callback_failure_preserves_output(self):
        with tempfile.TemporaryDirectory() as d,patch("video_engine.checkpoint_movie.encode_mp4",side_effect=self.encode):
            db=Path(d)/"db";out=Path(d)/"out";out.write_bytes(b"old")
            def event(e):
                if e.stage=="ready_to_publish":raise RuntimeError("observer failure")
            with self.assertRaisesRegex(RuntimeError,"observer failure"):
                make_checkpointed_movie(lambda *_:b"x"*64,out,db,progress=event,**self.opts())
            self.assertEqual(out.read_bytes(),b"old");self.assertEqual(cache_stats(db).saved_frames,4)
