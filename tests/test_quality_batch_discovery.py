import json,tempfile,unittest,hashlib
from pathlib import Path
from video_engine.quality_batch_discovery import discover_quality_batch,main
from video_engine.quality_batch import compare_quality_batch
from video_engine.encode import encode_mp4
from video_engine.quality_report import compare_timed_mp4_report
from PIL import Image

class QualityDiscoveryTests(unittest.TestCase):
    def test_actual_pair_and_unpaired(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);a=root/"base";b=root/"current";a.mkdir();b.mkdir();manifest=root/"batch.json"
            im=Image.new("RGBA",(16,16),"blue");movie=root/"v.mp4"
            encode_mp4([im.tobytes()],movie,16,16,4)
            compare_timed_mp4_report(movie,[(0,im)],a/"z.json",shot_windows=[("a",0,.25)])
            (b/"z.json").write_bytes((a/"z.json").read_bytes())
            (a/"a.json").write_bytes((a/"z.json").read_bytes())
            r=discover_quality_batch(a,b,manifest)
            self.assertEqual([c["name"] for c in r["cases"]],["a.json","z.json"])
            self.assertEqual(main([str(a),str(b),str(manifest)]),0)
            result=compare_quality_batch(manifest,root/"result.json")
            self.assertEqual(result["counts"]["pass"],1);self.assertEqual(result["counts"]["missing"],1)
            pinned=discover_quality_batch(a,b,manifest,pin_sources=True,labels={"z.json":"paired shot"})
            self.assertEqual(pinned["cases"][1]["source_pins"]["baseline"],hashlib.sha256((a/"z.json").read_bytes()).hexdigest())
            self.assertIsNone(pinned["cases"][0]["source_pins"]["current"])
            result=compare_quality_batch(manifest,root/"result.json")
            self.assertEqual(result["counts"]["pass"],1);self.assertEqual(result["cases"][1]["label"],"paired shot")
            (b/"z.json").write_bytes((b/"z.json").read_bytes()+b" ")
            (b/"a.json").write_bytes((a/"a.json").read_bytes())
            from video_engine.quality_batch_refresh import refresh_quality_manifest,main as refresh_main
            before=manifest.read_bytes()
            diff=refresh_quality_manifest(manifest);self.assertEqual(diff["changed_cases"],2);self.assertFalse(diff["refreshed"])
            self.assertEqual(manifest.read_bytes(),before)
            refreshed=root/"refreshed.json";self.assertEqual(refresh_main([str(manifest),"--refresh-to",str(refreshed)]),0)
            self.assertEqual(compare_quality_batch(refreshed,root/"fresh-result.json")["counts"]["pass"],2)
            self.assertEqual(refresh_main([str(manifest),"--refresh-to",str(refreshed)]),2)
            self.assertEqual(manifest.read_bytes(),before)
            changed=compare_quality_batch(manifest,root/"result.json")
            self.assertEqual(changed["counts"]["invalid"],2)
            self.assertTrue(all(x["reason"]=="source_changed" for x in changed["cases"]))
            (b/"a.json").unlink()
            (b/"z.json").write_bytes((a/"z.json").read_bytes())
            prior=manifest.read_bytes();(b/"A.json").write_text("{}")
            with self.assertRaisesRegex(ValueError,"collision"):discover_quality_batch(a,b,manifest)
            self.assertEqual(manifest.read_bytes(),prior)
            (b/"A.json").unlink();(b/"x.json").symlink_to(a/"z.json")
            with self.assertRaisesRegex(ValueError,"Nonregular"):discover_quality_batch(a,b,manifest)
            self.assertEqual(manifest.read_bytes(),prior)
            print("DISCOVER_BATCH",result["counts"])
    def test_bounds(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);a=root/"a";b=root/"b";a.mkdir();b.mkdir();m=root/"m.json"
            for i in range(13):(a/f"{i}.json").write_text("{}")
            with self.assertRaisesRegex(ValueError,"12"):discover_quality_batch(a,b,m)
            with self.assertRaises(ValueError):discover_quality_batch(a,b,m,max_entries=2)
            with self.assertRaises(ValueError):discover_quality_batch(a,b,a/"m.json")
            self.assertFalse(m.exists())
