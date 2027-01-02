import unittest,tempfile,json
from pathlib import Path
from unittest.mock import patch
from video_engine.blender_smoke import plan_render_geometry,render_blender_motion_smoke,_write_motion_input
class UniqueGeometryBudget(unittest.TestCase):
    def test_budget_and_sparse(self):
        a=dict(shoulder=[0,0,0],elbow=[1,0,0],hand=[1,1,0],meta="x")
        b=dict(a,hand=[1,0,1]);m=dict(schema_version=1,fps=24,poses=[a,b,a])
        with patch("shutil.which",side_effect=AssertionError("early check")):
            with self.assertRaisesRegex(ValueError,"Unique geometry budget"):render_blender_motion_smoke(frames=3,motion=m,max_unique_geometries=1)
        p=plan_render_geometry(frames=3,motion=m,reuse_static_frames=True,reuse_repeated_frames=True,max_unique_geometries=2)
        self.assertEqual(p["reuse_sources"],[None,None,0])
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"m.json";_write_motion_input(path,m,reuse_sources=p["reuse_sources"],geometry_only=True)
            self.assertEqual(json.loads(path.read_text())["poses"],[{k:a[k] for k in ("shoulder","elbow","hand")},{k:b[k] for k in ("shoulder","elbow","hand")},None])
