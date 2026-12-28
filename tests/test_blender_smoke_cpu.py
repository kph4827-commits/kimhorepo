import shutil,unittest
from video_engine.blender_smoke import render_blender_cpu_smoke
class BlenderSmokeTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("blender"),"Blender not installed")
    def test_original_asset_render(self):
        r=render_blender_cpu_smoke()
        self.assertEqual(r["status"],"pass");self.assertEqual(r["device"],"CPU")
        self.assertEqual(r["resolution"],[96,96]);self.assertGreater(r["bytes"],100)
        print("BLENDER_CPU_SMOKE",r)
    def test_invalid_timeout(self):
        with self.assertRaises(ValueError):render_blender_cpu_smoke(timeout=0)
