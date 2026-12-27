import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from video_engine.checkpoint_movie import make_checkpointed_movie
from video_engine.checkpoint_storage import cache_stats

class StagedMonitorTests(unittest.TestCase):
    def test_abort_before_next_frame(self):
        for exclusive in (False,True):
            with tempfile.TemporaryDirectory() as d:
                db=Path(d)/"db";out=Path(d)/"out";out.write_bytes(b"old")
                def encode(frames,path,*args):
                    next(frames);Path(path).with_name("ffmpeg-tmp.mp4").write_bytes(b"x"*100)
                    next(frames)
                with patch("video_engine.checkpoint_movie.encode_mp4",side_effect=encode):
                    with self.assertRaisesRegex(ValueError,"monitored output limit"):
                        make_checkpointed_movie(lambda *_:b"x"*64,out,db,input_fingerprint="asset",renderer_version="v",width=4,height=4,fps=4,duration=1,max_raw_bytes=256,exclusive=exclusive,max_output_bytes=50)
                self.assertEqual(out.read_bytes(),b"old");self.assertEqual(cache_stats(db).saved_frames,1)
                self.assertEqual(list(Path(d).glob("**/*.mp4")),[])
