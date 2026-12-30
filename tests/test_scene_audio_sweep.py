import unittest
from video_engine.story_scene_contract import scene_audio_windows
class AudioSweep(unittest.TestCase):
    def test_cross_scene_and_expired_cues(self):
        jobs=[dict(start_frame=i*4,end_frame_exclusive=(i+1)*4,frames=4,fps=24,scene_id=str(i)) for i in range(4)]
        rate=24000;total=16000
        cues=[dict(id=id,start_sample=a,end_sample_exclusive=b,samples=b-a,source_start_sample=10) for id,a,b in [("long",1000,13000),("early",1000,2000),("late",12000,14000),("middle",5000,6000)]]
        r=scene_audio_windows(iter(jobs),dict(fps=24,frames=16,sample_rate=rate,total_samples=total,cues=cues))
        self.assertEqual([[c["id"] for c in s["cues"]] for s in r["scenes"]],[["early","long"],["long","middle"],["long"],["long","late"]])
        self.assertEqual(r["scenes"][3]["cues"][0]["source_start_sample"],11010)
        self.assertEqual(r["scenes"][3]["cues"][0]["end_sample_exclusive"],13000)

    def test_scene_mix_stats_partition_and_silence(self):
        jobs=[dict(start_frame=i*4,end_frame_exclusive=(i+1)*4,frames=4,fps=24,scene_id=str(i)) for i in range(3)]
        cues=[dict(id="a",start_sample=1000,end_sample_exclusive=5000,samples=4000),
              dict(id="b",start_sample=3000,end_sample_exclusive=6000,samples=3000)]
        plan=dict(fps=24,frames=12,sample_rate=24000,total_samples=12000,cues=cues)
        r=scene_audio_windows(jobs,plan,include_mix_stats=True)
        stats=[x["mix_stats"] for x in r["scenes"]]
        self.assertEqual(stats[0],dict(max_overlap=2,covered_samples=3000,overlap_samples=1000,input_samples=4000,silent_samples=1000))
        self.assertEqual(stats[1],dict(max_overlap=2,covered_samples=2000,overlap_samples=1000,input_samples=3000,silent_samples=2000))
        self.assertEqual(stats[2],dict(max_overlap=0,covered_samples=0,overlap_samples=0,input_samples=0,silent_samples=4000))
        self.assertEqual(sum(s["input_samples"] for s in stats),7000)
        self.assertNotIn("mix_stats",scene_audio_windows(jobs,plan)["scenes"][0])


    def test_per_scene_mix_review_reuses_stats(self):
        from unittest.mock import patch
        from video_engine import story_scene_contract as module
        jobs=[dict(start_frame=i*4,end_frame_exclusive=(i+1)*4,frames=4,fps=24,scene_id=str(i)) for i in range(3)]
        cues=[dict(id="a",start_sample=1000,end_sample_exclusive=5000,samples=4000),
              dict(id="b",start_sample=3000,end_sample_exclusive=6000,samples=3000)]
        plan=dict(fps=24,frames=12,sample_rate=24000,total_samples=12000,cues=cues)
        limits={"0":{"max_overlap":1},"2":{"max_silent_samples":0}}
        with patch.object(module,"_cue_mix_stats",wraps=module._cue_mix_stats) as sweep:
            result=scene_audio_windows(jobs,plan,scene_mix_limits=limits,include_mix_stats=True)
            self.assertEqual(sweep.call_count,3)
        self.assertFalse(result["passed"])
        self.assertFalse(result["scenes"][0]["mix_review"]["checks"]["max_overlap"])
        self.assertFalse(result["scenes"][2]["mix_review"]["checks"]["max_silent_samples"])
        self.assertTrue(scene_audio_windows(jobs,plan,scene_mix_limits={"0":{"max_overlap":2}})["passed"])
        with self.assertRaisesRegex(ValueError,"scene mix"):
            scene_audio_windows(jobs,plan,scene_mix_limits={"unknown":{"max_overlap":2}})

    def test_longest_silence_distinguishes_gaps_from_total(self):
        jobs=[dict(start_frame=i*4,end_frame_exclusive=(i+1)*4,frames=4,fps=24,scene_id=str(i)) for i in range(2)]
        cues=[dict(id="a",start_sample=500,end_sample_exclusive=1000,samples=500),
              dict(id="b",start_sample=1000,end_sample_exclusive=2000,samples=1000),
              dict(id="c",start_sample=3000,end_sample_exclusive=3500,samples=500)]
        plan=dict(fps=24,frames=8,sample_rate=24000,total_samples=8000,cues=cues)
        r=scene_audio_windows(jobs,plan,include_longest_silence=True,scene_mix_limits={"0":{"max_silent_gap_samples":1000},"1":{"max_silent_gap_samples":3999}})
        first,second=r["scenes"]
        self.assertEqual((first["mix_stats"]["silent_samples"],first["mix_stats"]["longest_silent_gap_samples"]),(2000,1000))
        self.assertTrue(first["mix_review"]["passed"])
        self.assertEqual(second["mix_stats"]["longest_silent_gap_samples"],4000)
        self.assertFalse(r["passed"])
