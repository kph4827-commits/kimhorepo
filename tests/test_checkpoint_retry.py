import unittest,tempfile
from pathlib import Path
from unittest.mock import patch
from video_engine.checkpoint_movie import retry_checkpointed_movie,make_checkpointed_movie,RenderCancelled
from video_engine.encode import EncoderFailure
class CheckpointRetryTests(unittest.TestCase):
    def options(self):
        return dict(input_fingerprint="retry",renderer_version="v",width=4,height=4,fps=4,duration=1,max_raw_bytes=256)
    def test_retry_and_progress(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"db";p=Path(d)/"out";p.write_bytes(b"old");calls=[];retries=[];events=[]
            def encode(frames,path,*args):
                n=len(list(frames));calls.append(n)
                self.assertEqual(p.read_bytes(),b"old")
                if len(calls)==1:raise EncoderFailure("simulated transient")
                Path(path).write_bytes(b"new");return n
            with patch("video_engine.checkpoint_movie.encode_mp4",side_effect=encode):
                r=retry_checkpointed_movie(lambda *_:b"x"*64,p,db,retry_if=lambda e:True,on_retry=lambda n,e:retries.append(n),progress=events.append,progress_interval=3,**self.options())
            self.assertEqual((r.reused,r.rendered),(4,0));self.assertEqual(retries,[1]);self.assertEqual(p.read_bytes(),b"new")
            self.assertEqual([e.prepared for e in events if e.stage=="frame_prepared"],[3,4,3,4])
    def test_no_retry_cancel(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"out";db=Path(d)/"db";calls=[]
            with self.assertRaises(RenderCancelled):retry_checkpointed_movie(lambda *_:b"x"*64,p,db,retry_if=lambda e:calls.append(e),cancel_requested=lambda:True,**self.options())
            self.assertEqual(calls,[])
    def test_retry_cap(self):
        with tempfile.TemporaryDirectory() as d,patch("video_engine.checkpoint_movie.make_checkpointed_movie",side_effect=EncoderFailure("persistent")) as fn:
            with self.assertRaises(EncoderFailure):retry_checkpointed_movie(None,Path(d)/"out",Path(d)/"db",retry_if=lambda e:True,max_attempts=3,**self.options())
            self.assertEqual(fn.call_count,3)
