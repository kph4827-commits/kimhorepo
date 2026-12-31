import json
import struct
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from video_engine.character_asset_cache import materialize_character_assets


class CharacterCacheTests(unittest.TestCase):
    def test_preview_multiview_and_cache_reuse(self):
        with tempfile.TemporaryDirectory() as d:
            x=materialize_character_assets(d,"character_hero","original explorer",42,outfit_color="#326e99")
            y=materialize_character_assets(d,"character_hero","original explorer",42,outfit_color="#326E99",views=("back","front","side"),cache_only=True)
            self.assertEqual(x["manifest"],y["manifest"])
            self.assertFalse(x["cache_hit"])
            self.assertTrue(y["cache_hit"])
            self.assertEqual(set(x["assets"]),{"front.png","side.png","back.png"})
            for path in x["assets"].values():
                with Image.open(path) as im:
                    self.assertEqual(im.size,(128,160))
                    self.assertIn((50,110,153), {color for _,color in im.getcolors(128*160)})
            z=materialize_character_assets(d,"character_hero","original explorer",43,outfit_color="#326e99")
            self.assertNotEqual(x["cache_key"],z["cache_key"])
            self.assertNotEqual(x["manifest"]["assets"]["front.png"],z["manifest"]["assets"]["front.png"])

    def test_external_generator_reference_and_version_cache(self):
        calls=[]
        def generate(req,root,ref):
            calls.append(req["seed"])
            with Image.open(ref) as im:self.assertEqual(im.getpixel((0,0)), (255,0,0))
            Image.new("RGB",(16,16),"blue").save(root/"front.png")
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);ref=root/"reference.png";Image.new("RGB",(16,16),"red").save(ref)
            opts=dict(model_id="local-test",model_version="0.1",views=["front"],reference_path=ref,generator=generate)
            x=materialize_character_assets(root/"cache","hero","a traveler",1,**opts)
            y=materialize_character_assets(root/"cache","hero","a traveler",1,**opts)
            self.assertEqual(calls,[1]);self.assertTrue(y["cache_hit"]);self.assertEqual(x["cache_key"],y["cache_key"])
            z=materialize_character_assets(root/"cache","hero","a traveler",1,**{**opts,"model_version":"0.2"})
            self.assertNotEqual(x["cache_key"],z["cache_key"]);self.assertEqual(calls,[1,1])

    def test_corruption_and_budget_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            x=materialize_character_assets(d,"hero","a traveler",1,views=["front"])
            with self.assertRaisesRegex(ValueError,"Invalid cached character"):
                materialize_character_assets(d,"hero","a traveler",1,views=["front"],max_asset_bytes=20)
            x["assets"]["front.png"].write_bytes(b"bad")
            with self.assertRaisesRegex(ValueError,"Invalid cached character"):
                materialize_character_assets(d,"hero","a traveler",1,views=["front"])

    def test_failed_generator_does_not_publish(self):
        def invalid(req,root,ref):
            (root/"front.png").write_bytes(b"not a png")
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(OSError):
                materialize_character_assets(d,"hero","a traveler",1,model_id="test",views=["front"],generator=invalid)
            self.assertEqual(list(Path(d).iterdir()),[])
            with self.assertRaises(ValueError):
                materialize_character_assets(d,"hero","a traveler",1,dimension="3d")
            with self.assertRaises(FileNotFoundError):
                materialize_character_assets(d,"hero","a traveler",1,cache_only=True)

    def test_reference_change_and_path_escape_rejected(self):
        def generate(req,root,ref):
            Image.new("RGB",(16,16),"blue").save(root/"front.png");ref.write_bytes(b"changed")
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);ref=root/"ref.png";Image.new("RGB",(16,16),"red").save(ref)
            with self.assertRaisesRegex(ValueError,"reference changed"):
                materialize_character_assets(root/"cache","hero","a traveler",1,model_id="test",views=["front"],generator=generate,reference_path=ref)
            self.assertEqual(list((root/"cache").iterdir()),[])
            with self.assertRaisesRegex(ValueError,"character ID"):
                materialize_character_assets(root/"cache","../escape","a traveler",1)

    def test_3d_adapter_validates_glb_container_and_mesh(self):
        calls=[]
        def generate(req,root,ref):
            calls.append(1);Image.new("RGB",(16,16),"blue").save(root/"front.png")
            mesh={"asset":{"version":"2.0"},"scene":0,"scenes":[{"nodes":[0]}],"nodes":[{"mesh":0}],"meshes":[{"primitives":[{"attributes":{"POSITION":0}}]}],"buffers":[{"byteLength":36}],"bufferViews":[{"buffer":0,"byteOffset":0,"byteLength":36,"target":34962}],"accessors":[{"bufferView":0,"componentType":5126,"count":3,"type":"VEC3","min":[0,0,0],"max":[1,1,0]}]}
            raw=json.dumps(mesh).encode();raw+=b" "*(-len(raw)%4)
            bin_data=struct.pack("<9f",0,0,0,1,0,0,0,1,0)
            payload=struct.pack("<I4s",len(raw),b"JSON")+raw+struct.pack("<I4s",len(bin_data),b"BIN\0")+bin_data
            (root/"character.glb").write_bytes(struct.pack("<4sII",b"glTF",2,12+len(payload))+payload)
        with tempfile.TemporaryDirectory() as d:
            opts=dict(dimension="3d",model_id="local-mesh-fixture",views=["front"],generator=generate)
            a=materialize_character_assets(d,"hero","original character",7,**opts)
            b=materialize_character_assets(d,"hero","original character",7,**opts)
            self.assertEqual(calls,[1]);self.assertTrue(b["cache_hit"]);self.assertIn("character.glb",a["assets"])

    def test_3d_rejects_external_and_missing_binary_resources(self):
        def generate(req,root,ref):
            Image.new("RGB",(16,16),"blue").save(root/"front.png")
            mesh={"asset":{"version":"2.0"},"meshes":[{"primitives":[{"attributes":{"POSITION":0}}]}],
                  "buffers":[{"byteLength":12}]}
            if req["seed"]==1:mesh["buffers"][0]["uri"]="external.bin"
            if req["seed"]==2:mesh["images"]=[{"uri":"external.png"}]
            raw=json.dumps(mesh).encode();raw+=b" "*(-len(raw)%4)
            binary=b"\0"*12 if req["seed"]!=3 else b""
            payload=struct.pack("<I4s",len(raw),b"JSON")+raw+struct.pack("<I4s",len(binary),b"BIN\0")+binary
            (root/"character.glb").write_bytes(struct.pack("<4sII",b"glTF",2,12+len(payload))+payload)
        with tempfile.TemporaryDirectory() as d:
            for seed in (1,2,3):
                with self.assertRaisesRegex(ValueError,"GLB"):
                    materialize_character_assets(d,"hero","original character",seed,dimension="3d",model_id="fixture",views=["front"],generator=generate)
            self.assertEqual(list(Path(d).iterdir()),[])

    def test_legacy_glb_cache_hit_rechecks_portability(self):
        from unittest.mock import patch
        from video_engine import character_asset_cache as module
        def generate(req,root,ref):
            Image.new("RGB",(16,16),"blue").save(root/"front.png")
            mesh={"asset":{"version":"2.0"},"meshes":[{}],"buffers":[{"byteLength":12,"uri":"external.bin"}]}
            raw=json.dumps(mesh).encode();raw+=b" "*(-len(raw)%4)
            payload=struct.pack("<I4s",len(raw),b"JSON")+raw
            (root/"character.glb").write_bytes(struct.pack("<4sII",b"glTF",2,12+len(payload))+payload)
        with tempfile.TemporaryDirectory() as d:
            opts=dict(dimension="3d",model_id="legacy-fixture",views=["front"],generator=generate)
            # Simulate a previously published bundle with matching artifact
            # fingerprints but older format validation policy.
            with patch.object(module,"_check_format"):
                old=materialize_character_assets(d,"hero","original character",7,**opts)
            with self.assertRaisesRegex(ValueError,"self-contained"):
                materialize_character_assets(d,"hero","original character",7,**opts,cache_only=True)
            self.assertTrue(old["assets"]["character.glb"].is_file())


    def test_shared_local_lease_avoids_duplicate_generation(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Event
        from unittest.mock import patch
        from video_engine.work_lease import LeaseStore,LeaseBusy
        entered,release=Event(),Event();calls=[]
        def generator(req,root,ref):
            calls.append(req["seed"]);entered.set()
            if not release.wait(5):raise RuntimeError("test release timeout")
            Image.new("RGB",(16,16),"blue").save(root/"front.png")
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);store=LeaseStore(root/"local.db")
            opts=dict(model_id="local-fixture",views=["front"],generator=generator,lease_store=store)
            with ThreadPoolExecutor(max_workers=1) as pool:
                future=pool.submit(materialize_character_assets,root/"cache","hero","original",1,lease_owner="first",**opts)
                try:
                    self.assertTrue(entered.wait(5))
                    with self.assertRaises(LeaseBusy):
                        materialize_character_assets(root/"cache","hero","original",1,lease_owner="second",**opts)
                    self.assertEqual(calls,[1])
                finally:release.set()
                first=future.result(timeout=5)
            with patch.object(store,"acquire",side_effect=AssertionError("cache hit should not acquire")):
                second=materialize_character_assets(root/"cache","hero","original",1,lease_owner="second",**opts)
            self.assertTrue(second["cache_hit"]);self.assertEqual(first["cache_key"],second["cache_key"])
            self.assertEqual(calls,[1])

    def test_generation_failure_releases_local_lease(self):
        from video_engine.work_lease import LeaseStore
        def bad(req,root,ref):raise RuntimeError("generator failed")
        def good(req,root,ref):Image.new("RGB",(16,16),"blue").save(root/"front.png")
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);store=LeaseStore(root/"local.db")
            opts=dict(model_id="local-fixture",views=["front"],lease_store=store,lease_owner="worker")
            with self.assertRaisesRegex(RuntimeError,"generator failed"):
                materialize_character_assets(root/"cache","hero","original",1,generator=bad,**opts)
            self.assertEqual(list((root/"cache").iterdir()),[])
            result=materialize_character_assets(root/"cache","hero","original",1,generator=good,**opts)
            self.assertFalse(result["cache_hit"])

    def test_unleased_baseline_generates_twice_for_overlapping_requests(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        barrier=Barrier(2);calls=[]
        def generator(req,root,ref):
            calls.append(req["seed"]);barrier.wait(5)
            Image.new("RGB",(16,16),"blue").save(root/"front.png")
        with tempfile.TemporaryDirectory() as d:
            opts=dict(model_id="local-fixture",views=["front"],generator=generator)
            with ThreadPoolExecutor(max_workers=2) as pool:
                results=list(pool.map(lambda _:materialize_character_assets(d,"hero","original",1,**opts),range(2)))
            self.assertEqual(calls,[1,1])
            self.assertEqual(results[0]["cache_key"],results[1]["cache_key"])
            self.assertEqual(sorted(r["cache_hit"] for r in results),[False,True])
