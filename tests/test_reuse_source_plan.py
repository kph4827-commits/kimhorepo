import unittest,shutil,json,tempfile
from pathlib import Path
from video_engine.blender_smoke import plan_render_geometry,_write_motion_input,render_blender_motion_smoke
class ReuseSourcePlan(unittest.TestCase):
    def test_source_map(self):
        a=dict(shoulder=[.6,0,1.65],elbow=[.7,0,1.15],hand=[1.,0,.9])
        b=dict(a,hand=[.5,0,.9]);m=dict(schema_version=1,fps=24,poses=[a,b,a,a])
        p=plan_render_geometry(frames=4,motion=m,reuse_static_frames=True,reuse_repeated_frames=True)
        self.assertEqual(p["reuse_sources"],[None,None,0,0])
        self.assertEqual(plan_render_geometry(frames=4,motion=m,reuse_static_frames=True)["reuse_sources"],[None,None,None,2])
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"poses.json";_write_motion_input(path,m,reuse_sources=p["reuse_sources"])
            self.assertEqual(json.loads(path.read_text())["reuse_sources"],p["reuse_sources"])
