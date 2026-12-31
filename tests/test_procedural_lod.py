import tempfile
import unittest
from pathlib import Path
from video_engine.procedural_character3d import build_procedural_character_glb,ProceduralCharacter3DGenerator
from video_engine.character_asset_cache import _check_format

class ProceduralLODTests(unittest.TestCase):
    def test_mesh_reduction_and_skin_morph_contract(self):
        with tempfile.TemporaryDirectory() as d:
            std=Path(d)/"std.glb";low=Path(d)/"low.glb";copy=Path(d)/"copy.glb"
            a=build_procedural_character_glb(std,"Original guardian wave",27)
            b=build_procedural_character_glb(low,"Original guardian wave",27,mesh_lod="low")
            self.assertEqual(a,build_procedural_character_glb(copy,"Original guardian wave",27,mesh_lod="standard"))
            self.assertEqual(std.read_bytes(),copy.read_bytes())
            for key in ("parts","joints","materials","morph_targets","animation_keyframes"):
                self.assertEqual(a[key],b[key])
            self.assertLess(b["vertices"],a["vertices"]*.6)
            self.assertLess(b["bytes"],a["bytes"]*.6)
            cap=_check_format(low,verify_skin_weights=True,verify_morph_payload=True)
            self.assertTrue(cap["skin_weights_valid"] and cap["morph_payload_valid"])
            self.assertEqual(cap["skin_weight_vertices_checked"],b["vertices"])
            print("LOD vertices",a["vertices"],"->",b["vertices"],"; GLB bytes",a["bytes"],"->",b["bytes"])
    def test_cache_profile_identity_and_invalid_lod(self):
        default=ProceduralCharacter3DGenerator()
        low=ProceduralCharacter3DGenerator(mesh_lod="low")
        alpha=ProceduralCharacter3DGenerator(mesh_lod="low",transparent=True)
        self.assertEqual(low.model_version,default.model_version+":l1")
        self.assertEqual(alpha.model_version,default.model_version+":a1:l1")
        for profile in (default,low,alpha):
            self.assertEqual(ProceduralCharacter3DGenerator.from_model_version(profile.model_version),profile)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"bad.glb"
            with self.assertRaises(ValueError):build_procedural_character_glb(p,"Original guardian",1,mesh_lod="unknown")
            self.assertFalse(p.exists())
