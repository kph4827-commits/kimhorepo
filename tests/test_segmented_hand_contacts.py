import unittest
from video_engine.arm_ik3d import segmented_hand_contacts,pack_motion_contract

class SegmentedHandContacts(unittest.TestCase):
    def test_3d_tunneling_and_scene_cut(self):
        def rows(xs):return [dict(shoulder=[0,0,0],elbow=[0,0,0],hand=[x,0,0],clamped=False) for x in xs]
        c=dict(schema_version=1,fps=24,poses=rows([-1,1,-1,-1]),secondary_poses=rows([1,-1,1,1]))
        for m in (c,pack_motion_contract(c)):
            result=segmented_hand_contacts(m,[(0,2),(2,4)],radius=.2)
            self.assertEqual(result["checked_pairs"],2)
            self.assertEqual(len(result["events"]),1)
            self.assertAlmostEqual(result["events"][0]["frame"],.45)
            self.assertEqual(result["events"][0]["position"],[0.,0.,0.])
            self.assertEqual(len(segmented_hand_contacts(m,[(0,4)],radius=.2)["events"]),2)
    def test_persistent_overlap_and_validation(self):
        p=dict(shoulder=[0,0,0],elbow=[0,0,0],hand=[0,0,0],clamped=False)
        c=dict(schema_version=1,fps=24,poses=[p,p,p],secondary_poses=[p,p,p])
        self.assertEqual(len(segmented_hand_contacts(c,[(0,3)])["events"]),1)
        del c["secondary_poses"]
        with self.assertRaisesRegex(ValueError,"Dual motion"):segmented_hand_contacts(c,[(0,3)])

    def test_contact_effects_clip_at_cut_and_share_id(self):
        from video_engine.arm_ik3d import plan_segmented_contact_effects
        def rows(xs):return [dict(shoulder=[0,0,0],elbow=[0,0,0],hand=[x,0,0],clamped=False) for x in xs]
        c=dict(schema_version=1,fps=24,poses=rows([-1,1,-1,-1]),secondary_poses=rows([1,-1,1,1]))
        result=plan_segmented_contact_effects(pack_motion_contract(c),[(0,2),(2,4)],radius=.2,duration_frames=4,source_id="armor")
        a,v=result["audio_events"][0],result["vfx_events"][0]
        self.assertEqual((a["id"],a["start_frame"],a["end_frame_exclusive"],a["source_id"]),(v["id"],0,2,"armor"))
        self.assertAlmostEqual(v["contact_frame"],.45)
        self.assertEqual(result["checked_pairs"],2)
        self.assertEqual(len(result["audio_events"]),1)

    def test_contact_pan_uses_world_position_and_clamps(self):
        from video_engine.arm_ik3d import plan_segmented_contact_effects
        def rows(x):return [dict(shoulder=[0,0,0],elbow=[0,0,0],hand=[v,0,0],clamped=False) for v in x]
        c=pack_motion_contract(dict(schema_version=1,fps=24,poses=rows([1,3]),secondary_poses=rows([3,1])))
        r=plan_segmented_contact_effects(c,[(0,2)],radius=.2,pan_extent=4)
        self.assertEqual(r["audio_events"][0]["pan_milli"],500)
        self.assertEqual(r["vfx_events"][0]["position"],[2,0,0])
        self.assertEqual(plan_segmented_contact_effects(c,[(0,2)],radius=.2,pan_extent=1)["audio_events"][0]["pan_milli"],1000)
        self.assertNotIn("pan_milli",plan_segmented_contact_effects(c,[(0,2)],radius=.2)["audio_events"][0])
        with self.assertRaises(ValueError):plan_segmented_contact_effects(c,[(0,2)],pan_extent=0)

    def test_impact_speed_controls_shared_effect_strength(self):
        from video_engine.arm_ik3d import plan_segmented_contact_effects,segmented_hand_contacts
        def rows(xs):return [dict(shoulder=[0,0,0],elbow=[0,0,0],hand=[x,0,0],clamped=False) for x in xs]
        c=pack_motion_contract(dict(schema_version=1,fps=24,poses=rows([-1,1]),secondary_poses=rows([1,-1])))
        result=plan_segmented_contact_effects(c,[(0,2)],radius=.2,reference_impact_speed=192,gain_milli=1600)
        self.assertAlmostEqual(result["vfx_events"][0]["impact_speed"],96)
        self.assertEqual(result["vfx_events"][0]["intensity_milli"],500)
        self.assertEqual(result["audio_events"][0]["gain_milli"],800)
        self.assertEqual(result["checked_pairs"],1)
        fixed=plan_segmented_contact_effects(c,[(0,2)],radius=.2)
        self.assertNotIn("intensity_milli",fixed["vfx_events"][0])
        with self.assertRaises(ValueError):plan_segmented_contact_effects(c,[(0,2)],reference_impact_speed=0)

    def test_vfx_envelope_clipped_to_scene_and_single_frame_peak(self):
        from video_engine.arm_ik3d import plan_segmented_contact_effects
        def rows(xs):return [dict(shoulder=[0,0,0],elbow=[0,0,0],hand=[x,0,0],clamped=False) for x in xs]
        c=pack_motion_contract(dict(schema_version=1,fps=24,poses=rows([-1,1,-1,-1]),secondary_poses=rows([1,-1,1,1])))
        r=plan_segmented_contact_effects(c,[(0,2),(2,4)],radius=.2,duration_frames=8,reference_impact_speed=192,include_vfx_envelope=True)
        self.assertEqual(r["vfx_events"][0]["intensity_keys"],[{"frame":0,"intensity_milli":500},{"frame":1,"intensity_milli":0}])
        self.assertEqual(r["checked_pairs"],2)
        single=plan_segmented_contact_effects(c,[(0,2),(2,4)],radius=.2,duration_frames=1,include_vfx_envelope=True)
        self.assertEqual(single["vfx_events"][0]["intensity_keys"],[{"frame":0,"intensity_milli":1000}])
        with self.assertRaises(ValueError):plan_segmented_contact_effects(c,[(0,2),(2,4)],include_vfx_envelope=1)

    def test_particle_tracks_move_decay_and_do_not_cross_cut(self):
        from video_engine.arm_ik3d import plan_segmented_contact_effects,sample_contact_particles
        def rows(xs):return [dict(shoulder=[0,0,0],elbow=[0,0,0],hand=[x,0,0],clamped=False) for x in xs]
        c=pack_motion_contract(dict(schema_version=1,fps=24,poses=rows([-1,1,1,1,1,1]),secondary_poses=rows([1,-1,-1,-1,-1,-1])))
        p=plan_segmented_contact_effects(c,[(0,4),(4,6)],radius=.2,include_vfx_envelope=True,duration_frames=4,reference_impact_speed=192)
        first=sample_contact_particles(p,0,particles_per_event=4)
        next_frame=sample_contact_particles(p,1,particles_per_event=4)
        self.assertEqual(len(first["particles"]),4)
        self.assertEqual(first["particles"][0]["position"],[0.,0.,0.])
        self.assertNotEqual(next_frame["particles"][0]["position"],[0.,0.,0.])
        self.assertEqual((first["particles"][0]["opacity_milli"],next_frame["particles"][0]["opacity_milli"]),(500,333))
        self.assertEqual(next_frame,sample_contact_particles(p,1,particles_per_event=4))
        self.assertEqual(sample_contact_particles(p,3)["particles"],[])
        self.assertEqual(sample_contact_particles(p,4)["particles"],[])
        with self.assertRaisesRegex(ValueError,"budget"):sample_contact_particles(p,0,max_particles=2)

    def test_particle_window_reuses_direction_and_event_validation(self):
        from unittest.mock import patch
        from video_engine import arm_ik3d as a
        p={"schema_version":1,"fps":24,"frames":24,"vfx_events":[{"id":"a","start_frame":0,"end_frame_exclusive":24,"position":[0,0,0]},{"id":"b","start_frame":12,"end_frame_exclusive":24,"position":[1,0,0]}]}
        with patch.object(a,"_validate_xyz",wraps=a._validate_xyz) as check:
            separate=[a.sample_contact_particles(p,i,particles_per_event=4) for i in range(24)]
            self.assertEqual(check.call_count,48)
        with patch.object(a,"_validate_xyz",wraps=a._validate_xyz) as check:
            window=a.sample_contact_particle_window(p,0,24,particles_per_event=4)
            self.assertEqual(check.call_count,2)
        self.assertEqual(window["particle_frames"],separate)
        self.assertEqual(window["particle_frames"][-1]["particles"],[])
        self.assertEqual(a.sample_contact_particle_window(p,8,16,particles_per_event=4)["particle_frames"],separate[8:16])
        with self.assertRaises(ValueError):a.sample_contact_particle_window(p,0,25)

    def test_particle_transform_speed_spread_and_gravity_axis(self):
        from video_engine.arm_ik3d import sample_contact_particle_window,sample_contact_particles
        plan={"schema_version":1,"fps":24,"frames":4,"vfx_events":[{"id":"a","start_frame":0,"end_frame_exclusive":4,"position":[1,2,3]}]}
        transform={"schema_version":1,"axis_map":["x","-z","y"],"scale":2,"translation":[10,20,30]}
        first=sample_contact_particles(plan,0,world_transform=transform,gravity_axis="y")
        self.assertEqual(first["particles"][0]["position"],[12,14,34])
        src=sample_contact_particles(plan,1,particles_per_event=4,speed_variation=.5,gravity_axis="y")
        dst=sample_contact_particles(plan,1,particles_per_event=4,speed_variation=.5,gravity_axis="y",world_transform=transform)
        for a,b in zip(src["particles"],dst["particles"]):
            x,y,z=a["position"];self.assertEqual(b["position"],[2*x+10,-2*z+20,2*y+30])
        self.assertNotEqual(src,sample_contact_particles(plan,1,particles_per_event=4,gravity_axis="y"))
        self.assertEqual(dst,sample_contact_particle_window(plan,0,4,particles_per_event=4,speed_variation=.5,gravity_axis="y",world_transform=transform)["particle_frames"][1])
        for bad in ({**transform,"axis_map":["x","x","z"]},{**transform,"scale":0}):
            with self.assertRaises(ValueError):sample_contact_particles(plan,1,world_transform=bad)

    def test_particle_contact_normal_hemisphere_and_validation(self):
        from video_engine import arm_ik3d as a
        event={"id":"a","start_frame":0,"end_frame_exclusive":4,"position":[0,0,0],"normal":[2,0,0]}
        plan={"schema_version":1,"fps":24,"frames":4,"vfx_events":[event]}
        from unittest.mock import patch
        repeated={**plan,"vfx_events":[event,{**event,"id":"b"}]}
        with patch.object(a,"_dot",wraps=a._dot) as dot:
            a.sample_contact_particle_window(repeated,0,4,particles_per_event=8,gravity=0)
            self.assertEqual(dot.call_count,8) # one orientation per distinct normal, not per event/frame
        sample=a.sample_contact_particle_window(plan,0,4,particles_per_event=8,gravity=0)
        row=sample["particle_frames"][1]["particles"]
        self.assertTrue(all(p["position"][0]>=-1e-12 for p in row))
        self.assertEqual(sample["particle_frames"][1],a.sample_contact_particles(plan,1,particles_per_event=8,gravity=0))
        self.assertEqual(sample["particle_frames"][-1]["particles"],[])
        for normal in ([0,0,0],[1,2],None,[float("nan"),0,0]):
            with self.assertRaises(ValueError):
                a.sample_contact_particles({**plan,"vfx_events":[{**event,"normal":normal}]},1)

    def test_automatic_contact_normal_packed_parity_and_coincident_fallback(self):
        from video_engine.arm_ik3d import plan_segmented_contact_effects,sample_contact_particle_window
        def rows(xs):return [dict(shoulder=[0,0,0],elbow=[0,0,0],hand=[x,0,0],clamped=False) for x in xs]
        c=dict(schema_version=1,fps=24,poses=rows([-1,1,0,0]),secondary_poses=rows([1,-1,0,0]))
        opts=dict(radius=.2,include_contact_normal=True)
        for m in (c,pack_motion_contract(c)):
            plan=plan_segmented_contact_effects(m,[(0,2),(2,4)],**opts)
            self.assertEqual(plan["vfx_events"][0]["normal"],[-1.,0.,0.])
            self.assertNotIn("normal",plan["vfx_events"][1])
            self.assertNotIn("normal",plan_segmented_contact_effects(m,[(0,2),(2,4)])["vfx_events"][0])
            window=sample_contact_particle_window(plan,0,2,gravity=0)
            self.assertTrue(all(p["position"][0]<=1e-9 for p in window["particle_frames"][1]["particles"]))
        with self.assertRaises(ValueError):plan_segmented_contact_effects(c,[(0,4)],include_contact_normal=1)

    def test_world_gravity_ignores_asset_scale_and_axis_rotation(self):
        from video_engine.arm_ik3d import sample_contact_particles,sample_contact_particle_window
        plan={"schema_version":1,"fps":24,"frames":4,"vfx_events":[{"id":"v","start_frame":0,"end_frame_exclusive":4,"position":[1,2,3],"normal":[1,0,0]}]}
        transform={"schema_version":1,"axis_map":["z","x","-y"],"scale":2,"translation":[0,0,0]}
        opts=dict(world_transform=transform,particles_per_event=3,speed=0,gravity=9.81)
        local=sample_contact_particles(plan,1,**opts)
        world=sample_contact_particles(plan,1,gravity_space="world",**opts)
        fall=.5*9.81/(24*24)
        for a,b in zip(local["particles"],world["particles"]):
            self.assertAlmostEqual(a["position"][0],6-2*fall)
            self.assertAlmostEqual(b["position"][0],6)
            self.assertAlmostEqual(b["position"][2],-4-fall)
        self.assertEqual(world,sample_contact_particle_window(plan,0,4,gravity_space="world",**opts)["particle_frames"][1])
        with self.assertRaisesRegex(ValueError,"gravity space"):sample_contact_particles(plan,1,gravity_space="other")

    def test_launch_drag_bounds_speed_and_preserves_frame_sampling(self):
        from video_engine.arm_ik3d import sample_contact_particles,sample_contact_particle_window
        from math import dist,expm1
        plan={"schema_version":1,"fps":24,"frames":8,"vfx_events":[{"id":"v","start_frame":0,"end_frame_exclusive":8,"position":[0,0,0],"normal":[1,0,0]}]}
        opts=dict(particles_per_event=4,speed=4.,gravity=0)
        legacy=sample_contact_particles(plan,4,**opts)
        damped=sample_contact_particles(plan,4,launch_drag=8,**opts)
        self.assertEqual(legacy,sample_contact_particles(plan,4,launch_drag=0,**opts))
        self.assertEqual(legacy,sample_contact_particles(plan,4,launch_drag=5e-324,**opts))
        expected=-expm1(-8*4/24)/8/(4/24)
        for u,v in zip(legacy["particles"],damped["particles"]):
            self.assertAlmostEqual(dist([0,0,0],v["position"])/dist([0,0,0],u["position"]),expected)
            self.assertGreaterEqual(v["position"][0],-1e-12)
        self.assertEqual(damped,sample_contact_particle_window(plan,0,8,launch_drag=8,**opts)["particle_frames"][4])
        for value in (-1,101,float("inf"),True):
            with self.assertRaisesRegex(ValueError,"launch drag"):sample_contact_particles(plan,4,launch_drag=value)

    def test_particle_lifetime_caps_visible_rows_and_preserves_window_parity(self):
        from video_engine.arm_ik3d import sample_contact_particles,sample_contact_particle_window
        plan={"schema_version":1,"fps":24,"frames":8,"vfx_events":[{"id":"v","start_frame":0,"end_frame_exclusive":8,"position":[0,0,0]}]}
        base=sample_contact_particle_window(plan,0,8,particles_per_event=4)
        short=sample_contact_particle_window(plan,0,8,particles_per_event=4,max_particle_life_frames=3)
        self.assertEqual(sum(len(r["particles"]) for r in base["particle_frames"]),28)
        self.assertEqual(sum(len(r["particles"]) for r in short["particle_frames"]),8)
        self.assertEqual(short["particle_frames"][1],sample_contact_particles(plan,1,particles_per_event=4,max_particle_life_frames=3))
        self.assertEqual(short["particle_frames"][0],base["particle_frames"][0])
        self.assertFalse(short["particle_frames"][2]["particles"])
        for bad in (0,25,True):
            with self.assertRaisesRegex(ValueError,"particle lifetime"):sample_contact_particles(plan,0,max_particle_life_frames=bad)

    def test_particle_bounds_reuses_visible_world_rows_and_padding(self):
        from video_engine.arm_ik3d import sample_contact_particle_window,summarize_contact_particle_bounds
        plan={"schema_version":1,"fps":24,"frames":4,"vfx_events":[{"id":"v","start_frame":0,"end_frame_exclusive":4,"position":[1,2,3],"normal":[1,0,0]}]}
        window=sample_contact_particle_window(plan,0,4,particles_per_event=4,gravity=0)
        points=[p["position"] for row in window["particle_frames"] for p in row["particles"]]
        r=summarize_contact_particle_bounds(window,padding=.1)
        self.assertEqual(r["visible_particle_rows"],12);self.assertEqual(r["active_frames"],3)
        for k in range(3):
            self.assertAlmostEqual(r["bounds"][0][k],min(p[k] for p in points)-.1)
            self.assertAlmostEqual(r["bounds"][1][k],max(p[k] for p in points)+.1)
        self.assertIsNone(summarize_contact_particle_bounds(sample_contact_particle_window(plan,3,4))["bounds"])
        with self.assertRaisesRegex(ValueError,"particle bounds frame"):
            summarize_contact_particle_bounds({**window,"particle_frames":[{**window["particle_frames"][0],"frame":1}]+window["particle_frames"][1:]})

    def test_merge_particle_camera_bounds_from_summaries_without_points(self):
        from video_engine.arm_ik3d import merge_particle_camera_bounds
        base=[[-1,-1,-1],[1,1,1]]
        a={"schema_version":1,"bounds":[[1,-2,0],[3,.5,.5]],"visible_particle_rows":4,"active_frames":2}
        b={"schema_version":1,"bounds":[[-3,0,-2],[0,1,0]],"visible_particle_rows":2,"active_frames":1}
        empty={"schema_version":1,"bounds":None,"visible_particle_rows":0,"active_frames":0}
        result=merge_particle_camera_bounds(base,[a,b,empty])
        self.assertEqual(result["camera_bounds"],[[-3,-2,-2],[3,1,1]])
        self.assertEqual((result["visible_particle_rows"],result["active_frames_sum"],result["windows"]),(6,3,3))
        self.assertEqual(base,[[-1,-1,-1],[1,1,1]])
        with self.assertRaisesRegex(ValueError,"particle bounds report"):
            merge_particle_camera_bounds(base,[{**empty,"visible_particle_rows":1}])

    def test_merge_particle_bounds_accounts_for_final_spark_radius(self):
        from video_engine.arm_ik3d import merge_particle_camera_bounds
        base=[[-1,-1,-1],[1,1,1]]
        r={"schema_version":1,"bounds":[[2,0,0],[3,0,0]],"visible_particle_rows":1,"active_frames":1}
        result=merge_particle_camera_bounds(base,[r],spark_radius_fraction=.04)
        lo,hi=result["camera_bounds"];pad=result["spark_radius_padding"]
        self.assertAlmostEqual(pad,4*.04/.92)
        self.assertAlmostEqual(pad,.04*max(b-a for a,b in zip(lo,hi)))
        self.assertEqual(base,[[-1,-1,-1],[1,1,1]])
        self.assertEqual(r["bounds"],[[2,0,0],[3,0,0]])
        empty={**r,"bounds":None,"visible_particle_rows":0,"active_frames":0}
        self.assertEqual(merge_particle_camera_bounds(base,[empty],spark_radius_fraction=.04)["camera_bounds"],base)
        for bad in (True,-1,.21,float("nan")):
            with self.assertRaisesRegex(ValueError,"spark radius fraction"):
                merge_particle_camera_bounds(base,[r],spark_radius_fraction=bad)

    def test_faded_spark_bounds_use_measured_peak_opacity(self):
        from video_engine.arm_ik3d import summarize_contact_particle_bounds,merge_particle_camera_bounds
        base=[[-1,-1,-1],[1,1,1]]
        row={"schema_version":1,"fps":24,"frame":0,"particles":[{"position":[3,0,0],"opacity_milli":250},{"position":[100,0,0],"opacity_milli":0}]}
        window={"schema_version":1,"fps":24,"start_frame":0,"end_frame_exclusive":1,"particle_frames":[row]}
        legacy=summarize_contact_particle_bounds(window)
        measured=summarize_contact_particle_bounds(window,include_peak_opacity=True)
        self.assertEqual(measured["peak_opacity_milli"],250)
        self.assertEqual(measured["bounds"],legacy["bounds"])
        a=merge_particle_camera_bounds(base,[legacy],spark_radius_fraction=.04)
        b=merge_particle_camera_bounds(base,[measured],spark_radius_fraction=.04)
        self.assertLess(b["spark_radius_padding"],a["spark_radius_padding"])
        self.assertAlmostEqual(b["spark_radius_padding"],.02*max(v-u for u,v in zip(*b["camera_bounds"])))
        self.assertEqual(merge_particle_camera_bounds(base,[measured,legacy],spark_radius_fraction=.04)["spark_radius_padding"],a["spark_radius_padding"])
        for bad in (True,-1,0,1001):
            with self.assertRaisesRegex(ValueError,"peak opacity"):
                merge_particle_camera_bounds(base,[{**measured,"peak_opacity_milli":bad}],spark_radius_fraction=.04)

    def test_tight_camera_span_preserves_character_only_edges(self):
        from video_engine.arm_ik3d import merge_particle_camera_bounds
        base=[[-1,-1,-1],[1,1,1]]
        a={"schema_version":1,"bounds":[[3,0,0],[3,0,0]],"visible_particle_rows":1,"active_frames":1,"peak_opacity_milli":250}
        b={"schema_version":1,"bounds":[[0,0,0],[.5,.5,.5]],"visible_particle_rows":2,"active_frames":1,"peak_opacity_milli":1000}
        old=merge_particle_camera_bounds(base,[a,b],spark_radius_fraction=.04)
        tight=merge_particle_camera_bounds(base,[a,b],spark_radius_fraction=.04,tight_spark_bounds=True)
        lo,hi=tight["camera_bounds"];span=max(v-u for u,v in zip(lo,hi))
        self.assertEqual(lo,base[0])
        self.assertEqual(hi[1:],base[1][1:])
        self.assertAlmostEqual(span,4/.96)
        self.assertAlmostEqual(tight["spark_radius_padding"],.04*span)
        self.assertLess(span,max(v-u for u,v in zip(*old["camera_bounds"])))
        self.assertEqual(merge_particle_camera_bounds(base,[b],spark_radius_fraction=.04,tight_spark_bounds=True)["camera_bounds"],base)
        with self.assertRaisesRegex(ValueError,"Tight spark bounds"):
            merge_particle_camera_bounds(base,[a],tight_spark_bounds=True)


    def test_tight_camera_bounds_randomized_envelope_invariants(self):
        import random
        from video_engine.arm_ik3d import merge_particle_camera_bounds
        rng=random.Random(23)
        for _ in range(100):
            corners=[[rng.uniform(-5,5) for _ in range(3)] for j in range(4)]
            base=[[min(a,b) for a,b in zip(*corners[:2])],[max(a,b) for a,b in zip(*corners[:2])]]
            particle=[[min(a,b) for a,b in zip(*corners[2:])],[max(a,b) for a,b in zip(*corners[2:])]]
            opacity=rng.randint(1,1000);fraction=rng.uniform(0,.2)
            report={"schema_version":1,"bounds":particle,"visible_particle_rows":2,"active_frames":1,"peak_opacity_milli":opacity}
            tight=merge_particle_camera_bounds(base,[report],spark_radius_fraction=fraction,tight_spark_bounds=True)
            legacy=merge_particle_camera_bounds(base,[report],spark_radius_fraction=fraction)
            lo,hi=tight["camera_bounds"];span=max(b-a for a,b in zip(lo,hi));radius=span*fraction*(opacity/1000)**.5
            self.assertLessEqual(span,max(b-a for a,b in zip(*legacy["camera_bounds"]))+1e-10)
            self.assertAlmostEqual(radius,tight["spark_radius_padding"],places=9)
            for k in range(3):
                self.assertLessEqual(lo[k],min(base[0][k],particle[0][k]-radius)+1e-10)
                self.assertGreaterEqual(hi[k],max(base[1][k],particle[1][k]+radius)-1e-10)

    def test_opacity_envelopes_keep_bright_inner_sparks_from_expanding_distant_edges(self):
        from video_engine.arm_ik3d import summarize_contact_particle_bounds,merge_particle_camera_bounds
        base=[[-1,-1,-1],[1,1,1]]
        particles=[{"position":[3,0,0],"opacity_milli":250},{"position":[0,0,0],"opacity_milli":1000},{"position":[99,0,0],"opacity_milli":0}]
        window={"schema_version":1,"fps":24,"start_frame":0,"end_frame_exclusive":2,"particle_frames":[{"schema_version":1,"fps":24,"frame":i,"particles":particles} for i in range(2)]}
        summary=summarize_contact_particle_bounds(window,include_opacity_envelopes=True)
        self.assertEqual(summary["visible_particle_rows"],4)
        self.assertEqual([r["band"] for r in summary["opacity_envelopes"]],[0,3])
        prev=merge_particle_camera_bounds(base,[summary],spark_radius_fraction=.04,tight_spark_bounds=True)
        current=merge_particle_camera_bounds(base,[summary],spark_radius_fraction=.04,tight_spark_bounds=True,use_opacity_envelopes=True)
        lo,hi=current["camera_bounds"];span=max(b-a for a,b in zip(lo,hi))
        self.assertEqual(current["opacity_envelope_count"],2)
        self.assertAlmostEqual(span,4/.98)
        self.assertLess(hi[0],prev["camera_bounds"][1][0])
        for p in particles[:2]:
            radius=span*.04*(p["opacity_milli"]/1000)**.5
            for k in range(3):
                self.assertLessEqual(lo[k],p["position"][k]-radius+1e-9)
                self.assertGreaterEqual(hi[k],p["position"][k]+radius-1e-9)
        invalid={**summary,"opacity_envelopes":summary["opacity_envelopes"][:1]}
        with self.assertRaisesRegex(ValueError,"Inconsistent particle opacity envelopes"):
            merge_particle_camera_bounds(base,[invalid],spark_radius_fraction=.04,tight_spark_bounds=True,use_opacity_envelopes=True)
        legacy=summarize_contact_particle_bounds(window,include_peak_opacity=True)
        self.assertEqual(merge_particle_camera_bounds(base,[legacy],spark_radius_fraction=.04,tight_spark_bounds=True,use_opacity_envelopes=True)["camera_bounds"],prev["camera_bounds"])


    def test_opacity_envelope_randomized_mixed_radius_containment(self):
        import random
        from video_engine.arm_ik3d import summarize_contact_particle_bounds,merge_particle_camera_bounds
        rng=random.Random(31)
        for _ in range(50):
            particles=[{"position":[rng.uniform(-4,4) for k in range(3)],"opacity_milli":rng.randint(1,1000)} for j in range(16)]
            window={"schema_version":1,"fps":24,"start_frame":0,"end_frame_exclusive":1,"particle_frames":[{"schema_version":1,"fps":24,"frame":0,"particles":particles}]}
            report=summarize_contact_particle_bounds(window,include_opacity_envelopes=True)
            base=[[-1,-1,-1],[1,1,1]]
            fraction=rng.uniform(0,.2)
            old=merge_particle_camera_bounds(base,[report],spark_radius_fraction=fraction,tight_spark_bounds=True)
            new=merge_particle_camera_bounds(base,[report],spark_radius_fraction=fraction,tight_spark_bounds=True,use_opacity_envelopes=True)
            lo,hi=new["camera_bounds"];span=max(v-u for u,v in zip(lo,hi))
            self.assertLessEqual(span,max(v-u for u,v in zip(*old["camera_bounds"]))+1e-9)
            for row in particles:
                radius=span*fraction*(row["opacity_milli"]/1000)**.5
                for k,v in enumerate(row["position"]):
                    self.assertLessEqual(lo[k],v-radius+1e-9)
                    self.assertGreaterEqual(hi[k],v+radius-1e-9)

    def test_shot_bounds_reuse_one_box_across_jobs_and_reset_at_cut(self):
        from video_engine.arm_ik3d import plan_shot_particle_camera_bounds,merge_particle_camera_bounds
        base={"a":[[-1,-1,-1],[1,1,1]],"b":[[-2,-2,-2],[2,2,2]]}
        empty={"schema_version":1,"bounds":None,"visible_particle_rows":0,"active_frames":0}
        far={"schema_version":1,"bounds":[[4,0,0],[4,0,0]],"visible_particle_rows":1,"active_frames":1,"peak_opacity_milli":250}
        windows=[{"shot_id":sid,"start_frame":i*4,"end_frame_exclusive":i*4+4,"particle_report":p} for i,(sid,p) in enumerate([("a",empty),("a",far),("b",empty)])]
        plan=plan_shot_particle_camera_bounds(base,windows)
        self.assertEqual(plan["frames"],12)
        self.assertEqual([row["shot_index"] for row in plan["jobs"]],[0,0,1])
        expected=merge_particle_camera_bounds(base["a"],[empty,far],spark_radius_fraction=.04,tight_spark_bounds=True,use_opacity_envelopes=True)
        self.assertEqual(plan["shots"][0]["camera_bounds"],expected["camera_bounds"])
        self.assertEqual(plan["shots"][0]["end_frame_exclusive"],8)
        self.assertEqual(plan["shots"][1]["camera_bounds"],base["b"])
        with self.assertRaisesRegex(ValueError,"Noncontiguous"):
            plan_shot_particle_camera_bounds(base,[windows[0],{**windows[1],"shot_id":"b"},{**windows[2],"shot_id":"a"}])
        with self.assertRaisesRegex(ValueError,"window bounds"):
            plan_shot_particle_camera_bounds(base,[windows[0],{**windows[1],"start_frame":5},windows[2]])


    def test_shot_box_unions_job_pose_extents_before_particle_padding(self):
        from video_engine.arm_ik3d import plan_shot_particle_camera_bounds
        base={"a":[[-1,-1,-1],[1,1,1]]}
        empty={"schema_version":1,"bounds":None,"visible_particle_rows":0,"active_frames":0}
        far={"schema_version":1,"bounds":[[4,0,0],[4,0,0]],"visible_particle_rows":1,"active_frames":1,"peak_opacity_milli":1000}
        windows=[{"shot_id":"a","start_frame":0,"end_frame_exclusive":4,"particle_report":empty,"character_bounds":[[-3,-1,-1],[1,1,1]]},
                 {"shot_id":"a","start_frame":4,"end_frame_exclusive":8,"particle_report":far,"character_bounds":[[-1,-1,-1],[2,2,2]]}]
        plan=plan_shot_particle_camera_bounds(base,windows)
        lo,hi=plan["shots"][0]["camera_bounds"];span=max(b-a for a,b in zip(lo,hi))
        self.assertEqual(lo[0],-3)
        self.assertGreaterEqual(hi[0]+1e-9,4+.04*span)
        self.assertEqual(hi[1],2)
        self.assertEqual(base["a"],[[-1,-1,-1],[1,1,1]])
        self.assertEqual([j["shot_index"] for j in plan["jobs"]],[0,0])
        with self.assertRaises(ValueError):plan_shot_particle_camera_bounds(base,[{**windows[0],"character_bounds":[[2,0,0],[1,0,0]]}])

    def test_packed_pose_bounds_match_expanded_and_cover_both_arms(self):
        from video_engine.arm_ik3d import summarize_motion_job_pose_bounds,plan_shot_particle_camera_bounds
        def pose(x):return {"shoulder":[0,0,0],"elbow":[x/2,0,1],"hand":[x,0,2],"clamped":False}
        motion={"schema_version":1,"fps":24,"poses":[pose(x) for x in (1,2,3,4)],"secondary_poses":[pose(x) for x in (-1,-2,-3,-4)]}
        windows=[(0,2),(2,4)]
        packed=pack_motion_contract(motion)
        out=summarize_motion_job_pose_bounds(packed,windows,padding=.25)
        self.assertEqual(out,summarize_motion_job_pose_bounds(motion,windows,padding=.25))
        self.assertEqual(out["pose_rows_checked"],8)
        self.assertEqual(out["jobs"][1]["character_bounds"],[[-4.25,-.25,-.25],[4.25,.25,2.25]])
        empty={"schema_version":1,"bounds":None,"visible_particle_rows":0,"active_frames":0}
        shot=plan_shot_particle_camera_bounds({"a":[[-1,-1,-1],[1,1,1]]},[{**j,"shot_id":"a","particle_report":empty} for j in out["jobs"]])
        self.assertEqual(shot["shots"][0]["camera_bounds"],[[-4.25,-1,-1],[4.25,1,2.25]])
        with self.assertRaisesRegex(ValueError,"FPS"):summarize_motion_job_pose_bounds({**packed,"fps":True},windows)
        long={**motion,"poses":[pose(1)]*25,"secondary_poses":[pose(-1)]*25}
        with self.assertRaisesRegex(ValueError,"job frame limit"):summarize_motion_job_pose_bounds(long,[(0,25)])
        packed["secondary_rows"][3][0]=float("nan")
        with self.assertRaisesRegex(ValueError,"Invalid 3D vector"):summarize_motion_job_pose_bounds(packed,windows)

    def test_motion_bounds_union_with_verified_evaluated_mesh_extents(self):
        from video_engine.arm_ik3d import summarize_motion_job_pose_bounds
        p={"shoulder":[0,0,0],"elbow":[.5,0,0],"hand":[1,0,0],"clamped":False}
        motion={"schema_version":1,"fps":24,"poses":[p]*4}
        evaluated=[{"start_frame":0,"end_frame_exclusive":2,"evaluated_pose_bounds":[[-2,-1,0],[2,1,3]]},
                   {"start_frame":2,"end_frame_exclusive":4,"evaluated_pose_bounds":[[-1,-2,-1],[1,2,2]]}]
        result=summarize_motion_job_pose_bounds(motion,[(0,2),(2,4)],padding=.2,evaluated_bounds=evaluated)
        self.assertEqual(result["jobs"][0]["character_bounds"],[[-2,-1,-.2],[2,1,3]])
        self.assertEqual(result["jobs"][1]["character_bounds"],[[-1,-2,-1],[1.2,2,2]])
        self.assertEqual(result["pose_rows_checked"],4)
        with self.assertRaisesRegex(ValueError,"coverage"):
            summarize_motion_job_pose_bounds(motion,[(0,2),(2,4)],evaluated_bounds=evaluated[::-1])

    def test_selected_pose_bounds_skip_unselected_payload_scans(self):
        from video_engine.arm_ik3d import summarize_motion_job_pose_bounds
        p={"shoulder":[0,0,0],"elbow":[.5,0,0],"hand":[1,0,0],"clamped":False}
        motion=pack_motion_contract({"schema_version":1,"fps":24,"poses":[p]*12,"secondary_poses":[p]*12})
        windows=[(0,4),(4,8),(8,12)]
        full=summarize_motion_job_pose_bounds(motion,windows)
        only=summarize_motion_job_pose_bounds(motion,windows,selected_job_indices=[1])
        self.assertEqual(only["jobs"],full["jobs"][1:2])
        self.assertEqual((full["pose_rows_checked"],only["pose_rows_checked"]),(24,8))
        motion["pose_rows"][0][0]=float("nan")
        # Partial output never claims to have validated unselected payloads.
        self.assertEqual(summarize_motion_job_pose_bounds(motion,windows,selected_job_indices=[1]),only)
        with self.assertRaises(ValueError):summarize_motion_job_pose_bounds(motion,windows)
        with self.assertRaisesRegex(ValueError,"selected pose bounds jobs"):summarize_motion_job_pose_bounds(motion,windows,selected_job_indices=[3])

    def test_long_sparse_particle_windows_match_chunks_and_bounds(self):
        from video_engine import arm_ik3d as a
        events=[{"id":"late","start_frame":40,"end_frame_exclusive":44,"position":[1,0,0]},
                {"id":"early","start_frame":1,"end_frame_exclusive":5,"position":[0,0,0]},
                {"id":"overlap","start_frame":42,"end_frame_exclusive":46,"position":[0,1,0],"normal":[1,0,0]}]
        p={"schema_version":1,"fps":24,"frames":48,"vfx_events":events}
        with self.assertRaises(ValueError):a.sample_contact_particle_window(p,0,48)
        w=a.sample_contact_particle_window(p,0,48,max_window_frames=48,particles_per_event=4)
        chunks=[a.sample_contact_particle_window(p,i,i+24,particles_per_event=4) for i in (0,24)]
        self.assertEqual(w["particle_frames"],sum((c["particle_frames"] for c in chunks),[]))
        ids=[row["event_id"] for row in w["particle_frames"][42]["particles"]]
        self.assertEqual(ids,["late"]*4+["overlap"]*4)
        r=a.summarize_contact_particle_bounds(w,max_window_frames=48,include_opacity_envelopes=True)
        small=[a.summarize_contact_particle_bounds(c,include_opacity_envelopes=True) for c in chunks]
        box=[[-1,-1,-1],[1,1,1]]
        long=a.plan_shot_particle_camera_bounds({"a":box},[{"shot_id":"a","start_frame":0,"end_frame_exclusive":48,"particle_report":r}],max_window_frames=48)
        short=a.plan_shot_particle_camera_bounds({"a":box},[{"shot_id":"a","start_frame":i*24,"end_frame_exclusive":(i+1)*24,"particle_report":x} for i,x in enumerate(small)])
        self.assertEqual(long["shots"][0]["windows"],1)
        self.assertEqual(short["shots"][0]["windows"],2)
        self.assertEqual({k:v for k,v in long["shots"][0].items() if k!="windows"},{k:v for k,v in short["shots"][0].items() if k!="windows"})
        with self.assertRaises(ValueError):a.summarize_contact_particle_bounds(w)
        with self.assertRaises(ValueError):a.sample_contact_particle_window(p,0,48,max_window_frames=97)

    def test_long_pose_bounds_selected_job_avoids_unused_slices(self):
        from video_engine.arm_ik3d import summarize_motion_job_pose_bounds as bounds
        p={"shoulder":[0,0,0],"elbow":[.5,0,0],"hand":[1,0,0],"clamped":False}
        m=pack_motion_contract({"schema_version":1,"fps":24,"poses":[p]*72,"secondary_poses":[p]*72})
        cuts=[(0,24),(24,72)]
        with self.assertRaisesRegex(ValueError,"frame limit"):bounds(m,cuts)
        full=bounds(m,cuts,max_window_frames=48)
        slices=[]
        class Trace(list):
            def __getitem__(self,key):
                if isinstance(key,slice):slices.append((key.start,key.stop))
                return super().__getitem__(key)
        m["pose_rows"]=Trace(m["pose_rows"]);m["secondary_rows"]=Trace(m["secondary_rows"])
        only=bounds(m,cuts,max_window_frames=48,selected_job_indices=[1])
        self.assertEqual(only["jobs"],full["jobs"][1:])
        self.assertEqual((full["pose_rows_checked"],only["pose_rows_checked"]),(144,96))
        self.assertEqual(slices,[(24,72),(24,72)])
        with self.assertRaisesRegex(ValueError,"frame limit"):bounds(m,cuts,max_window_frames=97)

    def test_camera_plan_binds_complete_motion_pose_report_by_frame_range(self):
        from video_engine.arm_ik3d import summarize_motion_job_pose_bounds,plan_shot_particle_camera_bounds,sample_contact_particle_window,summarize_contact_particle_bounds
        def rows(xs):return [dict(shoulder=[0,0,0],elbow=[0,0,0],hand=[x,0,0],clamped=False) for x in xs]
        motion=dict(schema_version=1,fps=24,poses=rows([0,1,2,3]))
        pose=summarize_motion_job_pose_bounds(motion,[(0,2),(2,4)],evaluated_bounds=[
            {"start_frame":0,"end_frame_exclusive":2,"evaluated_pose_bounds":[[-2,-1,-1],[2,1,1]]},
            {"start_frame":2,"end_frame_exclusive":4,"evaluated_pose_bounds":[[-1,-1,-1],[4,1,1]]}])
        plan={"schema_version":1,"fps":24,"frames":4,"vfx_events":[]}
        windows=[{"shot_id":"shot","start_frame":a,"end_frame_exclusive":b,"particle_report":summarize_contact_particle_bounds(sample_contact_particle_window(plan,a,b))} for a,b in ((0,2),(2,4))]
        base={"shot":[[-1,-1,-1],[1,1,1]]}
        result=plan_shot_particle_camera_bounds(base,windows,motion_pose_bounds=pose)
        explicit=plan_shot_particle_camera_bounds(base,[{**w,"character_bounds":p["character_bounds"]} for w,p in zip(windows,pose["jobs"])])
        self.assertEqual(result,explicit)
        self.assertEqual(result["shots"][0]["camera_bounds"],[[-2,-1,-1],[4,1,1]])
        with self.assertRaisesRegex(ValueError,"coverage"):
            plan_shot_particle_camera_bounds(base,windows,motion_pose_bounds={**pose,"jobs":list(reversed(pose["jobs"]))})

    def test_long_camera_particle_report_matches_split_windows(self):
        from video_engine.arm_ik3d import summarize_contact_particle_bounds,plan_shot_particle_camera_bounds,merge_particle_camera_bounds
        def report(a,b):
            window={"schema_version":1,"fps":24,"start_frame":a,"end_frame_exclusive":b,"particle_frames":[
                {"schema_version":1,"fps":24,"frame":i,"particles":[{"position":[i/20,0,0],"opacity_milli":500+(i%2)*250}]} for i in range(a,b)]}
            return summarize_contact_particle_bounds(window,include_opacity_envelopes=True,max_window_frames=48)
        base={"shot":[[-1,-1,-1],[1,1,1]]}
        def row(a,b):return {"shot_id":"shot","start_frame":a,"end_frame_exclusive":b,"particle_report":report(a,b)}
        full=row(0,48)
        with self.assertRaisesRegex(ValueError,"report"):
            merge_particle_camera_bounds(base["shot"],[full["particle_report"]])
        long=plan_shot_particle_camera_bounds(base,[full],max_window_frames=48)
        short=plan_shot_particle_camera_bounds(base,[row(0,24),row(24,48)])
        self.assertEqual(long["shots"][0]["camera_bounds"],short["shots"][0]["camera_bounds"])
        self.assertEqual(long["shots"][0]["active_frames_sum"],48)
        self.assertEqual((len(long["jobs"]),len(short["jobs"])),(1,2))
        with self.assertRaises(ValueError):
            plan_shot_particle_camera_bounds(base,[full])

    def test_adaptive_particle_density_preserves_ids_and_chunk_parity(self):
        from video_engine.arm_ik3d import sample_contact_particle_window,sample_contact_particles
        plan={"schema_version":1,"fps":24,"frames":4,"vfx_events":[
          {"id":"weak","start_frame":0,"end_frame_exclusive":4,"position":[0.,0.,0.],"intensity_milli":250},
          {"id":"strong","start_frame":0,"end_frame_exclusive":4,"position":[1.,0.,0.],"intensity_milli":1000}]}
        opts=dict(particles_per_event=8,gravity=0)
        baseline=sample_contact_particle_window(plan,0,4,**opts)["particle_frames"]
        fast=sample_contact_particle_window(plan,0,4,adaptive_particle_count=True,**opts)["particle_frames"]
        self.assertEqual((sum(len(x["particles"]) for x in baseline),sum(len(x["particles"]) for x in fast)),(48,30))
        for a,b in zip(baseline,fast):
            self.assertEqual([p for p in a["particles"] if p["event_id"]=="strong" or p["particle"] in (0,4)],b["particles"])
            self.assertEqual(b,sample_contact_particles(plan,b["frame"],adaptive_particle_count=True,**opts))
        self.assertEqual(fast[:2]+fast[2:],sample_contact_particle_window(plan,0,2,adaptive_particle_count=True,**opts)["particle_frames"]+sample_contact_particle_window(plan,2,4,adaptive_particle_count=True,**opts)["particle_frames"])
        with self.assertRaisesRegex(ValueError,"adaptive"):
            sample_contact_particle_window(plan,0,4,adaptive_particle_count=1,**opts)

    def test_particle_floor_rebound_and_chunk_parity(self):
        from video_engine.arm_ik3d import sample_contact_particle_window,sample_contact_particles
        plan={"schema_version":1,"fps":24,"frames":24,"vfx_events":[{"id":"hit","start_frame":0,"end_frame_exclusive":24,"position":[0,0,.03]}]}
        opts=dict(particles_per_event=8,speed=3.,gravity=9.81)
        raw=sample_contact_particle_window(plan,0,24,**opts)["particle_frames"]
        fixed=sample_contact_particle_window(plan,0,24,floor_z=0,**opts)["particle_frames"]
        below=lambda rows:sum(p["position"][2]<0 for f in rows for p in f["particles"])
        self.assertGreater(below(raw),0)
        self.assertEqual(below(fixed),0)
        self.assertEqual(fixed[:9],sample_contact_particle_window(plan,0,9,floor_z=0,**opts)["particle_frames"])
        self.assertEqual(fixed[9:],sample_contact_particle_window(plan,9,24,floor_z=0,**opts)["particle_frames"])
        self.assertEqual(fixed[3],sample_contact_particles(plan,3,floor_z=0,**opts))
        for a,b in zip(raw,fixed):
            self.assertEqual([p["position"][:2] for p in a["particles"]],[p["position"][:2] for p in b["particles"]])
        self.assertGreater(fixed[1]["particles"][-1]["position"][2],0)
        self.assertEqual(fixed[20]["particles"][-1]["position"][2],0)
        for extra in ({"floor_z":True},{"floor_z":0,"launch_drag":1},{"floor_z":.1},{"floor_z":0,"gravity_axis":"y"},{"floor_z":0,"floor_restitution":1.1}):
            with self.assertRaisesRegex(ValueError,"floor"):sample_contact_particles(plan,3,**opts,**extra)
        print(f"Below-floor particle rows: {below(raw)} -> {below(fixed)}")

    def test_world_floor_after_axis_remap_and_scale(self):
        from video_engine.arm_ik3d import sample_contact_particle_window,sample_contact_particles
        plan={"schema_version":1,"fps":24,"frames":24,"vfx_events":[{"id":"hit","start_frame":0,"end_frame_exclusive":24,"position":[.1,0,0]}]}
        transform={"schema_version":1,"axis_map":["z","y","-x"],"scale":2.,"translation":[0.,0.,.4]}
        opts=dict(particles_per_event=8,speed=3.,gravity=9.81,world_transform=transform,gravity_space="world")
        raw=sample_contact_particle_window(plan,0,24,**opts)["particle_frames"]
        fixed=sample_contact_particle_window(plan,0,24,floor_z=.1,**opts)["particle_frames"]
        below=lambda rows:sum(p["position"][2]<.1 for f in rows for p in f["particles"])
        self.assertGreater(below(raw),0);self.assertEqual(below(fixed),0)
        self.assertEqual(fixed[10:],sample_contact_particle_window(plan,10,24,floor_z=.1,**opts)["particle_frames"])
        self.assertEqual(fixed[7],sample_contact_particles(plan,7,floor_z=.1,**opts))
        self.assertEqual([[p["position"][:2] for p in f["particles"]] for f in raw],[[p["position"][:2] for p in f["particles"]] for f in fixed])
        self.assertAlmostEqual(fixed[0]["particles"][0]["position"][2],.2)
        with self.assertRaisesRegex(ValueError,"floor policy"):
            sample_contact_particles(plan,1,floor_z=.1,**{**opts,"gravity_space":"local"})
        print(f"Remapped world floor penetrations: {below(raw)} -> {below(fixed)}")

    def test_floor_friction_retains_contact_and_stops_tangential_motion(self):
        from video_engine.arm_ik3d import sample_contact_particle_window,sample_contact_particles
        plan={"schema_version":1,"fps":24,"frames":24,"vfx_events":[{"id":"hit","start_frame":0,"end_frame_exclusive":24,"position":[.1,0,0]}]}
        transform={"schema_version":1,"axis_map":["z","y","-x"],"scale":2.,"translation":[0.,0.,.4]}
        opts=dict(particles_per_event=8,speed=3.,gravity=9.81,world_transform=transform,gravity_space="world",floor_z=.1,floor_restitution=0.)
        sample=lambda **kw:sample_contact_particle_window(plan,0,24,**opts,**kw)["particle_frames"]
        legacy=sample();self.assertEqual(legacy,sample(floor_friction=0))
        half=sample(floor_friction=.5);stop=sample(floor_friction=1.)
        self.assertEqual(stop[:1],legacy[:1])
        self.assertEqual(stop[10:],sample_contact_particle_window(plan,10,24,**opts,floor_friction=1)["particle_frames"])
        self.assertEqual(stop[7],sample_contact_particles(plan,7,**opts,floor_friction=1))
        for f,a,b in zip(legacy,half,stop):
            for x,y,z in zip(f["particles"],a["particles"],b["particles"]):
                self.assertEqual(x["position"][2],z["position"][2])
                self.assertGreaterEqual(z["position"][2],.1)
                for j in range(2):self.assertAlmostEqual(y["position"][j],(x["position"][j]+z["position"][j])/2)
        stationary=moving=0
        for p,q,a,b in zip(stop[20]["particles"],stop[22]["particles"],legacy[20]["particles"],legacy[22]["particles"]):
            if p["position"][2]==q["position"][2]==.1:
                stationary+=p["position"][:2]==q["position"][:2]
                moving+=a["position"][:2]!=b["position"][:2]
        self.assertGreater(stationary,0);self.assertGreater(moving,0)
        print("After-contact moving particles (legacy -> full friction):",moving, "->", moving-stationary)
        for bad in (True,-1,1.1,float("nan")):
            with self.assertRaisesRegex(ValueError,"floor friction"):sample(floor_friction=bad)
        with self.assertRaisesRegex(ValueError,"floor friction"):sample_contact_particles(plan,2,floor_friction=.5)
