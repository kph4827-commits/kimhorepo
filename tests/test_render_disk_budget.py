import unittest,tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from video_engine.render_disk_budget import estimate_render_disk,RenderDiskBudget
from video_engine.checkpoint_movie import make_checkpointed_movie
from video_engine.checkpoint_storage import InsufficientDiskSpace

class RenderDiskTests(unittest.TestCase):
    def test_shared_volume_not_double_counted(self):
        self.assertFalse(RenderDiskBudget(70,60,10,100,100,True).sufficient)
        self.assertTrue(RenderDiskBudget(70,60,10,100,100,False).sufficient)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"db";o=Path(d)/"out"
            with patch("video_engine.render_disk_budget.shutil.disk_usage",return_value=SimpleNamespace(free=100)):
                r=estimate_render_disk(p,o,missing_frame_bytes=1,output_estimate_bytes=1,reserve_bytes=0)
            self.assertTrue(r.same_volume);self.assertFalse(r.sufficient)
    def test_rejects_before_renderer_and_preserves_output(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"db";o=Path(d)/"out.mp4";o.write_bytes(b"previous")
            with patch("video_engine.render_disk_budget.shutil.disk_usage",return_value=SimpleNamespace(free=0)):
                with self.assertRaises(InsufficientDiskSpace):
                    make_checkpointed_movie(lambda *_:self.fail("rendered"),o,p,input_fingerprint="a",renderer_version="v",width=4,height=4,fps=4,duration=1,max_raw_bytes=256,disk_reserve_bytes=0,exclusive=True)
            self.assertEqual(o.read_bytes(),b"previous")
    def test_resume_budget_uses_missing_payload(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"db";o=Path(d)/"out"
            opts=dict(input_fingerprint="a",renderer_version="v",width=4,height=4,fps=4,duration=1,max_raw_bytes=256)
            with patch("video_engine.checkpoint_movie.encode_mp4",side_effect=lambda frames,*a:len(list(frames))):
                make_checkpointed_movie(lambda *_:b"x"*64,o,p,**opts)
                with patch("video_engine.checkpoint_movie.require_render_disk") as check:
                    r=make_checkpointed_movie(lambda *_:self.fail("rerendered"),o,p,disk_reserve_bytes=0,**opts)
                    self.assertEqual(check.call_args.kwargs["missing_frame_bytes"],0)
                    self.assertEqual(r.reused,4)
