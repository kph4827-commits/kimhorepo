import json
import math
import struct
import tempfile
import unittest
from pathlib import Path

from video_engine.character_asset_cache import _check_format, materialize_character_assets
from video_engine.procedural_character3d import (
    build_procedural_character_glb, ProceduralCharacter3DGenerator, MODEL_ID,
)


def glb(path):
    data=path.read_bytes();size=struct.unpack_from("<I",data,12)[0]
    return json.loads(data[20:20+size]),data[28+size:]


def rows(doc,blob,index):
    a=doc["accessors"][index];v=doc["bufferViews"][a["bufferView"]]
    widths={"SCALAR":1,"VEC3":3,"VEC4":4,"MAT4":16};fmt=struct.Struct("<"+{5121:"B",5123:"H",5126:"f"}[a["componentType"]]*widths[a["type"]])
    return [fmt.unpack_from(blob,v.get("byteOffset",0)+i*fmt.size) for i in range(a["count"])]


class ProceduralCharacter3DTests(unittest.TestCase):
    def test_deterministic_seeded_style_and_verified_skin_morph_animation(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);a=root/"a.glb";b=root/"b.glb";scout=root/"scout.glb"
            opts=dict(prompt="Original armored guardian wave",seed=27,outfit_color="#27838e")
            report=build_procedural_character_glb(a,**opts)
            self.assertEqual(report,build_procedural_character_glb(b,**opts))
            self.assertEqual(a.read_bytes(),b.read_bytes())
            other=build_procedural_character_glb(scout,"Original agile scout",27,outfit_color="#cb863a")
            self.assertEqual((report["style"],other["style"],report["gesture"],other["gesture"]),("guardian","scout","wave","ready"))
            self.assertNotEqual(a.read_bytes(),scout.read_bytes())
            cap=_check_format(a,verify_skin_weights=True,verify_morph_payload=True)
            self.assertEqual(cap["joint_node_count"],15)
            self.assertTrue(cap["skin_weights_valid"] and cap["morph_payload_valid"])
            self.assertEqual(cap["skin_weight_vertices_checked"],report["vertices"])
            self.assertEqual(cap["morph_target_names"],["Blink","Smile"])
            self.assertEqual(cap["animation_timing"]["clips"],[{"start_seconds":0.,"end_seconds":1.}])
            self.assertEqual(cap["animation_timing"]["unique_time_accessors"],1)
            self.assertLess(report["bytes"],1024*1024)

    def test_closed_parts_unit_normals_quantized_weights_and_animation_loop(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"output.glb";report=build_procedural_character_glb(p,"Original guardian wave",21)
            doc,blob=glb(p);mesh=doc["meshes"][0]
            total=0
            for primitive in mesh["primitives"]:
                attrs=primitive["attributes"];pos=rows(doc,blob,attrs["POSITION"]);norm=rows(doc,blob,attrs["NORMAL"])
                weights=rows(doc,blob,attrs["WEIGHTS_0"]);idx=rows(doc,blob,primitive["indices"])
                self.assertTrue(doc["accessors"][attrs["WEIGHTS_0"]]["normalized"])
                self.assertTrue(all(w==(255,0,0,0) for w in weights))
                self.assertTrue(all(abs(math.sqrt(sum(x*x for x in n))-1)<1e-5 for n in norm))
                self.assertTrue(all(0<=i[0]<len(pos) for i in idx))
                for a,b,c in zip(idx[::3],idx[1::3],idx[2::3]):
                    p0,p1,p2=pos[a[0]],pos[b[0]],pos[c[0]]
                    x=tuple(y-z for y,z in zip(p1,p0));y=tuple(y-z for y,z in zip(p2,p0))
                    cross=(x[1]*y[2]-x[2]*y[1],x[2]*y[0]-x[0]*y[2],x[0]*y[1]-x[1]*y[0])
                    self.assertGreater(sum(t*t for t in cross),1e-18)
                    self.assertGreater(sum(t*s for t,s in zip(cross,norm[a[0]])),0)
                total+=len(pos)
            self.assertEqual(total,report["vertices"])
            animation=doc["animations"][0]
            for channel in animation["channels"]:
                sampler=animation["samplers"][channel["sampler"]]
                output=rows(doc,blob,sampler["output"]);path=channel["target"]["path"]
                tail=2 if path=="weights" else 1
                for first,last in zip(output[:tail],output[-tail:]):
                    for a,b in zip(first,last):self.assertAlmostEqual(a,b,places=6)
                self.assertGreater(len(set(output)),1)

    def test_shape_seed_changes_even_with_fixed_color(self):
        with tempfile.TemporaryDirectory() as d:
            a=Path(d)/"a.glb";b=Path(d)/"b.glb"
            for p,seed in ((a,8),(b,9)):build_procedural_character_glb(p,"Original explorer",seed,outfit_color="#123456")
            d1,b1=glb(a);d2,b2=glb(b)
            p1=d1["meshes"][0]["primitives"][0]["attributes"]["POSITION"];p2=d2["meshes"][0]["primitives"][0]["attributes"]["POSITION"]
            self.assertNotEqual(rows(d1,b1,p1),rows(d2,b2,p2))

    def test_profiles_are_versioned_and_inputs_fail_before_write(self):
        default=ProceduralCharacter3DGenerator();fine=ProceduralCharacter3DGenerator(samples=8)
        self.assertEqual(default.model_id,MODEL_ID);self.assertNotEqual(default.model_version,fine.model_version)
        for settings in ({"samples":True},{"resolution":(65,64)},{"lighting_preset":"unknown"},{"denoise":1}):
            with self.assertRaises(ValueError):ProceduralCharacter3DGenerator(**settings)
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"a.glb"
            for bad in ({"prompt":""},{"seed":True},{"outfit_color":"red"}):
                with self.assertRaises(ValueError):build_procedural_character_glb(path,**{"prompt":"Original scout","seed":1,**bad})
                self.assertFalse(path.exists())
            build_procedural_character_glb(path,"Original scout",1)
            before=path.read_bytes()
            with self.assertRaises(FileExistsError):build_procedural_character_glb(path,"Other scout",2)
            self.assertEqual(path.read_bytes(),before)
            with self.assertRaisesRegex(ValueError,"profile mismatch"):
                default({"model_id":MODEL_ID,"model_version":fine.model_version,"dimension":"3d","reference":None},Path(d),None)
            with self.assertRaisesRegex(ValueError,"image reference"):
                default({"model_id":MODEL_ID,"model_version":default.model_version,"dimension":"3d","reference":{}},Path(d),"ref.png")

    def test_builtin_model_version_and_preflight_before_source_access(self):
        from dataclasses import FrozenInstanceError
        default=ProceduralCharacter3DGenerator()
        self.assertEqual(ProceduralCharacter3DGenerator.from_model_version("1"),default)
        self.assertEqual(ProceduralCharacter3DGenerator.from_model_version(default.model_version),default)
        with self.assertRaises(FrozenInstanceError):default.samples=9
        with tempfile.TemporaryDirectory() as d:
            cache=Path(d)/"cache"
            opts=dict(cache_root=cache,character_id="a",prompt="Original scout",seed=1,model_id=MODEL_ID,dimension="3d")
            for extra in ({"model_version":"unknown"},{"required_view_size":(64,64)},{"reference_path":"missing.png"},{"generator":lambda *args:None},{"required_morph_targets":["NotPresent"]}):
                with self.assertRaises(ValueError):materialize_character_assets(**opts,**extra)
                self.assertFalse(cache.exists())
            with self.assertRaises(FileNotFoundError):materialize_character_assets(**opts,cache_only=True)

    def test_transparent_profile_roundtrip_and_legacy_identity(self):
        default=ProceduralCharacter3DGenerator();alpha=ProceduralCharacter3DGenerator(transparent=True)
        self.assertEqual(default.model_version,"1:cpu-preview-v2:192x192:s4:studio:d1")
        self.assertEqual(alpha.model_version,default.model_version+":a1")
        self.assertEqual(ProceduralCharacter3DGenerator.from_model_version(alpha.model_version),alpha)
        self.assertNotEqual(default,alpha)
        for version in (default.model_version+":a0",default.model_version+":a2",alpha.model_version+":a1"):
            with self.assertRaises(ValueError):ProceduralCharacter3DGenerator.from_model_version(version)
        with self.assertRaises(ValueError):ProceduralCharacter3DGenerator(transparent=1)
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            with self.assertRaisesRegex(ValueError,"profile mismatch"):
                alpha({"model_id":MODEL_ID,"model_version":default.model_version,"dimension":"3d","reference":None},root,None)
            self.assertEqual(list(root.iterdir()),[])
