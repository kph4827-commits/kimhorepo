import copy,tempfile,unittest,json,hashlib
from pathlib import Path
from video_engine.benchmark_ranking import rank_benchmark_profiles,filter_benchmark_candidates
from video_engine.benchmark_rank_cli import main,write_benchmark_ranking
from video_engine.benchmark_report import run_benchmark_report
from video_engine.encoding_suite import BenchmarkScene
from video_engine.encode import CPUEncodingProfile

class BenchmarkRankingTests(unittest.TestCase):
    def test_real_two_profiles(self):
        with tempfile.TemporaryDirectory() as d:
            scenes=[BenchmarkScene("a",lambda:(bytes([250,20,30,255])*256 for _ in range(2)),16,16,4),
                    BenchmarkScene("b",lambda:(bytes([0,20,i,255])*256 for i in (90,180)),16,16,4)]
            report=run_benchmark_report(scenes,[CPUEncodingProfile(crf=18,preset="ultrafast"),CPUEncodingProfile(crf=28,preset="fast")],Path(d)/"r.json",repetitions=3)
            r=rank_benchmark_profiles(report);self.assertEqual(r["scenes"],2);self.assertEqual(len(r["profiles"]),2)
            self.assertTrue(r["frontier"]);self.assertTrue(all(p["sum_median_bytes"]>0 for p in r["profiles"]))
            bad=copy.deepcopy(report);bad["scenes"][0]["measurements"][0]["input_sha256"]="bad"
            with self.assertRaises(ValueError):rank_benchmark_profiles(bad)
            source=Path(d)/"r.json";out=Path(d)/"ranking.json"
            actual=write_benchmark_ranking(source,out,max_relative_mad=1.)
            self.assertEqual(actual["source_sha256"],hashlib.sha256(source.read_bytes()).hexdigest())
            self.assertEqual(actual["result"]["scenes"],2)
            self.assertEqual(main([str(source),str(out),"--max-relative-mad","1"]),0)
            self.assertEqual(main([str(source),str(out),"--max-relative-mad","1","--max-total-bytes","1"]),4)
            self.assertEqual(main([str(source),str(out),"--max-relative-mad","1","--max-total-bytes","10000","--max-pixel-weighted-mse","100"]),0)
            self.assertEqual(len(json.loads(out.read_text())["budget_filter"]["eligible"]),2)
            self.assertEqual(main([str(source),str(out),"--max-relative-mad","1","--max-scene-bytes","1"]),4)
            self.assertTrue(all(x["scene_budget_results"] for x in json.loads(out.read_text())["budget_filter"]["profiles"]))
            report["scenes"][0]["measurements"][0]["median_absolute_deviation_seconds"]=None
            source.write_text(json.dumps(report))
            self.assertEqual(main([str(source),str(out)]),3)
            prior=out.read_bytes()
            source.write_text(json.dumps(bad))
            self.assertEqual(main([str(source),str(out)]),2)
            self.assertEqual(out.read_bytes(),prior)
            with self.assertRaises(ValueError):write_benchmark_ranking(source,source)
            print("PROFILE_RANK",r)
    def test_dominance_and_noise(self):
        rows=[]
        for c,t,s,q in [(20,1.,100,1.),(24,2.,200,2.)]:
            rows.append(dict(profile={"crf":c,"preset":"fast"},frames=2,repetitions=3,input_sha256="x",median_seconds=t,median_output_bytes=s,median_absolute_deviation_seconds=.02,rgb_quality={"median_mse":q}))
        report={"schema_version":1,"scenes":[{"name":"a","width":16,"height":16,"fps":4,"measurements":rows}]}
        self.assertEqual(len(rank_benchmark_profiles(report)["frontier"]),1)
        rows[0]["median_absolute_deviation_seconds"]=.5
        r=rank_benchmark_profiles(report);self.assertTrue(r["timing_inconclusive"]);self.assertEqual(len(r["frontier"]),2)
        rows.pop()
        with self.assertRaises(ValueError):rank_benchmark_profiles(report)
    def test_candidate_budgets_and_unknown_time(self):
        ranked={"profiles":[{"crf":18,"preset":"fast","sum_median_bytes":100,"pixel_weighted_mse":1.,"timing_reliable":True,"timing_band_seconds":[1.,2.]},
                            {"crf":28,"preset":"fast","sum_median_bytes":50,"pixel_weighted_mse":4.,"timing_reliable":False,"timing_band_seconds":None}]}
        r=filter_benchmark_candidates(ranked,max_total_bytes=100,max_pixel_weighted_mse=5.,max_seconds=2.)
        self.assertEqual([x["status"] for x in r["profiles"]],["eligible","unverified"])
        self.assertEqual(r["status"],"inconclusive")
        r=filter_benchmark_candidates(ranked,max_total_bytes=80,max_pixel_weighted_mse=3.)
        self.assertEqual(r["status"],"no_match")
        r=filter_benchmark_candidates(ranked,max_seconds=1.5)
        self.assertEqual(r["profiles"][0]["exceeded_budgets"],["max_seconds"])
        with self.assertRaises(ValueError):filter_benchmark_candidates(ranked,max_total_bytes=-1)
    def test_shortlist_unique_only_with_complete_evidence(self):
        p={"crf":18,"preset":"fast","sum_median_bytes":100,"pixel_weighted_mse":1.,"timing_reliable":True,"timing_band_seconds":[1.,2.],
           "scene_measurements":[{"scene":"a","median_bytes":100,"mse":1.,"timing_reliable":True,"timing_band_seconds":[1.,2.]}],"dominated_by":[]}
        q=dict(p,crf=28,sum_median_bytes=120,dominated_by=[{"crf":18,"preset":"fast"}])
        r=filter_benchmark_candidates({"profiles":[p,q]},max_scene_mse=2.)
        self.assertEqual(r["unique_recommendation"],{"crf":18,"preset":"fast"})
        q["timing_reliable"]=False;q["timing_band_seconds"]=None
        self.assertIsNone(filter_benchmark_candidates({"profiles":[p,q]},max_scene_mse=2.)["unique_recommendation"])
        r=filter_benchmark_candidates({"profiles":[p]},max_scene_bytes=99)
        self.assertEqual(r["status"],"no_match")
        self.assertEqual(r["profiles"][0]["scene_budget_results"][0]["exceeded_budgets"],["max_scene_bytes"])
