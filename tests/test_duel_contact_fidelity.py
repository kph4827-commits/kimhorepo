import unittest
from video_engine.damping_cli import original_cases,render_smoke
from video_engine.duel_render_fidelity import contact_sample_indices,assess_contact_visibility,assess_preview_timestamps
class ContactFidelityTests(unittest.TestCase):
    def test_contact_regions_actual(self):
        r=render_smoke(original_cases()[:1],seconds=2,contact_regions=True,min_contact_visible_fraction=.8,max_sample_timestamp_error_ms=1.,max_contact_gap_ms=23.,verify_audio_sync=True)
        self.assertTrue(r["passed"],r)
        for row in r["renders"]:
            f=row["fidelity"];self.assertEqual(f["contact_coverage"],{"contacts":2,"sampled_contacts":2})
            zones=[s["regions"]["contact_zone"] for s in f["samples"] if "contact_zone" in s["regions"]]
            self.assertTrue(zones)
            self.assertEqual(f["contact_visibility"]["verified_contacts"],2)
            self.assertEqual(f["status"],"pass")
            self.assertEqual(row["audio_sync"]["status"],"pass");self.assertEqual(len(row["audio_sync"]["contacts"]),2)
            print("IMPACT_SYNC",row["variant"],[(x["audio_offset_ms"],x["av_offset_ms"]) for x in row["audio_sync"]["contacts"]])
            timing=f["timestamp_verification"];self.assertEqual(timing["status"],"pass")
            self.assertEqual(len(timing["contacts"]),2);self.assertTrue(all(abs(x["contact_offset_ms"])<=23 for x in timing["contacts"]))
            self.assertTrue(all(0<z["visible_fraction"]<=1 and len(z["center_xy"])==2 for z in zones))
            self.assertTrue(all(z["pixels"]>0 for z in zones))
            self.assertTrue(any(s["regions"]["blue_suit"]["pixels"]>=100 for s in f["samples"]))
        print("CONTACT_FIDELITY",[(x["variant"],len(x["fidelity"]["samples"]),max(v["mae"] for s in x["fidelity"]["samples"] for v in s["regions"].values() if v["mae"] is not None)) for x in r["renders"]])
    def test_bounded(self):
        indices,total,sampled=contact_sample_indices(original_cases()[0][1],48);self.assertLessEqual(len(indices),8);self.assertEqual(total,sampled)
        with self.assertRaises(ValueError):contact_sample_indices(original_cases()[0][1],49)
    def test_camera_projection(self):
        from video_engine.anime_duel import duel_contact_screen_point,duel_camera_parameters
        from video_engine.duel_contact import duel_contacts
        style=original_cases()[0][1];event=duel_contacts(1280,720,True,style=style)[0]
        x,y=duel_contact_screen_point(event.phase-.01,event,style=style)
        self.assertAlmostEqual(x,event.x/2);self.assertAlmostEqual(y,event.y/2)
        zoom,px,py=duel_camera_parameters(event.phase,640,360,ik=True,contact_vfx=True,style=style)
        x,y=duel_contact_screen_point(event.phase,event,style=style)
        self.assertGreater(zoom,1)
        self.assertAlmostEqual(x/zoom+(640-640/zoom)*px,event.x/2)
        self.assertAlmostEqual(y/zoom+(360-360/zoom)*py,event.y/2)
    def test_visibility_inconclusive_and_multiple_contacts(self):
        from types import SimpleNamespace
        events=[SimpleNamespace(phase=.5),SimpleNamespace(phase=.54)]
        def row(frame,phase,frac):
            return {"frame":frame,"phase_seconds":phase,"contact_zones":[{"contact_index":i,"visible_fraction":frac,"mae":1.} for i in range(2)]}
        rows=[row(12,.5,.2),row(13,13/24,1.)]
        r=assess_contact_visibility(events,rows,.8,selected_contacts=2)
        self.assertEqual(r["status"],"inconclusive");self.assertEqual(r["verified_contacts"],1)
        self.assertEqual(r["contacts"][0]["nearest_frame"],12)
        self.assertEqual(r["contacts"][1]["nearest_frame"],13)
        r=assess_contact_visibility(events,[row(12,.5,1.),row(13,13/24,1.)],.8,selected_contacts=1)
        self.assertEqual(r["verified_contacts"],1);self.assertIsNone(r["contacts"][1]["nearest_frame"])
        self.assertEqual(assess_contact_visibility([],[],.8,selected_contacts=0)["status"],"inconclusive")
    def test_timestamp_gate(self):
        from types import SimpleNamespace
        pts=[i/24 for i in range(48)];events=[SimpleNamespace(phase=.5)]
        opts=dict(max_sample_timestamp_error_ms=1.,max_contact_gap_ms=23.,events=events,selected_contacts=1)
        self.assertEqual(assess_preview_timestamps(pts,48,[0,12,47],**opts)["status"],"pass")
        shifted=[t+.05 for t in pts]
        rejected=assess_preview_timestamps(shifted,48,[0,12,47],**opts)
        self.assertEqual(rejected["status"],"fail");self.assertAlmostEqual(rejected["contacts"][0]["contact_offset_ms"],50)
        pts[12]=None;self.assertEqual(assess_preview_timestamps(pts,48,[0,12,47],**opts)["status"],"inconclusive")
        self.assertEqual(assess_preview_timestamps(pts[:20],48,[0,12,47],**opts)["status"],"inconclusive")
    def test_impact_sync_silence_shift_missing(self):
        import numpy as np
        from video_engine.duel_audio_sync import assess_impact_onsets
        c=[{"contact_index":0,"event_phase_seconds":.5,"decoded_pts_seconds":.5}]
        pcm=np.zeros(16000);pcm[8000:8400]=.2
        self.assertEqual(assess_impact_onsets(pcm,16000,0.,c)["status"],"pass")
        pcm=np.zeros(16000);pcm[8640:9000]=.2
        self.assertEqual(assess_impact_onsets(pcm,16000,0.,c)["contacts"][0]["reason"],"offset_exceeded")
        self.assertEqual(assess_impact_onsets(np.zeros(16000),16000,0.,c)["contacts"][0]["reason"],"no_sustained_impulse")
        self.assertEqual(assess_impact_onsets([],16000,None,c)["status"],"inconclusive")
