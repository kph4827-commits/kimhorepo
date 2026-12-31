import unittest,tempfile,time
from pathlib import Path
from unittest.mock import patch
from video_engine.staged_watch import StagedOutputWatch
from video_engine.checkpoint_movie import make_checkpointed_movie
from video_engine.checkpoint_storage import cache_stats

class WatchTests(unittest.TestCase):
    def test_latched_error(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"tmp.mp4"
            with StagedOutputWatch(d,10,.01) as w:
                p.write_bytes(b"x"*20)
                self.assertTrue(w._failed.wait(.5))
                p.unlink()
                with self.assertRaisesRegex(ValueError,"Background"):w.check()
            self.assertFalse(w._thread.is_alive())
    def test_render_interrupt_and_existing_output(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"db";out=Path(d)/"out";out.write_bytes(b"old")
            def encode(frames,path,*args):
                next(frames)
                Path(path).with_name("temp.mp4").write_bytes(b"x"*100)
                time.sleep(.06)
                next(frames)
            with patch("video_engine.checkpoint_movie.encode_mp4",side_effect=encode):
                with self.assertRaisesRegex(ValueError,"Background"):
                    make_checkpointed_movie(lambda *_:b"x"*64,out,db,input_fingerprint="asset",renderer_version="v",width=4,height=4,fps=4,duration=1,max_raw_bytes=256,max_output_bytes=50,output_poll_seconds=.01)
            self.assertEqual(out.read_bytes(),b"old");self.assertEqual(cache_stats(db).saved_frames,1)
