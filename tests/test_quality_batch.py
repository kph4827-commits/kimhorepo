import tempfile,unittest,json,hashlib
from pathlib import Path
from PIL import Image
from video_engine.encode import encode_mp4
from video_engine.quality_report import compare_timed_mp4_report
from video_engine.quality_batch import compare_quality_batch,main
class QualityBatchTests(unittest.TestCase):
    def test_actual_mixed_outcomes(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);v=root/"v.mp4";a=Image.new("RGBA",(16,16),"red");b=Image.new("RGBA",(16,16),"white")
            def make(img,name):
                encode_mp4([img.tobytes()],v,16,16,4)
                compare_timed_mp4_report(v,[(0,a)],root/name,shot_windows=[("a",0,.25)])
            make(a,"a.json");make(b,"b.json");(root/"bad.json").write_text("{}")
            m=root/"m.json";dest=root/"out.json";m.write_text(json.dumps({"cases":[{"name":n,"baseline":"a.json","current":p} for n,p in [("pass","a.json"),("failure","b.json"),("missing","x.json"),("invalid","bad.json")]]}))
            r=compare_quality_batch(m,dest);self.assertEqual(r["counts"],{"pass":1,"failure":1,"inconclusive":0,"missing":1,"invalid":1})
            self.assertEqual(json.loads(dest.read_text()),r)
            self.assertEqual(r["cases"][0]["baseline_sha256"],hashlib.sha256((root/"a.json").read_bytes()).hexdigest())
            self.assertEqual(r["manifest_sha256"],hashlib.sha256(m.read_bytes()).hexdigest())
            self.assertEqual(main([str(m),str(dest)]),4)
            for name,code in [("pass",0),("missing",3),("invalid",2)]:
                cases=[c for c in json.loads(m.read_text())["cases"] if c["name"]==name]
                single=root/"single.json";single.write_text(json.dumps({"cases":cases}))
                self.assertEqual(main([str(single),str(dest)]),code)
            prior=dest.read_bytes()
            self.assertEqual(main([str(m),str(dest),"--max-mae-increase","-1"]),2)
            self.assertEqual(dest.read_bytes(),prior)
            with self.assertRaises(ValueError):compare_quality_batch(m,root/"a.json")
            print("QA_BATCH",r["counts"])
