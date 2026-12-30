import json
import tempfile
import unittest
from unittest.mock import patch
from video_engine import character_asset_cache as c


class SceneCharacterBindingTests(unittest.TestCase):
    def setUp(self):
        self.contract={"schema_version":1,"type":"kimho_scene_contract",
            "characters":[{"id":"character_a","name":"A"},{"id":"character_b","name":"B"}],
            "scenes":[{"id":"scene_1","character_ids":["character_a","character_b"]},
                      {"id":"scene_2","character_ids":["character_a"]}]}

    def test_two_scenes_verify_each_bundle_once_and_preserve_contract(self):
        with tempfile.TemporaryDirectory() as d:
            a=c.materialize_character_assets(d,"character_a","explorer",1,views=["front"])
            b=c.materialize_character_assets(d,"character_b","mechanic",2,views=["front"])
            before=json.dumps(self.contract)
            with patch.object(c,"verify_stage_artifact",wraps=c.verify_stage_artifact) as verify:
                r=c.bind_scene_character_assets(d,self.contract,{"character_a":a["cache_key"],"character_b":b["cache_key"]})
                self.assertEqual(verify.call_count,2)
            self.assertEqual(r["verified_characters"],2)
            self.assertEqual(r["scenes"][1]["character_ids"],["character_a"])
            self.assertEqual(r["characters"]["character_a"]["cache_key"],a["cache_key"])
            self.assertEqual(r["asset_bytes"],sum(x["manifest"]["assets"]["front.png"]["bytes"] for x in (a,b)))
            self.assertEqual(json.dumps(self.contract),before)
            self.assertNotIn(d,json.dumps(r))

    def test_reject_missing_swapped_corrupted_and_budget(self):
        with tempfile.TemporaryDirectory() as d:
            a=c.materialize_character_assets(d,"character_a","explorer",1,views=["front"])
            b=c.materialize_character_assets(d,"character_b","mechanic",2,views=["front"])
            opts={"character_a":a["cache_key"],"character_b":b["cache_key"]}
            with self.assertRaisesRegex(ValueError,"Missing or unexpected"):
                c.bind_scene_character_assets(d,self.contract,{"character_a":a["cache_key"]})
            with self.assertRaisesRegex(ValueError,"ID mismatch"):
                c.bind_scene_character_assets(d,self.contract,{"character_a":b["cache_key"],"character_b":a["cache_key"]})
            with self.assertRaisesRegex(ValueError,"Invalid cached character"):
                c.bind_scene_character_assets(d,self.contract,opts,max_total_asset_bytes=10)
            a["assets"]["front.png"].write_bytes(b"bad")
            with self.assertRaisesRegex(ValueError,"Invalid cached character"):
                c.bind_scene_character_assets(d,self.contract,opts)

    def test_empty_cast_and_invalid_identity(self):
        contract={"schema_version":1,"type":"kimho_scene_contract","characters":[],"scenes":[{"id":"scene_1","character_ids":[]}]}
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(c.bind_scene_character_assets(d,contract,{})["asset_bytes"],0)
            contract["scenes"].append({"id":"scene_1","character_ids":[]})
            with self.assertRaisesRegex(ValueError,"Invalid scene"):
                c.bind_scene_character_assets(d,contract,{})


    def test_3d_consumer_cannot_silently_use_2d_preview(self):
        with tempfile.TemporaryDirectory() as d:
            a=c.materialize_character_assets(d,"character_a","explorer",1,views=["front"])
            b=c.materialize_character_assets(d,"character_b","mechanic",2,views=["front"])
            opts={"character_a":a["cache_key"],"character_b":b["cache_key"]}
            self.assertEqual(c.bind_scene_character_assets(d,self.contract,opts,required_dimension="2d")["required_dimension"],"2d")
            with self.assertRaisesRegex(ValueError,"dimension mismatch"):
                c.bind_scene_character_assets(d,self.contract,opts,required_dimension="3d")
            with self.assertRaisesRegex(ValueError,"required character dimension"):
                c.bind_scene_character_assets(d,self.contract,opts,required_dimension="fake")


    def test_required_rig_metadata_is_read_once_and_rejects_unlinked_skin(self):
        import struct
        from PIL import Image
        from pathlib import Path
        def generator(req,root,ref):
            Image.new("RGB",(16,16),"blue").save(root/"front.png")
            attrs={"POSITION":0,"JOINTS_0":1,"WEIGHTS_0":2}
            data={"asset":{"version":"2.0"},"meshes":[{"primitives":[{"attributes":attrs}]}],
                  "nodes":[{"mesh":0,"skin":0},{}],"skins":[{"joints":[1]}],
                  "accessors":[{"bufferView":0,"componentType":5126,"count":3,"type":"VEC3","min":[0,0,0],"max":[1,1,0]},
                               {"bufferView":1,"componentType":5121,"count":3,"type":"VEC4"},
                               {"bufferView":2,"componentType":5126,"count":3,"type":"VEC4"}],
                  "bufferViews":[{"buffer":0,"byteOffset":0,"byteLength":36},
                                 {"buffer":0,"byteOffset":36,"byteLength":12},
                                 {"buffer":0,"byteOffset":48,"byteLength":48}],
                  "buffers":[{"byteLength":96}],"scene":0,"scenes":[{"nodes":[0,1]}]}
            if req["seed"]==2:data["nodes"][0]["skin"]=3
            if req["seed"]==14:data["nodes"].append({"mesh":0,"skin":999})
            if req["seed"]==3:data["accessors"][2]["count"]=2
            if req["seed"]==4:data["bufferViews"][2]["byteOffset"]=60
            if req["seed"]==7:data["nodes"][0]["children"]=[1];data["nodes"][1]["children"]=[0]
            if req["seed"]==8:data["skins"][0]["skeleton"]=0
            if req["seed"]==9:data["skins"][0]["inverseBindMatrices"]=2
            extra=b""
            if req["seed"] in (10,11,12):
                data["skins"][0]["inverseBindMatrices"]=3
                data["accessors"].append({"bufferView":3,"componentType":5126,"count":1,"type":"MAT4"})
                data["bufferViews"].append({"buffer":0,"byteOffset":96,"byteLength":64})
                data["buffers"][0]["byteLength"]=160
                mat=[1. if i%5==0 else 0. for i in range(16)]
                if req["seed"]==11:mat[0]=float("nan")
                if req["seed"]==12:mat[0]=0.
                extra=struct.pack("<16f",*mat)
            raw=json.dumps(data).encode();raw+=b" "*(-len(raw)%4)
            indices=bytes([2]+[0]*11) if req["seed"]==5 else bytes(12)
            weights=[.5,0,0,0]*3 if req["seed"]==6 else [1,0,0,0]*3
            binary=struct.pack("<9f",0,0,0,1,0,0,0,1,0)+indices+struct.pack("<12f",*weights)+extra
            payload=struct.pack("<I4s",len(raw),b"JSON")+raw+struct.pack("<I4s",len(binary),b"BIN\0")+binary
            (root/"character.glb").write_bytes(struct.pack("<4sII",b"glTF",2,12+len(payload))+payload)
        with tempfile.TemporaryDirectory() as d:
            opts=dict(dimension="3d",model_id="rig-metadata-fixture",views=["front"],generator=generator)
            a=c.materialize_character_assets(d,"character_a","explorer",1,**opts,require_rig_metadata=True,require_skin_weights=True)
            self.assertEqual((a["glb_capabilities"]["skin_weights_valid"],a["glb_capabilities"]["skin_weight_vertices_checked"]),(True,3))
            selected=[{"skin_index":0,"mesh_node_ids":[0]}]
            self.assertEqual(a["glb_capabilities"]["verified_skin_mesh_nodes"],selected)
            self.assertNotIn("animation_timing",a["glb_capabilities"])
            hit=c.materialize_character_assets(d,"character_a","explorer",1,**opts,require_rig_metadata=True,require_skin_weights=True,required_skin_mesh_nodes=selected)
            self.assertTrue(hit["cache_hit"]);self.assertEqual(hit["cache_key"],a["cache_key"])
            wrong=[{"skin_index":0,"mesh_node_ids":[1]}]
            with self.assertRaisesRegex(ValueError,"required skin meshes missing"):
                c.materialize_character_assets(d,"character_a","explorer",13,**opts,require_rig_metadata=True,require_skin_weights=True,required_skin_mesh_nodes=wrong)
            with self.assertRaises(FileNotFoundError):
                c.materialize_character_assets(d,"character_a","explorer",13,**opts,cache_only=True,require_rig_metadata=True,require_skin_weights=True)
            # One valid mesh cannot hide a second malformed skinned mesh.
            with self.assertRaisesRegex(ValueError,"skin weights"):
                c.materialize_character_assets(d,"character_a","explorer",14,**opts,require_rig_metadata=True,require_skin_weights=True)
            with self.assertRaises(FileNotFoundError):
                c.materialize_character_assets(d,"character_a","explorer",14,**opts,cache_only=True,require_rig_metadata=True,require_skin_weights=True)
            permissive=c.materialize_character_assets(d,"character_a","explorer",14,**opts)
            self.assertTrue(permissive["glb_capabilities"]["rig_metadata_present"])
            with self.assertRaisesRegex(ValueError,"skin weights"):
                c.materialize_character_assets(d,"character_a","explorer",14,**opts,cache_only=True,require_rig_metadata=True,require_skin_weights=True)
            b=c.materialize_character_assets(d,"character_b","mechanic",1,**opts)
            broken=c.materialize_character_assets(d,"character_b","mechanic",2,**opts)
            self.assertEqual(a["glb_capabilities"]["joint_node_count"],1)
            self.assertFalse(broken["glb_capabilities"]["rig_metadata_present"])
            inconsistent=c.materialize_character_assets(d,"character_b","mechanic",3,**opts)
            self.assertFalse(inconsistent["glb_capabilities"]["rig_metadata_present"])
            with self.assertRaisesRegex(ValueError,"rig metadata"):
                c.materialize_character_assets(d,"character_b","mechanic",4,**opts,require_rig_metadata=True)
            self.assertTrue(a["glb_capabilities"]["rig_node_hierarchy_valid"])
            for seed in (7,8,9):
                with self.assertRaisesRegex(ValueError,"rig metadata"):
                    c.materialize_character_assets(d,"character_b","mechanic",seed,**opts,require_rig_metadata=True)
            for seed in (5,6):
                with self.assertRaisesRegex(ValueError,"skin weights"):
                    c.materialize_character_assets(d,"character_b","mechanic",seed,**opts,require_rig_metadata=True,require_skin_weights=True)
            valid=c.materialize_character_assets(d,"character_b","mechanic",10,**opts,require_rig_metadata=True,require_skin_weights=True)
            self.assertEqual(valid["glb_capabilities"]["bind_matrices_checked"],1)
            for seed in (11,12):
                with self.assertRaisesRegex(ValueError,"rig metadata"):
                    c.materialize_character_assets(d,"character_b","mechanic",seed,**opts,require_rig_metadata=True,require_skin_weights=True)
            bindings={"character_a":a["cache_key"],"character_b":b["cache_key"]}
            with patch.object(c,"_glb_capabilities",wraps=c._glb_capabilities) as check:
                r=c.bind_scene_character_assets(d,self.contract,bindings,require_rig_metadata=True,require_skin_weights=True,required_skin_mesh_nodes={"character_a":selected})
                self.assertEqual(check.call_count,2)
            self.assertEqual(r["characters"]["character_a"]["selected_skin_mesh_nodes"],selected)
            with self.assertRaisesRegex(ValueError,"required skin meshes missing"):
                c.bind_scene_character_assets(d,self.contract,bindings,require_rig_metadata=True,require_skin_weights=True,required_skin_mesh_nodes={"character_a":wrong})
            requests={cid:{"prompt":prompt,"seed":1,"dimension":"3d","model_id":"rig-metadata-fixture","views":["front"]} for cid,prompt in [("character_a","explorer"),("character_b","mechanic")]}
            plan=c.materialize_scene_character_assets(d,self.contract,requests,cache_only=True,require_rig_metadata=True,require_skin_weights=True,required_skin_mesh_nodes={"character_b":selected})
            self.assertEqual(plan["cache_hits"],2)
            self.assertEqual(plan["characters"]["character_b"]["selected_skin_mesh_nodes"],selected)
            self.assertTrue(r["characters"]["character_a"]["glb_capabilities"]["rig_metadata_present"])
            with self.assertRaisesRegex(ValueError,"rig metadata"):
                c.bind_scene_character_assets(d,self.contract,{**bindings,"character_b":broken["cache_key"]},require_rig_metadata=True)

    def test_required_rig_rejects_before_publication_and_preserves_existing_cache(self):
        from pathlib import Path
        from PIL import Image
        import struct
        def generator(req,root,ref):
            Image.new("RGB",(16,16),"blue").save(root/"front.png")
            data={"asset":{"version":"2.0"},"meshes":[{}],"buffers":[{"byteLength":12}]}
            raw=json.dumps(data).encode();raw+=b" "*(-len(raw)%4)
            payload=struct.pack("<I4s",len(raw),b"JSON")+raw+struct.pack("<I4s",12,b"BIN\0")+bytes(12)
            (root/"character.glb").write_bytes(struct.pack("<4sII",b"glTF",2,12+len(payload))+payload)
        with tempfile.TemporaryDirectory() as d:
            opts=dict(dimension="3d",model_id="local-unrigged-fixture",views=["front"],generator=generator)
            with self.assertRaisesRegex(ValueError,"rig metadata"):
                c.materialize_character_assets(d,"character_a","original",1,**opts,require_rig_metadata=True)
            self.assertFalse(list(Path(d).iterdir()))
            r=c.materialize_character_assets(d,"character_a","original",1,**opts)
            before=r["assets"]["character.glb"].read_bytes()
            with self.assertRaisesRegex(ValueError,"rig metadata"):
                c.materialize_character_assets(d,"character_a","original",1,**opts,require_rig_metadata=True)
            self.assertEqual(r["assets"]["character.glb"].read_bytes(),before)
            requests={cid:dict(prompt="original",seed=2,dimension="3d",model_id="local-unrigged-fixture",views=["front"])
                      for cid in ("character_a","character_b")}
            with self.assertRaisesRegex(ValueError,"rig metadata"):
                c.materialize_scene_character_assets(d,self.contract,requests,generators={"local-unrigged-fixture":generator},require_rig_metadata=True)
            self.assertEqual(len(list(Path(d).iterdir())),1)

    def test_storycast_generation_and_cache_resume_once_per_identity(self):
        from PIL import Image
        calls=[]
        def generate(req,root,ref):
            calls.append(req["character_id"]);Image.new("RGB",(16,16),"blue").save(root/"front.png")
        requests={cid:dict(prompt="original explorer",seed=i,model_id="local-fixture",views=["front"])
                  for i,cid in enumerate(("character_a","character_b"))}
        with tempfile.TemporaryDirectory() as d:
            with patch.object(c,"_read_character_asset",wraps=c._read_character_asset) as read:
                first=c.materialize_scene_character_assets(d,self.contract,requests,generators={"local-fixture":generate})
                self.assertEqual(read.call_count,0)
            self.assertEqual(calls,["character_a","character_b"])
            self.assertEqual((first["generated_characters"],first["cache_hits"]),(2,0))
            with patch.object(c,"_read_character_asset",wraps=c._read_character_asset) as read:
                again=c.materialize_scene_character_assets(d,self.contract,requests,cache_only=True)
                self.assertEqual(read.call_count,2)
            self.assertEqual((again["generated_characters"],again["cache_hits"]),(0,2))
            self.assertEqual(first["characters"],again["characters"])
            self.assertNotIn(d,json.dumps(again))
            with self.assertRaisesRegex(ValueError,"dimension mismatch"):
                c.materialize_scene_character_assets(d,self.contract,requests,required_dimension="3d")
            self.assertEqual(len(calls),2)

    def test_storycast_cpu_preview_and_preflight(self):
        requests={cid:dict(prompt="original explorer",seed=i,views=["front","side"])
                  for i,cid in enumerate(("character_a","character_b"))}
        with tempfile.TemporaryDirectory() as d:
            from pathlib import Path
            with self.assertRaisesRegex(ValueError,"Invalid scene character request"):
                c.materialize_scene_character_assets(d,self.contract,{**requests,"character_b":{"seed":0}})
            self.assertFalse(list(Path(d).iterdir()))
            r=c.materialize_scene_character_assets(d,self.contract,requests,required_dimension="2d")
            self.assertEqual(r["generated_characters"],2)
            self.assertEqual(len(r["characters"]["character_a"]["assets"]),2)

    def test_expected_reference_fingerprint_rejects_mismatched_local_reference(self):
        from PIL import Image
        from pathlib import Path
        from video_engine.stage_artifact import fingerprint_stage_artifact
        calls=[]
        def fixture(req,root,ref):
            calls.append(req["character_id"])
            with Image.open(ref) as img:img.save(root/"front.png")
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);ref=p/"ref.png";Image.new("RGB",(16,16),"blue").save(ref)
            fp=fingerprint_stage_artifact(ref,max_bytes=16*1024*1024)
            opts=dict(model_id="local-ref-fixture",views=["front"],reference_path=ref,expected_reference_fingerprint=fp,generator=fixture)
            first=c.materialize_character_assets(p/"cache","character_a","original",1,**opts)
            cached=c.materialize_character_assets(p/"cache","character_a","original",1,**opts)
            self.assertTrue(cached["cache_hit"]);self.assertEqual(first["cache_key"],cached["cache_key"])
            with self.assertRaisesRegex(ValueError,"fingerprint mismatch"):
                c.materialize_character_assets(p/"cache","character_a","original",1,**{**opts,"expected_reference_fingerprint":{**fp,"schema_version":True}})
            Image.new("RGB",(16,16),"red").save(ref)
            with self.assertRaisesRegex(ValueError,"fingerprint mismatch"):
                c.materialize_character_assets(p/"cache","character_a","original",1,**opts)
            self.assertEqual(calls,["character_a"])

    def test_named_morph_metadata_policy_checks_before_publish_and_on_cache_hit(self):
        import struct
        from pathlib import Path
        from PIL import Image
        calls=[]
        def fixture(req,root,ref):
            calls.append(req["seed"])
            Image.new("RGB",(16,16),"blue").save(root/"front.png")
            data={"asset":{"version":"2.0"},"nodes":[{"mesh":0}],"meshes":[{"primitives":[{"attributes":{"POSITION":0},"targets":[{"POSITION":1}]}],"extras":{"targetNames":["Smile"]}}],
                "buffers":[{"byteLength":72}],"bufferViews":[{"buffer":0,"byteOffset":0,"byteLength":36},{"buffer":0,"byteOffset":36,"byteLength":36}],
                "accessors":[{"bufferView":0,"type":"VEC3","componentType":5126,"count":3},{"bufferView":1,"type":"VEC3","componentType":5126,"count":2 if req["seed"]==2 else 3}]}
            if req["seed"]==3:data["nodes"]=[{}]
            if req["seed"]==5:
                data["meshes"][0]["primitives"]*=2 # shared accessor must be scanned only once
            if req["seed"] in (7,8,9):
                data["meshes"][0]["primitives"][0]["targets"][0]["NORMAL"]=0 if req["seed"]==7 else 1
            if req["seed"]==8:data["meshes"][0]["primitives"][0]["targets"][0]["TANGENT"]=99
            binary=struct.pack("<18f",float("inf") if req["seed"]==6 else 0,0,0,1,0,0,0,1,0,0,0,0,0,0,0,0,float("nan") if req["seed"] in (4,9) else .3,0)
            if req["seed"]>=10:
                attrs=data["meshes"][0]["primitives"][0]["attributes"]
                def add_shading(name,kind,values):
                    nonlocal binary
                    raw_values=struct.pack("<"+"f"*len(values),*values)
                    data["bufferViews"].append({"buffer":0,"byteOffset":len(binary),"byteLength":len(raw_values)})
                    attrs[name]=len(data["accessors"])
                    data["accessors"].append({"bufferView":len(data["bufferViews"])-1,"type":kind,"componentType":5126,"count":3})
                    binary+=raw_values
                add_shading("NORMAL","VEC3",[0,0,float("nan") if req["seed"]==11 else (2 if req["seed"]==14 else 1)]*3)
                add_shading("TANGENT","VEC4",[0 if req["seed"] in (15,17) else 1,0,1 if req["seed"]==17 else 0,0 if req["seed"]==12 else -1]*3)
                if req["seed"]==13:attrs["TANGENT"]=1
                if req["seed"]==16:attrs["NORMAL"]=0 # previously scanned POSITION must still fail semantic check
                if req["seed"]==18:data["meshes"][0]["primitives"]*=2
                data["buffers"][0]["byteLength"]=len(binary)
            raw=json.dumps(data).encode();raw+=b" "*(-len(raw)%4)
            body=struct.pack("<I4s",len(raw),b"JSON")+raw+struct.pack("<I4s",len(binary),b"BIN\0")+binary
            (root/"character.glb").write_bytes(struct.pack("<4sII",b"glTF",2,12+len(body))+body)
        with tempfile.TemporaryDirectory() as d:
            opts=dict(model_id="morph-fixture",views=["front"],dimension="3d",generator=fixture)
            first=c.materialize_character_assets(d,"character_a","original",1,**opts,required_morph_targets=["Smile"])
            self.assertEqual(first["glb_capabilities"]["morph_target_names"],["Smile"])
            with self.assertRaisesRegex(ValueError,"required morph targets missing"):
                c.materialize_character_assets(d,"character_a","original",1,**opts,required_morph_targets=["BlinkLeft"])
            for seed in (2,3):
                with self.assertRaisesRegex(ValueError,"required morph targets missing"):
                    c.materialize_character_assets(d,"character_a","original",seed,**opts,required_morph_targets=["Smile"])
            self.assertEqual(first["glb_capabilities"]["morph_vertices_checked"],3)
            cached=c.materialize_character_assets(d,"character_a","original",1,**opts,required_morph_targets=["Smile"])
            self.assertTrue(cached["cache_hit"]);self.assertTrue(cached["glb_capabilities"]["morph_payload_valid"])
            with self.assertRaisesRegex(ValueError,"Non-finite character morph payload"):
                c.materialize_character_assets(d,"character_a","original",4,**opts,required_morph_targets=["Smile"])
            self.assertEqual(len(list(Path(d).iterdir())),1)
            # A legacy metadata-only cache entry is also checked on strict reuse.
            c.materialize_character_assets(d,"character_a","original",4,**opts)
            with self.assertRaisesRegex(ValueError,"Non-finite character morph payload"):
                c.materialize_character_assets(d,"character_a","original",4,**opts,required_morph_targets=["Smile"])
            shared=c.materialize_character_assets(d,"character_a","original",5,**opts,required_morph_targets=["Smile"])
            self.assertEqual(shared["glb_capabilities"]["morph_accessors_checked"],1)
            self.assertEqual(shared["glb_capabilities"]["morph_vertices_checked"],3)
            self.assertEqual(shared["glb_capabilities"]["base_position_vertices_checked"],3)
            self.assertEqual(shared["glb_capabilities"]["unique_payload_accessors_checked"],2)
            for seed in (6,9):
                with self.assertRaisesRegex(ValueError,"Non-finite character morph payload"):
                    c.materialize_character_assets(d,"character_a","original",seed,**opts,required_morph_targets=["Smile"])
            with self.assertRaisesRegex(ValueError,"Invalid character morph payload accessor"):
                c.materialize_character_assets(d,"character_a","original",8,**opts,required_morph_targets=["Smile"])
            reused=c.materialize_character_assets(d,"character_a","original",7,**opts,required_morph_targets=["Smile"])
            self.assertEqual(reused["glb_capabilities"]["morph_accessors_checked"],2)
            self.assertEqual(reused["glb_capabilities"]["unique_payload_accessors_checked"],2)
            good=c.materialize_character_assets(d,"character_a","original",10,**opts,required_morph_targets=["Smile"])
            self.assertEqual(good["glb_capabilities"]["base_shading_accessors_checked"],2)
            self.assertEqual(good["glb_capabilities"]["base_shading_vertices_checked"],6)
            self.assertEqual(good["glb_capabilities"]["unique_payload_accessors_checked"],4)
            self.assertEqual(good["glb_capabilities"]["base_shading_pairs_checked"],1)
            self.assertEqual(good["glb_capabilities"]["base_shading_pair_vertices_checked"],3)
            # 36 position + 36 delta + 36 normals + 48 tangents: no duplicate shading read.
            self.assertEqual(good["glb_capabilities"]["morph_payload_bytes_read"],156)
            repeat=c.materialize_character_assets(d,"character_a","original",18,**opts,required_morph_targets=["Smile"])
            self.assertEqual(repeat["glb_capabilities"]["base_shading_pairs_checked"],1)
            self.assertEqual(repeat["glb_capabilities"]["base_shading_pair_vertices_checked"],3)
            self.assertEqual(repeat["glb_capabilities"]["morph_payload_bytes_read"],156)
            for seed,message in ((11,"Non-finite"),(12,"tangent handedness"),(13,"base shading accessor"),(14,"Non-unit"),(15,"Non-unit"),(16,"Non-unit"),(17,"Non-orthogonal")):
                with self.assertRaisesRegex(ValueError,message):
                    c.materialize_character_assets(d,"character_a","original",seed,**opts,required_morph_targets=["Smile"])
            self.assertEqual(calls,[1,2,3,4,4,5,6,9,8,7,10,18,11,12,13,14,15,16,17])

    def test_actual_animation_key_spans_deduplicate_and_reject_bad_times(self):
        import io,struct
        from video_engine.character_asset_cache import _glb_capabilities
        data={"meshes":[{}],"nodes":[{},{}],"buffers":[{"byteLength":60}],"bufferViews":[{"buffer":0,"byteLength":24,"byteStride":8},{"buffer":0,"byteOffset":24,"byteLength":36}],
              "accessors":[{"bufferView":0,"componentType":5126,"type":"SCALAR","count":3,"min":[0],"max":[999]},
                           {"bufferView":1,"componentType":5126,"type":"VEC3","count":3}],
              "animations":[{"samplers":[{"input":0,"output":1},{"input":0,"output":1}],"channels":[{"sampler":0,"target":{"node":0,"path":"translation"}},{"sampler":1,"target":{"node":1,"path":"translation"}}]},
                            {"samplers":[{"input":0,"output":1}],"channels":[{"sampler":0,"target":{"node":0,"path":"translation"}}]}]}
        class Count(io.BytesIO):
            calls=0
            def read(self,n=-1):
                self.calls+=1;return super().read(n)
        def check(times,values=(0.,)*9):
            raw=Count(struct.pack("<6f",times[0],0,times[1],0,times[2],0)+struct.pack("<9f",*values))
            return _glb_capabilities(data,morph_reader=(raw,0)),raw.calls
        r,calls=check([.125,.25,.5])
        self.assertEqual(r["animation_timing"],{"schema_version":1,"clips":[{"start_seconds":.125,"end_seconds":.5}]*2,"unique_time_accessors":1,"time_keys_checked":3,"unique_output_accessors":1,"output_values_checked":9,"output_scalar_values_read":9,"rotation_quaternions_checked":0,"clip_channel_paths":[["translation"],["translation"]],"clip_channel_counts":[2,1],"clip_channel_nodes":[{"translation":[0,1]},{"translation":[0]}],"clip_interpolations":[["LINEAR"],["LINEAR"]],"clip_joint_channel_nodes":[{},{}],"clip_skin_joint_channel_nodes":[[],[]],"verified_skin_mesh_nodes":[]})
        self.assertEqual(calls,2) # one input chunk and one output chunk across three channels
        self.assertNotIn("animation_timing",_glb_capabilities(data))
        for times in ([0,0,.5],[0,.5,.25],[-.1,.25,.5],[0,float("nan"),.5]):
            with self.assertRaisesRegex(ValueError,"animation key times"):check(times)
        with self.assertRaisesRegex(ValueError,"Non-finite animation output"):check([0,.25,.5],(float("nan"),)+(0.,)*8)
        data["accessors"][1]["count"]=2
        with self.assertRaisesRegex(ValueError,"animation output shape"):check([0,.25,.5])
        data["accessors"][1]["count"]=3
        data["animations"][0]["samplers"][0]["interpolation"]="CUBICSPLINE"
        with self.assertRaisesRegex(ValueError,"animation output shape"):check([0,.25,.5])
        data["animations"][0]["samplers"][0].pop("interpolation")
        data["animations"][0]["channels"][0]["target"]["node"]=99
        with self.assertRaisesRegex(ValueError,"animation target"):check([0,.25,.5])
        data["animations"][0]["channels"][0]["target"]["node"]=0
        data["animations"][0]["channels"][1]["target"]["node"]=0
        with self.assertRaisesRegex(ValueError,"Duplicate character animation target"):check([0,.25,.5])
        data["animations"][0]["channels"][1]["target"]["node"]=1
        data["accessors"][0]["componentType"]=5123
        with self.assertRaisesRegex(ValueError,"animation time accessor"):check([0,.25,.5])

    def test_cubic_rotation_only_checks_key_quaternions_not_tangents(self):
        import io,struct
        from video_engine.character_asset_cache import _glb_capabilities
        data={"meshes":[{}],"nodes":[{}],"buffers":[{"byteLength":104}],"bufferViews":[{"buffer":0,"byteLength":8},{"buffer":0,"byteOffset":8,"byteLength":96}],
              "accessors":[{"bufferView":0,"componentType":5126,"type":"SCALAR","count":2},{"bufferView":1,"componentType":5126,"type":"VEC4","count":6}],
              "animations":[{"samplers":[{"input":0,"output":1,"interpolation":"CUBICSPLINE"}],"channels":[{"sampler":0,"target":{"node":0,"path":"rotation"}}]}]}
        def check(q):
            rows=[(0,0,0,0),(0,0,0,1),(2,0,0,0),(0,0,0,0),q,(0,0,0,0)]
            raw=io.BytesIO(struct.pack("<26f",0,.25,*(v for row in rows for v in row)))
            return _glb_capabilities(data,morph_reader=(raw,0))["animation_timing"]
        result=check((0,0,1,0))
        self.assertEqual(result["rotation_quaternions_checked"],2)
        self.assertEqual(result["output_scalar_values_read"],24)
        self.assertEqual(result["clip_channel_nodes"],[{"rotation":[0]}])
        self.assertEqual(result["clip_interpolations"],[["CUBICSPLINE"]])
        with self.assertRaisesRegex(ValueError,"Non-unit animation rotation"):check((0,0,.5,0))

    def test_verified_joint_channels_exclude_non_joint_and_unverified_skin(self):
        import io,struct
        from video_engine.character_asset_cache import _glb_capabilities
        payload=bytearray();views=[];accessors=[]
        def add(raw,kind,component,count):
            offset=len(payload);payload.extend(raw);payload.extend(bytes(-len(payload)%4))
            views.append({"buffer":0,"byteOffset":offset,"byteLength":len(raw)})
            accessors.append({"bufferView":len(views)-1,"componentType":component,"type":kind,"count":count})
            return len(accessors)-1
        position=add(struct.pack("<9f",0,0,0,1,0,0,0,1,0),"VEC3",5126,3)
        joint=add(bytes(12),"VEC4",5121,3)
        weight=add(struct.pack("<12f",*([1,0,0,0]*3)),"VEC4",5126,3)
        times=add(struct.pack("<2f",0,.25),"SCALAR",5126,2)
        output=add(struct.pack("<8f",0,0,0,1,0,0,1,0),"VEC4",5126,2)
        data={"nodes":[{"mesh":0,"skin":0},{},{"mesh":0,"skin":1},{}],"skins":[{"joints":[1]},{"joints":[3]}],
              "meshes":[{"primitives":[{"attributes":{"POSITION":position,"JOINTS_0":joint,"WEIGHTS_0":weight}}]}],
              "buffers":[{"byteLength":len(payload)}],"bufferViews":views,"accessors":accessors,
              "animations":[{"samplers":[{"input":times,"output":output}],"channels":[{"sampler":0,"target":{"node":0,"path":"rotation"}},{"sampler":0,"target":{"node":1,"path":"rotation"}},{"sampler":0,"target":{"node":3,"path":"rotation"}}]}]}
        r=_glb_capabilities(data,skin_reader=(io.BytesIO(payload),0))
        self.assertTrue(r["skin_weights_valid"])
        timing=r["animation_timing"]
        self.assertEqual(timing["clip_channel_nodes"],[{"rotation":[0,1,3]}])
        self.assertEqual(timing["clip_joint_channel_nodes"],[{"rotation":[1,3]}])
        self.assertEqual(timing["clip_skin_joint_channel_nodes"],[[{"skin_index":0,"channels":{"rotation":[1]}},{"skin_index":1,"channels":{"rotation":[3]}}]])
        self.assertEqual(timing["verified_skin_mesh_nodes"],[{"skin_index":0,"mesh_node_ids":[0]},{"skin_index":1,"mesh_node_ids":[2]}])
        self.assertEqual(timing["unique_output_accessors"],1)
        r=_glb_capabilities(data,morph_reader=(io.BytesIO(payload),0))
        self.assertEqual(r["animation_timing"]["clip_joint_channel_nodes"],[{}])
        self.assertEqual(r["animation_timing"]["clip_skin_joint_channel_nodes"],[[]])
        self.assertEqual(r["animation_timing"]["verified_skin_mesh_nodes"],[])
        struct.pack_into("<f",payload,views[weight]["byteOffset"],.5)
        r=_glb_capabilities(data,skin_reader=(io.BytesIO(payload),0))
        self.assertFalse(r["skin_weights_valid"])
        self.assertEqual(r["animation_timing"]["clip_joint_channel_nodes"],[{}])
        self.assertEqual(r["animation_timing"]["clip_skin_joint_channel_nodes"],[[]])
        self.assertEqual(r["animation_timing"]["verified_skin_mesh_nodes"],[])


    def test_shared_skin_payload_scans_once_and_respects_joint_count(self):
        import io,struct
        from video_engine.character_asset_cache import _glb_capabilities
        position=struct.pack("<9f",0,0,0,1,0,0,0,1,0)
        indices=bytes([1,0,0,0]*3);weights=struct.pack("<12f",*([1,0,0,0]*3))
        payload=position+indices+weights
        data={"nodes":[{"mesh":0,"skin":0},{},{},{"mesh":0,"skin":1},{},{}],
              "skins":[{"joints":[1,2]},{"joints":[4,5]}],
              "meshes":[{"primitives":[{"attributes":{"POSITION":0,"JOINTS_0":1,"WEIGHTS_0":2}}]}],
              "buffers":[{"byteLength":len(payload)}],
              "bufferViews":[{"buffer":0,"byteOffset":0,"byteLength":36},{"buffer":0,"byteOffset":36,"byteLength":12},{"buffer":0,"byteOffset":48,"byteLength":48}],
              "accessors":[{"bufferView":0,"componentType":5126,"type":"VEC3","count":3},{"bufferView":1,"componentType":5121,"type":"VEC4","count":3},{"bufferView":2,"componentType":5126,"type":"VEC4","count":3}]}
        out=_glb_capabilities(data,skin_reader=(io.BytesIO(payload),0))
        self.assertTrue(out["skin_weights_valid"])
        self.assertEqual((out["skin_weight_vertices_checked"],out["skin_weight_payloads_checked"]),(3,1))
        self.assertEqual(out["verified_skin_mesh_nodes"],[{"skin_index":0,"mesh_node_ids":[0]},{"skin_index":1,"mesh_node_ids":[3]}])
        data["skins"][1]["joints"]=[4]
        invalid=_glb_capabilities(data,skin_reader=(io.BytesIO(payload),0))
        self.assertFalse(invalid["skin_weights_valid"])
        self.assertEqual(invalid["skin_weight_payloads_checked"],2)
        self.assertEqual(invalid["verified_skin_mesh_nodes"],[])
        self.assertEqual(invalid["unverified_skin_mesh_node_ids"],[3])
        data["skins"][1]["joints"]=[4,5]
        data["nodes"].append({"mesh":0,"skin":99})
        partial=_glb_capabilities(data,skin_reader=(io.BytesIO(payload),0))
        self.assertFalse(partial["skin_weights_valid"])
        self.assertEqual(partial["unverified_skin_mesh_node_ids"],[6])
        self.assertEqual(partial["skin_weight_vertices_checked"],3)

    def test_offline_reference_identity_only_resumes_verified_cache(self):
        from pathlib import Path
        from PIL import Image
        def generate(req,root,ref):
            Image.new("RGB",(8,8),"blue").save(root/"front.png")
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);ref=root/"ref.png";Image.new("RGB",(8,8),"red").save(ref)
            opts=dict(model_id="local-test",views=["front"],generator=generate,reference_path=ref)
            x=c.materialize_character_assets(root,"character_a","explorer",1,**opts)
            fp=x["manifest"]["request"]["reference"];ref.unlink()
            offline=dict(model_id="local-test",views=["front"],expected_reference_fingerprint=fp)
            a=c.materialize_character_assets(root,"character_a","explorer",1,cache_only=True,**offline)
            self.assertEqual(a["cache_key"],x["cache_key"])
            self.assertTrue(a["cache_hit"])
            with self.assertRaises(ValueError):c.materialize_character_assets(root,"character_a","explorer",1,**offline)
            with self.assertRaises(FileNotFoundError):c.materialize_character_assets(root,"character_a","explorer",2,cache_only=True,**offline)
            b=c.materialize_character_assets(root,"character_b","mechanic",2,views=["front"])
            requests={"character_a":dict(prompt="explorer",seed=1,**offline),"character_b":dict(prompt="mechanic",seed=2,views=["front"])}
            plan=c.materialize_scene_character_assets(root,self.contract,requests,cache_only=True)
            self.assertEqual(plan["cache_hits"],2)
            self.assertEqual(plan["characters"]["character_b"]["cache_key"],b["cache_key"])
            a["assets"]["front.png"].write_bytes(b"bad")
            with self.assertRaisesRegex(ValueError,"Invalid cached character"):c.materialize_character_assets(root,"character_a","explorer",1,cache_only=True,**offline)

    def test_uniform_character_views_policy_and_cache_reuse(self):
        from pathlib import Path
        from PIL import Image
        def generate(req,root,ref):
            for view in req["views"]:
                Image.new("RGB",(16,16) if view=="front" else (20,16),"blue").save(root/(view+".png"))
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            opts=dict(model_id="local-test",views=["front","side"],generator=generate)
            with self.assertRaisesRegex(ValueError,"view size mismatch"):
                c.materialize_character_assets(root,"character_a","explorer",1,required_view_size=(16,16),**opts)
            self.assertEqual(list(root.iterdir()),[])
            x=c.materialize_character_assets(root,"character_a","explorer",1,**opts)
            with self.assertRaisesRegex(ValueError,"view size mismatch"):
                c.materialize_character_assets(root,"character_a","explorer",1,cache_only=True,required_view_size=(16,16),**opts)
            self.assertTrue(x["assets"]["front.png"].is_file())
            requests={cid:dict(prompt="explorer",seed=i,views=["front","side"]) for i,cid in enumerate(("character_a","character_b"),1)}
            plan=c.materialize_scene_character_assets(root,self.contract,requests,required_view_size=(128,160))
            self.assertEqual(plan["required_view_size"],[128,160])
            plan2=c.bind_scene_character_assets(root,self.contract,{k:v["cache_key"] for k,v in plan["characters"].items()},required_view_size=[128,160])
            self.assertEqual(plan2["required_view_size"],[128,160])
            with self.assertRaisesRegex(ValueError,"Invalid required character view size"):
                c.materialize_scene_character_assets(root,self.contract,requests,required_view_size=(True,160))

    def test_distinct_view_fingerprints_reject_duplicate_images_without_extra_decode(self):
        from pathlib import Path
        from PIL import Image
        def duplicate(req,root,ref):
            for view in req["views"]:
                Image.new("RGB",(16,16),"blue").save(root/(view+".png"))
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            opts=dict(model_id="local-test",views=["front","side"],generator=duplicate)
            with self.assertRaisesRegex(ValueError,"Duplicate character view"):
                c.materialize_character_assets(root,"character_a","explorer",1,require_distinct_views=True,**opts)
            self.assertEqual(list(root.iterdir()),[])
            x=c.materialize_character_assets(root,"character_a","explorer",1,**opts)
            with self.assertRaisesRegex(ValueError,"Duplicate character view"):
                c.materialize_character_assets(root,"character_a","explorer",1,cache_only=True,require_distinct_views=True,**opts)
            self.assertTrue(x["assets"]["front.png"].is_file())
            requests={cid:dict(prompt="explorer",seed=i,views=["front","side","back"]) for i,cid in enumerate(("character_a","character_b"),1)}
            plan=c.materialize_scene_character_assets(root,self.contract,requests,require_distinct_views=True)
            self.assertTrue(plan["require_distinct_views"])
            bindings={k:v["cache_key"] for k,v in plan["characters"].items()}
            with patch.object(c,"_check_image",side_effect=AssertionError("unexpected extra image decode")):
                result=c.bind_scene_character_assets(root,self.contract,bindings,require_distinct_views=True)
            self.assertTrue(result["require_distinct_views"])
            with self.assertRaisesRegex(ValueError,"distinct character view policy"):
                c.materialize_scene_character_assets(root,self.contract,requests,require_distinct_views=1)

    def test_distinct_pixels_detects_reencoded_duplicate_views(self):
        from pathlib import Path
        from PIL import Image,PngImagePlugin
        def duplicate(req,root,ref):
            for view in req["views"]:
                info=PngImagePlugin.PngInfo();info.add_text("view",view)
                Image.new("RGB",(16,80),"blue").save(root/(view+".png"),pnginfo=info)
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            opts=dict(model_id="local-test",views=["front","side"],generator=duplicate)
            with self.assertRaisesRegex(ValueError,"Duplicate character view"):
                c.materialize_character_assets(root,"character_a","explorer",1,require_distinct_view_pixels=True,**opts)
            self.assertEqual(list(root.iterdir()),[])
            x=c.materialize_character_assets(root,"character_a","explorer",1,require_distinct_views=True,**opts)
            self.assertNotEqual(x["manifest"]["assets"]["front.png"]["sha256"],x["manifest"]["assets"]["side.png"]["sha256"])
            with self.assertRaisesRegex(ValueError,"Duplicate character view"):
                c.materialize_character_assets(root,"character_a","explorer",1,cache_only=True,require_distinct_view_pixels=True,**opts)
            requests={cid:dict(prompt="explorer",seed=i,views=["front","side","back"]) for i,cid in enumerate(("character_a","character_b"),1)}
            plan=c.materialize_scene_character_assets(root,self.contract,requests,require_distinct_view_pixels=True)
            self.assertTrue(plan["require_distinct_view_pixels"])
            bind=c.bind_scene_character_assets(root,self.contract,{k:v["cache_key"] for k,v in plan["characters"].items()},require_distinct_view_pixels=True)
            self.assertTrue(bind["require_distinct_view_pixels"])

    def test_distinct_visible_pixels_ignore_hidden_rgb_and_reject_empty_view(self):
        from pathlib import Path
        from PIL import Image
        def generate(req,root,ref):
            for i,view in enumerate(req["views"]):
                image=Image.new("RGBA",(16,80),(255*i,0,255*(1-i),0))
                if req["seed"]!=2:image.paste((20,30,40,255 if req["seed"]==1 else 128+i),(3,10,7,30))
                image.save(root/(view+".png"))
        with tempfile.TemporaryDirectory() as d:
            opts=dict(model_id="local-test",views=["front","side"],generator=generate)
            first=c.materialize_character_assets(d,"character_a","original",1,**opts)
            self.assertNotEqual(first["manifest"]["assets"]["front.png"]["sha256"],first["manifest"]["assets"]["side.png"]["sha256"])
            with self.assertRaisesRegex(ValueError,"Duplicate character view"):
                c.materialize_character_assets(d,"character_a","original",1,require_distinct_view_pixels=True,cache_only=True,**opts)
            with self.assertRaisesRegex(ValueError,"fully transparent"):
                c.materialize_character_assets(d,"character_a","original",2,require_distinct_view_pixels=True,**opts)
            with self.assertRaisesRegex(ValueError,"Duplicate character view"):
                c.materialize_character_assets(d,"character_b","original",1,require_distinct_view_pixels=True,**opts)
            self.assertFalse(c.materialize_character_assets(d,"character_a","original",3,require_distinct_view_pixels=True,**opts)["cache_hit"])

    def test_opacity_coverage_rejects_near_invisible_views_and_preserves_cache(self):
        from PIL import Image
        from unittest.mock import patch
        from pathlib import Path
        def generate(req,root,ref):
            for i,view in enumerate(req["views"]):
                im=Image.new("RGBA",(16,80),(50+i,100,200,req["seed"]))
                im.save(root/(view+".png"))
        with tempfile.TemporaryDirectory() as d:
            opts=dict(model_id="local-test",views=["front","side"],generator=generate)
            old=c.materialize_character_assets(d,"character_a","original",1,**opts)
            with self.assertRaisesRegex(ValueError,"opacity coverage"):
                c.materialize_character_assets(d,"character_a","original",1,cache_only=True,min_view_opacity_milli=10,**opts)
            self.assertTrue(Path(old["assets"]["front.png"]).exists())
            with self.assertRaisesRegex(ValueError,"opacity coverage"):
                c.materialize_character_assets(d,"character_b","original",1,min_view_opacity_milli=10,**opts)
            with patch.object(c,"_check_image",wraps=c._check_image) as inspect:
                ok=c.materialize_character_assets(d,"character_b","original",128,min_view_opacity_milli=500,require_distinct_view_pixels=True,**opts)
                self.assertEqual(inspect.call_count,2)
            with patch.object(c,"_check_image",wraps=c._check_image) as inspect:
                hit=c.materialize_character_assets(d,"character_b","original",128,min_view_opacity_milli=500,require_distinct_view_pixels=True,cache_only=True,**opts)
                self.assertEqual(inspect.call_count,2)
            self.assertEqual(ok["cache_key"],hit["cache_key"]);self.assertTrue(hit["cache_hit"])
            with self.assertRaisesRegex(ValueError,"Invalid minimum"):
                c.materialize_character_assets(d,"character_b","original",128,min_view_opacity_milli=True,**opts)
            # Actual built-in CPU character generator (not a trained model).
            cpu=c.materialize_character_assets(d,"cpu_a","Original teal explorer",42,min_view_opacity_milli=1000,require_distinct_view_pixels=True)
            self.assertEqual(len(cpu["assets"]),3)
            self.assertTrue(c.materialize_character_assets(d,"cpu_a","Original teal explorer",42,min_view_opacity_milli=1000,cache_only=True)["cache_hit"])

            requests={cid:dict(prompt="Original explorer",seed=7,views=["front","side"]) for cid in ("character_a","character_b")}
            plan=c.materialize_scene_character_assets(d,self.contract,requests,min_view_opacity_milli=1000)
            self.assertEqual(plan["min_view_opacity_milli"],1000)
            bound=c.bind_scene_character_assets(d,self.contract,{cid:entry["cache_key"] for cid,entry in plan["characters"].items()},min_view_opacity_milli=1000)
            self.assertEqual(bound["min_view_opacity_milli"],1000)
            self.assertEqual(bound["verified_characters"],2)
            with self.assertRaisesRegex(ValueError,"opacity coverage"):
                c.bind_scene_character_assets(d,self.contract,{"character_a":old["cache_key"],"character_b":ok["cache_key"]},min_view_opacity_milli=500)

    def test_authored_outfit_color_gate_checks_each_view_and_cache(self):
        from PIL import Image
        def generate(req,root,ref):
            for i,view in enumerate(req["views"]):
                im=Image.new("RGBA",(20,80),(150,20,20,255))
                alpha=255 if req["seed"]==2 or i==0 else 1
                im.paste((52,115,151,alpha),(0,0,10,80))
                im.save(root/(view+".png"))
        with tempfile.TemporaryDirectory() as d:
            opts=dict(model_id="local-test",views=["front","side"],generator=generate,outfit_color="#326e99")
            # Exact same request remains accessible under legacy policy,
            # but a near-invisible matching color on the side fails strict use.
            old=c.materialize_character_assets(d,"character_a","original",1,**opts)
            with self.assertRaisesRegex(ValueError,"outfit color coverage"):
                c.materialize_character_assets(d,"character_a","original",1,cache_only=True,min_outfit_color_milli=400,**opts)
            self.assertTrue(old["assets"]["side.png"].is_file())
            with self.assertRaisesRegex(ValueError,"outfit color coverage"):
                c.materialize_character_assets(d,"character_b","original",1,min_outfit_color_milli=400,**opts)
            with patch.object(c,"_check_image",wraps=c._check_image) as inspect:
                valid=c.materialize_character_assets(d,"character_b","original",2,min_outfit_color_milli=500,min_view_opacity_milli=1000,**opts)
                self.assertEqual(inspect.call_count,2)
            self.assertTrue(c.materialize_character_assets(d,"character_b","original",2,min_outfit_color_milli=500,cache_only=True,**opts)["cache_hit"])
            with self.assertRaisesRegex(ValueError,"authored outfit color"):
                c.materialize_character_assets(d,"cpu","original",2,min_outfit_color_milli=50)
            requests={cid:dict(prompt="Original teal explorer",seed=42,outfit_color="#326e99",views=["front","side","back"]) for cid in ("character_a","character_b")}
            # Actual built-in CPU procedural preview; all three views must match.
            plan=c.materialize_scene_character_assets(d,self.contract,requests,min_outfit_color_milli=50,require_distinct_view_pixels=True)
            self.assertEqual(plan["min_outfit_color_milli"],50)
            ids={cid:e["cache_key"] for cid,e in plan["characters"].items()}
            self.assertEqual(c.bind_scene_character_assets(d,self.contract,ids,min_outfit_color_milli=50)["verified_characters"],2)
            with self.assertRaisesRegex(ValueError,"outfit color coverage"):
                c.bind_scene_character_assets(d,self.contract,ids,min_outfit_color_milli=1000)

    def test_local_glb_adapter_offline_resume_and_snapshot_protection(self):
        import struct
        from pathlib import Path
        from PIL import Image
        from video_engine.stage_artifact import fingerprint_stage_artifact
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);asset=root/"owned.glb";cache=root/"cache"
            binary=struct.pack("<9f",0,0,0,1,0,0,0,1,0)
            data={"asset":{"version":"2.0"},"meshes":[{"primitives":[{"attributes":{"POSITION":0}}]}],"nodes":[{"mesh":0}],"scenes":[{"nodes":[0]}],"scene":0,"buffers":[{"byteLength":len(binary)}],"bufferViews":[{"buffer":0,"byteLength":len(binary)}],"accessors":[{"bufferView":0,"componentType":5126,"count":3,"type":"VEC3","min":[0,0,0],"max":[1,1,0]}]}
            raw=json.dumps(data).encode();raw+=b" "*(-len(raw)%4)
            body=struct.pack("<I4s",len(raw),b"JSON")+raw+struct.pack("<I4s",len(binary),b"BIN\0")+binary
            asset.write_bytes(struct.pack("<4sII",b"glTF",2,len(body)+12)+body)
            fp=fingerprint_stage_artifact(asset);calls=[]
            def render(snapshot,view,dest,digest):
                self.assertNotEqual(snapshot,asset);self.assertEqual(fingerprint_stage_artifact(snapshot),fp);self.assertEqual(digest,fp["sha256"])
                calls.append(view);Image.new("RGB",(16,16),{"front":"red","side":"blue","back":"green"}[view]).save(dest)
            opts=dict(cache_root=cache,character_id="character_a",prompt="Original explorer",seed=42,expected_asset_fingerprint=fp,required_view_size=(16,16),require_distinct_view_pixels=True)
            first=c.materialize_local_glb_character(asset_path=asset,render_view=render,**opts)
            self.assertFalse(first["cache_hit"]);self.assertEqual(calls,["front","side","back"])
            hit=c.materialize_local_glb_character(cache_only=True,**opts)
            self.assertTrue(hit["cache_hit"]);self.assertEqual(hit["cache_key"],first["cache_key"]);self.assertEqual(len(calls),3)
            def corrupt(snapshot,view,dest,digest):
                render(snapshot,view,dest,digest);snapshot.write_bytes(b"modified")
            with self.assertRaisesRegex(ValueError,"snapshot changed"):
                c.materialize_local_glb_character(asset_path=asset,views=["front"],view_profile="changed",render_view=corrupt,**opts)
            with self.assertRaises(ValueError):
                c.materialize_local_glb_character(asset_path=asset,view_profile="changed",expected_asset_fingerprint={**fp,"bytes":True},**{k:v for k,v in opts.items() if k!="expected_asset_fingerprint"})
            scene={"schema_version":1,"type":"kimho_scene_contract","characters":[{"id":"character_a"}],"scenes":[{"id":"scene_1","character_ids":["character_a"]},{"id":"scene_2","character_ids":["character_a"]}]}
            request={"character_a":{"prompt":"Original explorer","seed":42,"model_id":"kimho-local-glb","model_version":"1","dimension":"3d","local_glb":{"fingerprint":fp,"view_profile":"v1","asset_path":str(asset)}}}
            scene_opts=dict(required_dimension="3d",required_view_size=(16,16),require_distinct_view_pixels=True)
            reused=c.materialize_scene_character_assets(cache,scene,request,local_render_view=render,**scene_opts)
            self.assertEqual((reused["cache_hits"],reused["generated_characters"],len(calls)),(1,0,4))
            self.assertEqual(reused["characters"]["character_a"]["cache_key"],first["cache_key"])
            bad_request={"character_a":{**request["character_a"],"local_glb":{"fingerprint":fp,"view_profile":"bad profile"}}}
            with self.assertRaisesRegex(ValueError,"local GLB scene identity"):c.materialize_scene_character_assets(cache,scene,bad_request,cache_only=True,**scene_opts)
            original=asset.read_bytes()
            asset.write_bytes(original+b"changed")
            with self.assertRaisesRegex(ValueError,"fingerprint mismatch"):
                c.materialize_scene_character_assets(cache,scene,request,cache_only=True,**scene_opts)
            asset.unlink()
            stale_path=c.materialize_scene_character_assets(cache,scene,request,cache_only=True,**scene_opts)
            self.assertEqual((stale_path["cache_hits"],stale_path["generated_characters"]),(1,0))
            self.assertTrue(c.materialize_local_glb_character(cache_only=True,asset_path=asset,**opts)["cache_hit"])
            with self.assertRaises(FileNotFoundError):
                c.materialize_local_glb_character(asset_path=asset,render_view=render,**opts)
            request["character_a"]["local_glb"].pop("asset_path")
            self.assertTrue(c.materialize_local_glb_character(cache_only=True,**opts)["cache_hit"])
            offline=c.materialize_scene_character_assets(cache,scene,request,cache_only=True,**scene_opts)
            self.assertEqual((offline["cache_hits"],offline["generated_characters"]),(1,0))
            bad={**opts,"expected_asset_fingerprint":{**fp,"bytes":fp["bytes"]+4}}
            with self.assertRaises(FileNotFoundError):c.materialize_local_glb_character(cache_only=True,**bad)
            # Even a coordinated cache asset + manifest rewrite must not
            # satisfy the caller's original source identity.
            glb=first["assets"]["character.glb"]
            replacement=bytearray(glb.read_bytes());replacement[-1]^=1
            glb.write_bytes(replacement)
            manifest_path=glb.parent/"manifest.json"
            manifest=json.loads(manifest_path.read_text())
            manifest["assets"]["character.glb"]=fingerprint_stage_artifact(glb)
            manifest_path.write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError,"Cached local asset fingerprint"):
                c.materialize_local_glb_character(cache_only=True,**opts)
            with self.assertRaisesRegex(ValueError,"Cached local asset fingerprint"):
                c.bind_scene_character_assets(cache,scene,{"character_a":first["cache_key"]},required_dimension="3d")
            print("Offline cache render calls: 3 first use -> 0 reuse")
