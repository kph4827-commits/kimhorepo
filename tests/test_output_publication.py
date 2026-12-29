import errno,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from video_engine.blender_smoke import _publish_verified_mp4
class OutputPublication(unittest.TestCase):
    def test_link_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"verified.mp4";p.write_bytes(b"movie");out=Path(d)/"delivered.mp4"
            with patch("shutil.copyfileobj",side_effect=AssertionError("redundant copy")):
                self.assertEqual(_publish_verified_mp4(p,out),"hardlink")
            self.assertEqual(p.stat().st_ino,out.stat().st_ino);self.assertEqual(out.stat().st_mode&0o777,0o600)
            with self.assertRaises(FileExistsError):_publish_verified_mp4(p,out)
            p.unlink();self.assertEqual(out.read_bytes(),b"movie")
    def test_cross_device_fallback(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"verified.mp4";p.write_bytes(b"movie");out=Path(d)/"delivered.mp4";link=os.link
            def cross(source,dest):
                if source==p:raise OSError(errno.EXDEV,"different device")
                return link(source,dest)
            with patch("os.link",side_effect=cross):
                self.assertEqual(_publish_verified_mp4(p,out),"staged_copy")
            self.assertEqual(out.read_bytes(),b"movie");self.assertEqual(sorted(x.name for x in Path(d).iterdir()),["delivered.mp4","verified.mp4"])
