import unittest,tempfile
from pathlib import Path
from unittest.mock import patch
from video_engine.checkpoint_movie import make_checkpointed_movie
from video_engine.checkpoint_storage import InsufficientDiskSpace,cache_stats

class DiskMonitorTests(unittest.TestCase):
    def options(self):
        return dict(input_fingerprint="asset",renderer_version="v",width=4,height=4,fps=4,duration=1,max_raw_bytes=256)
    def test_periodic_failure_saves_checkpoint(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"db";out=Path(d)/"out";out.write_bytes(b"old")
            amounts=[]
            def space(*args,**kw):
                amounts.append(kw["missing_frame_bytes"])
                if len(amounts)==2:raise InsufficientDiskSpace("simulated")
            def encode(frames,*args):return len(list(frames))
            with patch("video_engine.checkpoint_movie.require_render_disk",side_effect=space),patch("video_engine.checkpoint_movie.encode_mp4",side_effect=encode):
                with self.assertRaises(InsufficientDiskSpace):make_checkpointed_movie(lambda *_:b"x"*64,out,db,**self.options(),disk_reserve_bytes=0,disk_check_interval=2)
            self.assertEqual(amounts,[256,128]);self.assertEqual(cache_stats(db).saved_frames,2)
            self.assertEqual(out.read_bytes(),b"old")
    def test_publication_limit_preserves_existing(self):
        for exclusive in (False,True):
            with tempfile.TemporaryDirectory() as d:
                db=Path(d)/"db";out=Path(d)/"out";out.write_bytes(b"old")
                def encode(frames,path,*args):
                    n=len(list(frames));Path(path).write_bytes(b"x"*20);return n
                with patch("video_engine.checkpoint_movie.encode_mp4",side_effect=encode):
                    with self.assertRaisesRegex(ValueError,"publication limit"):
                        make_checkpointed_movie(lambda *_:b"x"*64,out,db,**self.options(),exclusive=exclusive,max_output_bytes=10)
                self.assertEqual(out.read_bytes(),b"old");self.assertEqual(cache_stats(db).saved_frames,4)
