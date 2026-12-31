import tempfile
import unittest
import time
from pathlib import Path
from unittest.mock import Mock,patch
from video_engine.work_lease import LeaseStore,LeaseHeartbeat,LeaseBusy,LeaseLost
from video_engine.checkpoint_movie import make_checkpointed_movie

class HeartbeatTests(unittest.TestCase):
    def test_long_lease(self):
        with tempfile.TemporaryDirectory() as d:
            s=LeaseStore(Path(d)/"x.db");token=s.acquire("scope","a",.6)
            with LeaseHeartbeat(s,token,.6,interval=.08):
                time.sleep(.85)
                with self.assertRaises(LeaseBusy):s.acquire("scope","b")
            s.release(token)
    def test_renew_failure_fails_closed(self):
        store=Mock()
        store.renew.side_effect=[None,RuntimeError("lost")]
        with self.assertRaises(LeaseLost):
            with LeaseHeartbeat(store,object(),1,interval=.01) as h:
                time.sleep(.12);h.check()
    def test_movie_slow_render(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"out.mp4";db=Path(d)/"cache.db"
            def slow(i,t):
                time.sleep(.7)
                return bytes([i])*1024
            def encoder(frames,dest,*args):
                n=len(list(frames));Path(dest).write_bytes(b"video");return n
            with patch("video_engine.checkpoint_movie.encode_mp4",side_effect=encoder):
                r=make_checkpointed_movie(slow,out,db,input_fingerprint="a",renderer_version="b",
                 width=16,height=16,fps=1,duration=1,max_raw_bytes=4096,exclusive=True,lease_ttl=.5)
            self.assertEqual(r.rendered,1)
            self.assertEqual(out.read_bytes(),b"video")
