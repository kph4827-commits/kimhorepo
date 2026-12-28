import tempfile,unittest,json
from pathlib import Path
from unittest.mock import patch
from video_engine.blender_smoke import _write_motion_input,render_blender_motion_smoke
class GeometryOnlyInput(unittest.TestCase):
    def test_metadata_omitted(self):
        a=dict(shoulder=[.6,0,1.65],elbow=[.7,0,1.15],hand=[1.,0,.9],clamped=False,metadata="x"*1000)
        m=dict(schema_version=1,fps=24,poses=[a,a])
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"poses.json";full=_write_motion_input(p,m);small=_write_motion_input(p,m,geometry_only=True)
            self.assertEqual(set(json.loads(p.read_text())["poses"][0]),{"shoulder","elbow","hand"})
            self.assertLess(small,full);self.assertIn("metadata",m["poses"][0])
            print("GEOMETRY_INPUT full=%d compact=%d"%(full,small))
        with patch("shutil.which",return_value="/fake/blender"),patch("subprocess.run",side_effect=AssertionError("unnecessary process")):
            with self.assertRaisesRegex(ValueError,"input byte budget exceeded"):render_blender_motion_smoke(frames=2,motion=m,max_motion_input_bytes=1)
