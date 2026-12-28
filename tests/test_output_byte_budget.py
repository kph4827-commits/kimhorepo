import tempfile,unittest,shutil
from pathlib import Path
from video_engine.blender_smoke import render_blender_motion_smoke
class OutputByteBudget(unittest.TestCase):
    def test_invalid(self):
        for kw in (dict(max_output_bytes=10),dict(encode=True,max_output_bytes=True)):
            with self.assertRaisesRegex(ValueError,"byte budget"):render_blender_motion_smoke(**kw)
    @unittest.skipUnless(all(shutil.which(x) for x in ("blender","ffmpeg","ffprobe")),"tools unavailable")
    def test_reject_before_publish(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"clip.mp4"
            with self.assertRaisesRegex(ValueError,"byte budget exceeded"):
                render_blender_motion_smoke(frames=2,resolution=(64,64),samples=1,encode=True,output_path=p,max_output_bytes=1)
            self.assertFalse(p.exists())
