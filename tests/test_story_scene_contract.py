import json,unittest
from video_engine.story_continuity import Scene,Dialogue
from video_engine.storyboard import Shot
from video_engine.story_scene_contract import build_scene_contract
class SceneContractTests(unittest.TestCase):
    def test_stable_ids_and_timing(self):
        scenes=[Scene(Shot("opening",2),("A",),updates=(("location","market"),)),
                Scene(Shot("next",3,camera="tracking"),("A","B"),requires=(("location","market"),),dialogue=(Dialogue("A","hello",.5,1),))]
        r=build_scene_contract(["A","B"],scenes)
        self.assertEqual(r["duration_seconds"],5)
        self.assertEqual(r["scenes"][1]["dialogue"][0]["start_seconds"],2.5)
        self.assertEqual(r["scenes"][0]["character_ids"][0],r["scenes"][1]["character_ids"][0])
        self.assertEqual(r,json.loads(json.dumps(r)))
        self.assertEqual(r,build_scene_contract(["A","B"],scenes))
    def test_unknown_timing_and_continuity(self):
        s=Scene(Shot("s",1),("A",),dialogue=(Dialogue("A","hi"),))
        self.assertIsNone(build_scene_contract(["A"],[s])["scenes"][0]["dialogue"][0]["start_seconds"])
        with self.assertRaises(ValueError):build_scene_contract(["A"],[Scene(Shot("s",1),("A",),requires=(("place","unknown"),))])


    def test_generation_requests_stable_for_reordered_scenes(self):
        from video_engine.story_scene_contract import build_character_generation_requests,build_scene_contract
        from video_engine.storyboard import Shot
        from video_engine.story_continuity import Scene
        contract=build_scene_contract(["A","B"],[Scene(Shot("one",1),("A","B")),Scene(Shot("two",1),("A",))])
        a,b=(row["id"] for row in contract["characters"])
        designs={a:{"prompt":"Original blue explorer","outfit_color":"#AABBCC","views":["side","front"]},b:{"prompt":"Original mechanic"}}
        first=build_character_generation_requests(contract,designs,project_seed=42)
        again=build_character_generation_requests({**contract,"scenes":list(reversed(contract["scenes"]))},designs,project_seed=42)
        self.assertEqual(first,again);self.assertNotEqual(first[a]["seed"],first[b]["seed"])
        self.assertEqual(first[a]["views"],["front","side"]);self.assertEqual(first[a]["outfit_color"],"#aabbcc")
        self.assertNotEqual(first[a]["seed"],build_character_generation_requests(contract,designs,project_seed=43)[a]["seed"])
        with self.assertRaisesRegex(ValueError,"Missing or unexpected"):
            build_character_generation_requests(contract,{a:designs[a]})

    def test_structured_design_prompt_is_canonical(self):
        from video_engine.story_scene_contract import build_character_generation_requests
        contract=build_scene_contract(["A"],[Scene(Shot("one",1),("A",))])
        cid=contract["characters"][0]["id"]
        design={"prompt":"Original wanderer","outfit":"indigo coat","appearance":"silver hair","body_type":"tall","expression":"calm","palette":"cool blue"}
        first=build_character_generation_requests(contract,{cid:design},project_seed=5)
        second=build_character_generation_requests(contract,{cid:dict(reversed(list(design.items())))},project_seed=5)
        self.assertEqual(first,second)
        self.assertEqual(first[cid]["prompt"],"Original wanderer; Appearance: silver hair; Body type: tall; Outfit: indigo coat; Expression: calm; Palette: cool blue")
        with self.assertRaisesRegex(ValueError,"descriptor"):
            build_character_generation_requests(contract,{cid:{**design,"outfit":""}})

    def test_explicit_revision_changes_only_selected_character_seed(self):
        from video_engine.story_scene_contract import build_character_generation_requests
        contract=build_scene_contract(["A","B"],[Scene(Shot("one",1),("A","B"))])
        a,b=(c["id"] for c in contract["characters"])
        designs={a:{"prompt":"Original explorer"},b:{"prompt":"Original mechanic"}}
        first=build_character_generation_requests(contract,designs,project_seed=9)
        changed=build_character_generation_requests(contract,{**designs,a:{**designs[a],"design_revision":1}},project_seed=9)
        self.assertNotEqual(first[a]["seed"],changed[a]["seed"])
        self.assertEqual(first[b],changed[b])
        fixed=build_character_generation_requests(contract,{**designs,a:{**designs[a],"seed":42}},project_seed=9)
        self.assertEqual(fixed[a]["seed"],42)
        with self.assertRaisesRegex(ValueError,"revision or seed"):
            build_character_generation_requests(contract,{**designs,a:{**designs[a],"design_revision":1,"seed":42}})

    def test_local_reference_mapping_requires_adapter_and_keeps_contract(self):
        from video_engine.story_scene_contract import build_character_generation_requests
        contract=build_scene_contract(["A","B"],[Scene(Shot("one",1),("A","B"))])
        a,b=(c["id"] for c in contract["characters"])
        before=json.dumps(contract)
        designs={a:{"prompt":"Original explorer","model_id":"local-reference-adapter"},b:{"prompt":"Original mechanic"}}
        first=build_character_generation_requests(contract,designs,project_seed=9)
        refs=build_character_generation_requests(contract,designs,project_seed=9,reference_paths={a:"references/explorer.png"})
        self.assertEqual(refs[a]["reference_path"],"references/explorer.png")
        self.assertEqual(first[b],refs[b]);self.assertEqual(before,json.dumps(contract))
        self.assertEqual(first[a]["seed"],refs[a]["seed"])
        for mapping in ({b:"ref.png"},{"unknown":"ref.png"},{a:""}):
            with self.assertRaises(ValueError):build_character_generation_requests(contract,designs,reference_paths=mapping)

    def test_reference_fingerprint_binding_is_canonical_and_explicit(self):
        from video_engine.story_scene_contract import build_character_generation_requests
        contract=build_scene_contract(["A"],[Scene(Shot("one",1),("A",))])
        cid=contract["characters"][0]["id"]
        designs={cid:{"prompt":"Original explorer","model_id":"local-reference-adapter","design_revision":2}}
        fp={"schema_version":1,"bytes":32,"sha256":"a"*64}
        result=build_character_generation_requests(contract,designs,reference_paths={cid:"ref.png"},reference_fingerprints={cid:fp})
        self.assertEqual(result[cid]["expected_reference_fingerprint"],fp)
        self.assertIsNot(result[cid]["expected_reference_fingerprint"],fp)
        with self.assertRaisesRegex(ValueError,"fingerprint mapping"):
            build_character_generation_requests(contract,designs,reference_fingerprints={cid:fp})
        with self.assertRaisesRegex(ValueError,"reference fingerprint"):
            build_character_generation_requests(contract,designs,reference_paths={cid:"ref.png"},reference_fingerprints={cid:{**fp,"sha256":"bad"}})

    def test_design_face_hair_eyes_and_required_morph_targets(self):
        from video_engine.story_scene_contract import build_character_generation_requests
        contract=build_scene_contract(["A"],[Scene(Shot("one",1),("A",))])
        cid=contract["characters"][0]["id"]
        d={"prompt":"Original explorer","model_id":"local-3d-adapter","dimension":"3d","face":"angular face","hair":"short silver hair","eyes":"amber eyes","required_morph_targets":["Smile","BlinkLeft"]}
        r=build_character_generation_requests(contract,{cid:d})[cid]
        self.assertEqual(r["required_morph_targets"],["BlinkLeft","Smile"])
        for label in ("Face: angular face","Hair: short silver hair","Eyes: amber eyes"):self.assertIn(label,r["prompt"])
        self.assertEqual(r,build_character_generation_requests(contract,{cid:{**d,"required_morph_targets":["BlinkLeft","Smile"]}})[cid])
        with self.assertRaisesRegex(ValueError,"morph target design"):
            build_character_generation_requests(contract,{cid:{**d,"dimension":"2d"}})

    def test_expression_preview_matches_render_contract(self):
        from video_engine.story_scene_contract import build_character_generation_requests,plan_character_expression_preview
        contract=build_scene_contract(["A"],[Scene(Shot("one",1),("A",))])
        cid=contract["characters"][0]["id"]
        req=build_character_generation_requests(contract,{cid:{"prompt":"Original explorer","model_id":"local-3d","dimension":"3d","required_morph_targets":["Smile","BlinkLeft"]}})[cid]
        plan=plan_character_expression_preview(req,{"Smile":[(0,0),(2,1000),(4,0)],"BlinkLeft":[(0,1000),(4,0)]},frames=5)
        self.assertEqual(plan,{"schema_version":1,"fps":24,"frames":5,"tracks":{"BlinkLeft":[1000,750,500,250,0],"Smile":[0,500,1000,500,0]}})
        self.assertEqual(plan,json.loads(json.dumps(plan)))
        self.assertEqual(plan_character_expression_preview(req,{"Smile":[(0,123)]},frames=1)["tracks"]["Smile"],[123])
        for keys in ({"Smile":[(1,0),(4,1000)]},{"Smile":[(0,0),(0,1),(4,0)]},{"Smile":[(0,True),(4,0)]},{"Unknown":[(0,0),(4,0)]}):
            with self.assertRaises(ValueError):plan_character_expression_preview(req,keys,frames=5)

    def test_long_expression_track_slices_once_and_preserves_edges(self):
        from video_engine.story_scene_contract import plan_character_expression_jobs,plan_character_expression_preview
        req={"dimension":"3d","required_morph_targets":["Smile"]}
        plan=plan_character_expression_jobs(req,{"Smile":[(0,0),(24,1000),(48,0)]},frames=49,max_frames_per_job=24)
        self.assertEqual([(j["start_frame"],j["end_frame_exclusive"]) for j in plan["jobs"]],[(0,24),(24,48),(48,49)])
        vals=[v for job in plan["jobs"] for v in job["expression_plan"]["tracks"]["Smile"]]
        self.assertEqual(len(vals),49)
        self.assertEqual((vals[23],vals[24],vals[25],vals[-1]),(958,1000,958,0))
        small=plan_character_expression_jobs(req,{"Smile":[(0,0),(8,1000)]},frames=9,max_frames_per_job=3)
        self.assertEqual([v for j in small["jobs"] for v in j["expression_plan"]["tracks"]["Smile"]],
            plan_character_expression_preview(req,{"Smile":[(0,0),(8,1000)]},frames=9)["tracks"]["Smile"])
        for options in ({"frames":769},{"frames":49,"max_frames_per_job":25}):
            with self.assertRaises(ValueError):plan_character_expression_jobs(req,{"Smile":[(0,0),(48,0)]},**options)

    def test_expression_binding_preserves_job_ids_and_independent_shot_tracks(self):
        from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs,build_character_generation_requests,bind_scene_expression_jobs
        contract=build_frame_scene_contract(["A","B"],[Scene(Shot("one",2),("A",)),Scene(Shot("two",1),("A","B"))])
        a,b=(row["id"] for row in contract["characters"]);s1,s2=(row["id"] for row in contract["scenes"])
        req=build_character_generation_requests(contract,{a:{"prompt":"Original A","model_id":"local","dimension":"3d","required_morph_targets":["Smile"]},b:{"prompt":"Original B"}})
        jobs=scene_render_jobs(contract,max_frames_per_job=24);before=json.dumps(jobs)
        expressions={s1:{a:{"Smile":[(0,0),(47,1000)]}},s2:{a:{"Smile":[(0,0),(23,0)]}}}
        result=bind_scene_expression_jobs(contract,jobs,req,expressions)
        self.assertEqual((result["track_samples"],len(result["jobs"])),(72,3))
        tracks=[result["jobs"][job["id"]]["characters"][a]["tracks"]["Smile"] for job in jobs]
        self.assertEqual((tracks[0][-1],tracks[1][0],tracks[1][-1],tracks[2][0]),(489,511,1000,0))
        self.assertEqual(json.dumps(jobs),before)
        self.assertEqual(result,json.loads(json.dumps(result)))
        with self.assertRaisesRegex(ValueError,"mapping"):
            bind_scene_expression_jobs(contract,jobs,req,{s1:{b:{"Smile":[(0,0),(47,0)]}}})
        with self.assertRaisesRegex(ValueError,"budget"):
            bind_scene_expression_jobs(contract,jobs,req,expressions,max_track_samples=1)
        with self.assertRaisesRegex(ValueError,"bounds"):
            bind_scene_expression_jobs(contract,[{**jobs[0],"scene_start_frame":1},*jobs[1:]],req,expressions)

    def test_character_animation_bindings_share_job_offsets_and_preserve_default(self):
        from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs,bind_scene_expression_jobs
        contract=build_frame_scene_contract(["A","B"],[Scene(Shot("one",2),("A","B"))])
        a,b=(row["id"] for row in contract["characters"]);sid=contract["scenes"][0]["id"]
        jobs=scene_render_jobs(contract,max_frames_per_job=24);before=json.dumps(jobs)
        req={a:{},b:{}}
        rows={a:{"asset_key":"a"*64,"animation_offset_frames":3},b:{"asset_key":"b"*64,"animation_offset_frames":12}}
        r=bind_scene_expression_jobs(contract,jobs,req,{},animation_bindings={sid:rows})
        self.assertEqual([r["animation_jobs"][j["id"]][a]["animation_offset_frames"] for j in jobs],[3,27])
        self.assertEqual([r["animation_jobs"][j["id"]][b]["animation_offset_frames"] for j in jobs],[12,36])
        self.assertEqual(r["animation_jobs"][jobs[1]["id"]][b]["asset_key"],"b"*64)
        self.assertEqual(r["track_samples"],0)
        self.assertEqual(json.dumps(jobs),before)
        self.assertNotIn("animation_jobs",bind_scene_expression_jobs(contract,jobs,req,{}))
        with self.assertRaisesRegex(ValueError,"preview frame limit"):
            bind_scene_expression_jobs(contract,scene_render_jobs(contract,max_frames_per_job=1),req,{},animation_bindings={sid:rows})
        for row in ({**rows[a],"asset_key":"bad"},{**rows[a],"animation_offset_frames":100000},{**rows[a],"animation_offset_frames":True}):
            with self.assertRaisesRegex(ValueError,"animation asset binding"):
                bind_scene_expression_jobs(contract,jobs,req,{},animation_bindings={sid:{a:row}})

    def test_animation_clip_length_preflight_and_exact_boundary(self):
        from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs,bind_scene_expression_jobs
        contract=build_frame_scene_contract(["A"],[Scene(Shot("one",2),("A",))])
        cid=contract["characters"][0]["id"];sid=contract["scenes"][0]["id"]
        jobs=scene_render_jobs(contract,max_frames_per_job=24);base={"asset_key":"a"*64,"animation_offset_frames":3}
        def bind(length):
            return bind_scene_expression_jobs(contract,jobs,{cid:{}},{},animation_bindings={sid:{cid:{**base,"clip_frames":length}}})
        r=bind(51)
        self.assertEqual(r["animation_jobs"][jobs[-1]["id"]][cid],{"asset_key":"a"*64,"animation_offset_frames":27})
        with self.assertRaisesRegex(ValueError,"exceeds clip length"):bind(50)
        for bad in (True,0,100002,"51"):
            with self.assertRaisesRegex(ValueError,"clip length"):bind(bad)

    def test_adjacent_animation_continuation_and_clip_inheritance(self):
        from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs,bind_scene_expression_jobs
        contract=build_frame_scene_contract(["A"],[Scene(Shot("one",1),("A",)),Scene(Shot("two",1),("A",))])
        cid=contract["characters"][0]["id"];s1,s2=[s["id"] for s in contract["scenes"]]
        jobs=scene_render_jobs(contract,max_frames_per_job=12);asset="a"*64
        initial={"asset_key":asset,"animation_offset_frames":2,"clip_frames":50}
        carry={"asset_key":asset,"continue_previous":True}
        def bind(a,b):
            mapping={s2:{cid:b}}
            if a is not None:mapping[s1]={cid:a}
            return bind_scene_expression_jobs(contract,jobs,{cid:{}},{},animation_bindings=mapping)
        r=bind(initial,carry)
        self.assertEqual([r["animation_jobs"][j["id"]][cid]["animation_offset_frames"] for j in jobs],[2,14,26,38])
        with self.assertRaisesRegex(ValueError,"exceeds clip length"):bind({**initial,"clip_frames":49},carry)
        with self.assertRaisesRegex(ValueError,"matching asset"):bind(None,carry)
        with self.assertRaisesRegex(ValueError,"matching asset"):bind(initial,{**carry,"asset_key":"b"*64})
        with self.assertRaisesRegex(ValueError,"Conflicting"):bind(initial,{**carry,"clip_frames":51})
        with self.assertRaisesRegex(ValueError,"continuation"):bind(initial,{**carry,"animation_offset_frames":0})

    def test_verified_asset_timing_derives_clip_length_before_jobs(self):
        from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs,bind_scene_expression_jobs
        contract=build_frame_scene_contract(["A"],[Scene(Shot("one",1),("A",))])
        cid=contract["characters"][0]["id"];sid=contract["scenes"][0]["id"]
        jobs=scene_render_jobs(contract,max_frames_per_job=12);asset="a"*64
        row={"asset_key":asset,"animation_offset_frames":1}
        timing={"schema_version":1,"clips":[{"start_seconds":.125,"end_seconds":1.125}],"unique_time_accessors":1,"time_keys_checked":2}
        def bind(r,t):
            return bind_scene_expression_jobs(contract,jobs,{cid:{}},{},animation_bindings={sid:{cid:r}},animation_asset_timing=t)
        result=bind(row,{asset:timing})
        self.assertEqual([result["animation_jobs"][j["id"]][cid]["animation_offset_frames"] for j in jobs],[1,13])
        with self.assertRaisesRegex(ValueError,"exceeds clip length"):bind({**row,"animation_offset_frames":2},{asset:timing})
        with self.assertRaisesRegex(ValueError,"differs from verified"):bind({**row,"clip_frames":26},{asset:timing})
        with self.assertRaisesRegex(ValueError,"Missing verified"):bind(row,{"b"*64:timing})
        with self.assertRaisesRegex(ValueError,"single-clip"):bind(row,{asset:{**timing,"clips":timing["clips"]*2}})

    def test_asset_fingerprint_propagates_to_each_derived_job(self):
        from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs,bind_scene_expression_jobs
        contract=build_frame_scene_contract(["A"],[Scene(Shot("one",1),("A",))])
        cid=contract["characters"][0]["id"];sid=contract["scenes"][0]["id"]
        jobs=scene_render_jobs(contract,max_frames_per_job=12);asset="a"*64
        timing={"schema_version":1,"clips":[{"start_seconds":0.,"end_seconds":1.}],"unique_time_accessors":1,"time_keys_checked":2,"asset_sha256":"c"*64}
        def bind(t):
            return bind_scene_expression_jobs(contract,jobs,{cid:{}},{},animation_bindings={sid:{cid:{"asset_key":asset,"animation_offset_frames":0}}},animation_asset_timing={asset:t})
        result=bind(timing)
        self.assertEqual([result["animation_jobs"][j["id"]][cid]["expected_sha256"] for j in jobs],["c"*64]*2)
        with self.assertRaisesRegex(ValueError,"asset fingerprint"):bind({**timing,"asset_sha256":"invalid"})
        timing.pop("asset_sha256")
        self.assertNotIn("expected_sha256",bind(timing)["animation_jobs"][jobs[0]["id"]][cid])

    def test_required_animation_fingerprint_prevents_unbound_asset_job(self):
        from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs,bind_scene_expression_jobs
        contract=build_frame_scene_contract(["A"],[Scene(Shot("one",1),("A",))])
        cid=contract["characters"][0]["id"];sid=contract["scenes"][0]["id"]
        jobs=scene_render_jobs(contract,max_frames_per_job=12);asset="a"*64
        timing={"schema_version":1,"clips":[{"start_seconds":0.,"end_seconds":1.}],"unique_time_accessors":1,"time_keys_checked":2}
        def bind(t):
            return bind_scene_expression_jobs(contract,jobs,{cid:{}},{},animation_bindings={sid:{cid:{"asset_key":asset,"animation_offset_frames":0}}},animation_asset_timing=t,require_animation_fingerprint=True)
        with self.assertRaisesRegex(ValueError,"policy requires"):bind(None)
        with self.assertRaisesRegex(ValueError,"Missing verified animation asset fingerprint"):bind({asset:timing})
        result=bind({asset:{**timing,"asset_sha256":"d"*64}})
        self.assertEqual([result["animation_jobs"][j["id"]][cid]["expected_sha256"] for j in jobs],["d"*64]*2)

    def test_required_animation_paths_reject_incomplete_verified_clip(self):
        from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs,bind_scene_expression_jobs
        contract=build_frame_scene_contract(["A"],[Scene(Shot("one",1),("A",))])
        cid=contract["characters"][0]["id"];sid=contract["scenes"][0]["id"]
        jobs=scene_render_jobs(contract,max_frames_per_job=12);asset="a"*64
        timing={"schema_version":1,"clips":[{"start_seconds":0.,"end_seconds":1.}],"unique_time_accessors":1,"time_keys_checked":2,"clip_channel_paths":[["rotation","weights"]]}
        def bind(t,paths):
            return bind_scene_expression_jobs(contract,jobs,{cid:{}},{},animation_bindings={sid:{cid:{"asset_key":asset,"animation_offset_frames":0}}},animation_asset_timing={asset:t},required_animation_paths=paths)
        self.assertEqual(len(bind(timing,{asset:["rotation","weights"]})["animation_jobs"]),2)
        with self.assertRaisesRegex(ValueError,"Missing required animation paths"):bind(timing,{asset:["translation"]})
        with self.assertRaisesRegex(ValueError,"Unused required animation asset"):bind(timing,{"b"*64:["rotation"]})
        with self.assertRaisesRegex(ValueError,"Invalid required animation paths"):bind(timing,{asset:["rotation","rotation"]})
        with self.assertRaisesRegex(ValueError,"Invalid verified animation paths"):bind({**timing,"clip_channel_paths":[["fake"]]}, {asset:["rotation"]})

    def test_scene_specific_animation_paths_require_verified_bindings(self):
        from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs,bind_scene_expression_jobs
        contract=build_frame_scene_contract(["A"],[Scene(Shot("one",.5),("A",)),Scene(Shot("two",.5),("A",))])
        cid=contract["characters"][0]["id"];s1,s2=[s["id"] for s in contract["scenes"]]
        jobs=scene_render_jobs(contract,max_frames_per_job=12);asset="a"*64
        timing={"schema_version":1,"clips":[{"start_seconds":0.,"end_seconds":1.}],"unique_time_accessors":1,"time_keys_checked":2,"clip_channel_paths":[["rotation","weights"]]}
        bindings={s2:{cid:{"asset_key":asset,"continue_previous":True}},s1:{cid:{"asset_key":asset,"animation_offset_frames":0}}}
        def bind(policy,authored=bindings):
            return bind_scene_expression_jobs(contract,jobs,{cid:{}},{},animation_bindings=authored,animation_asset_timing={asset:timing},required_scene_animation_paths=policy)
        self.assertEqual(len(bind({s1:{cid:["rotation"]},s2:{cid:["weights"]}})["animation_jobs"]),2)
        with self.assertRaisesRegex(ValueError,"Missing required scene animation paths"):bind({s2:{cid:["translation"]}})
        with self.assertRaisesRegex(ValueError,"missing required scene animation binding"):bind({s2:{cid:["rotation"]}},{s1:bindings[s1]})
        with self.assertRaisesRegex(ValueError,"scene animation path policy"):bind({"unknown":{cid:["weights"]}})
        with self.assertRaisesRegex(ValueError,"required scene animation binding"):bind({s1:{cid:["rotation","rotation"]}})

    def test_scene_joint_policy_requires_exact_verified_joint_and_fingerprint(self):
        from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs,bind_scene_expression_jobs
        contract=build_frame_scene_contract(["A"],[Scene(Shot("one",.5),("A",)),Scene(Shot("two",.5),("A",))])
        cid=contract["characters"][0]["id"];s1,s2=[s["id"] for s in contract["scenes"]]
        jobs=scene_render_jobs(contract,max_frames_per_job=12);asset="a"*64;digest="b"*64
        timing={"schema_version":1,"clips":[{"start_seconds":0.,"end_seconds":1.}],"unique_time_accessors":1,"time_keys_checked":2,"clip_channel_paths":[["rotation"]],"clip_joint_channel_nodes":[{"rotation":[1,4]}],"clip_channel_nodes":[{"rotation":[0,1,4]}],"asset_sha256":digest}
        bindings={s2:{cid:{"asset_key":asset,"continue_previous":True}},s1:{cid:{"asset_key":asset,"animation_offset_frames":0}}}
        def bind(policy,t=timing,authored=bindings):
            return bind_scene_expression_jobs(contract,jobs,{cid:{}},{},animation_bindings=authored,animation_asset_timing={asset:t},required_scene_joint_channels=policy)
        out=bind({s1:{cid:{"rotation":[1]}},s2:{cid:{"rotation":[4]}}})
        self.assertTrue(all(row[cid]["expected_sha256"]==digest for row in out["animation_jobs"].values()))
        for bad in ({"rotation":[3]},{"translation":[1]}):
            with self.assertRaisesRegex(ValueError,"Missing required scene joint channels"):bind({s2:{cid:bad}})
        with self.assertRaisesRegex(ValueError,"fingerprint"):bind({s1:{cid:{"rotation":[1]}}},{k:v for k,v in timing.items() if k!="asset_sha256"})
        with self.assertRaisesRegex(ValueError,"Invalid verified joint channels"):bind({s1:{cid:{"rotation":[1]}}},{**timing,"clip_joint_channel_nodes":[{"rotation":[True]}]})
        with self.assertRaisesRegex(ValueError,"joint channel subset"):bind({s1:{cid:{"rotation":[1]}}},{**timing,"clip_channel_nodes":[{"rotation":[0,1]}]})
        with self.assertRaisesRegex(ValueError,"joint channel binding"):bind({s1:{cid:{"rotation":[1,1]}}})
        with self.assertRaisesRegex(ValueError,"joint channel binding"):bind({s2:{cid:{"rotation":[1]}}},authored={s1:bindings[s1]})

    def test_skin_specific_joint_policy_rejects_correct_joint_on_wrong_skin(self):
        from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs,bind_scene_expression_jobs
        contract=build_frame_scene_contract(["A"],[Scene(Shot("one",.5),("A",)),Scene(Shot("two",.5),("A",))])
        cid=contract["characters"][0]["id"];s1,s2=[s["id"] for s in contract["scenes"]];jobs=scene_render_jobs(contract,max_frames_per_job=12)
        asset="a"*64;digest="b"*64
        skin0={"skin_index":0,"channels":{"rotation":[1]}};skin1={"skin_index":1,"channels":{"rotation":[4]}}
        timing={"schema_version":1,"clips":[{"start_seconds":0.,"end_seconds":1.}],"unique_time_accessors":1,"time_keys_checked":2,"clip_channel_paths":[["rotation"]],"clip_joint_channel_nodes":[{"rotation":[1,4]}],"clip_channel_nodes":[{"rotation":[0,1,4]}],"clip_skin_joint_channel_nodes":[[skin0,skin1]],"asset_sha256":digest}
        bindings={s1:{cid:{"asset_key":asset,"animation_offset_frames":0}},s2:{cid:{"asset_key":asset,"continue_previous":True}}}
        def bind(policy,t=timing):
            return bind_scene_expression_jobs(contract,jobs,{cid:{}},{},animation_bindings=bindings,animation_asset_timing={asset:t},required_scene_skin_joint_channels=policy)
        self.assertEqual(len(bind({s1:{cid:[skin0]},s2:{cid:[skin1]}})["animation_jobs"]),2)
        with self.assertRaisesRegex(ValueError,"Missing required scene skin joint channels"):bind({s2:{cid:[{"skin_index":0,"channels":{"rotation":[4]}}]}})
        with self.assertRaisesRegex(ValueError,"skin joint channel binding"):bind({s1:{cid:[skin0,skin0]}})
        with self.assertRaisesRegex(ValueError,"skin joint channel coverage"):bind({s1:{cid:[skin0]}},{**timing,"clip_skin_joint_channel_nodes":[[skin0]]})
        with self.assertRaisesRegex(ValueError,"fingerprint"):bind({s1:{cid:[skin0]}},{k:v for k,v in timing.items() if k!="asset_sha256"})

    def test_skin_mesh_policy_rejects_mesh_from_other_rig(self):
        from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs,bind_scene_expression_jobs
        contract=build_frame_scene_contract(["A"],[Scene(Shot("one",.5),("A",))])
        cid=contract["characters"][0]["id"];sid=contract["scenes"][0]["id"];jobs=scene_render_jobs(contract,max_frames_per_job=12)
        asset="a"*64;digest="b"*64
        skin0={"skin_index":0,"channels":{"rotation":[1]}};skin1={"skin_index":1,"channels":{"rotation":[4]}}
        timing={"schema_version":1,"clips":[{"start_seconds":0.,"end_seconds":1.}],"unique_time_accessors":1,"time_keys_checked":2,"clip_channel_paths":[["rotation"]],"clip_joint_channel_nodes":[{"rotation":[1,4]}],"clip_channel_nodes":[{"rotation":[1,4]}],"clip_skin_joint_channel_nodes":[[skin0,skin1]],"verified_skin_mesh_nodes":[{"skin_index":0,"mesh_node_ids":[0,2]},{"skin_index":1,"mesh_node_ids":[3]}],"asset_sha256":digest}
        bindings={sid:{cid:{"asset_key":asset,"animation_offset_frames":0}}}
        def bind(meshes,t=timing):
            return bind_scene_expression_jobs(contract,jobs,{cid:{}},{},animation_bindings=bindings,animation_asset_timing={asset:t},required_scene_skin_joint_channels={sid:{cid:[{**skin0,"mesh_node_ids":meshes}]}})
        self.assertEqual(len(bind([0,2])["animation_jobs"]),1)
        with self.assertRaisesRegex(ValueError,"Missing required scene skin mesh nodes"):bind([3])
        with self.assertRaisesRegex(ValueError,"Missing required scene skin mesh nodes"):bind([0],{k:v for k,v in timing.items() if k!="verified_skin_mesh_nodes"})
        with self.assertRaisesRegex(ValueError,"Invalid verified skin mesh coverage"):bind([0],{**timing,"verified_skin_mesh_nodes":[{"skin_index":0,"mesh_node_ids":[0]},{"skin_index":1,"mesh_node_ids":[0]}]})
        with self.assertRaisesRegex(ValueError,"skin joint channel binding"):bind([True])

    def test_authored_action_windows_compile_for_quality_with_scene_local_offsets(self):
        from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs,plan_scene_action_motion_limits
        contract=build_frame_scene_contract(["A"],[Scene(Shot("one",.5),("A",)),Scene(Shot("two",.5),("A",))])
        a,b=[s["id"] for s in contract["scenes"]];jobs=scene_render_jobs(contract,max_frames_per_job=6)
        authored={a:[{"start_frame":1,"end_frame_exclusive":5,"min_active_pairs":2}],b:[{"start_frame":0,"end_frame_exclusive":4,"max_active_pairs":0}]}
        out=plan_scene_action_motion_limits(jobs,authored,static_thresholds={b:.002})
        self.assertEqual(out["scene_review"]["frames"],24)
        self.assertEqual(out["scene_motion_limits"][a]["action_windows"],[{"start_frame":1,"end_frame_exclusive":5,"min_active_pairs":2,"max_active_pairs":3}])
        self.assertEqual(out["scene_motion_limits"][b]["static_threshold"],.002)
        self.assertNotIn("max_active_pairs",authored[a][0])
        for bad in ([{"start_frame":0,"end_frame_exclusive":13,"min_active_pairs":1}],authored[a]*2,[{"start_frame":0,"end_frame_exclusive":3,"min_active_pairs":3}]):
            with self.assertRaisesRegex(ValueError,"authored action"):plan_scene_action_motion_limits(jobs,{a:bad})


    def test_authored_static_run_limits_compile_across_split_jobs(self):
        from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs,plan_scene_action_motion_limits
        contract=build_frame_scene_contract(["A"],[Scene(Shot("one",1),("A",))])
        sid=contract["scenes"][0]["id"];jobs=scene_render_jobs(contract,max_frames_per_job=6)
        authored={sid:[{"start_frame":3,"end_frame_exclusive":13,"max_static_run":2}]}
        out=plan_scene_action_motion_limits(jobs,authored)
        self.assertEqual(out["scene_motion_limits"][sid]["action_windows"],[{"start_frame":3,"end_frame_exclusive":13,"min_active_pairs":0,"max_active_pairs":9,"max_static_run":2}])
        self.assertEqual(len(jobs),4)
        for bad in (-1,True,10):
            with self.assertRaisesRegex(ValueError,"static run limit"):
                plan_scene_action_motion_limits(jobs,{sid:[{**authored[sid][0],"max_static_run":bad}]})

    def test_action_repair_selects_original_jobs_once_and_clips_context(self):
        from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs,plan_scene_action_repair_jobs
        contract=build_frame_scene_contract(["A"],[Scene(Shot("one",1),("A",)),Scene(Shot("two",.5),("A",))])
        a,b=[s["id"] for s in contract["scenes"]];jobs=scene_render_jobs(contract,max_frames_per_job=6)
        repair=[{"scene_id":a,"start_frame":10,"end_frame_exclusive":13,"causes":["static_run"]},
                {"scene_id":a,"start_frame":12,"end_frame_exclusive":14,"causes":["insufficient_motion"]}]
        plan=plan_scene_action_repair_jobs(jobs,repair,context_frames=1)
        self.assertEqual(plan["selected_job_ids"],[j["id"] for j in jobs[1:3]])
        self.assertEqual((plan["selected_frames"],plan["unselected_frames"]),(12,24))
        edge=plan_scene_action_repair_jobs(jobs,[{"scene_id":b,"start_frame":24,"end_frame_exclusive":26,"causes":["excess_motion"]}],context_frames=4)
        self.assertEqual(edge["selected_job_ids"],[jobs[4]["id"]])
        self.assertEqual(plan_scene_action_repair_jobs(jobs,[])["selected_frames"],0)
        with self.assertRaisesRegex(ValueError,"repair window range"):plan_scene_action_repair_jobs(jobs,[{**repair[0],"end_frame_exclusive":25}])
        with self.assertRaisesRegex(ValueError,"repair job IDs"):plan_scene_action_repair_jobs([{**j,"id":"duplicate"} for j in jobs],repair)

    def test_selective_repair_executes_only_failed_job_and_preserves_order(self):
        import tempfile,hashlib
        from pathlib import Path
        from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs,execute_scene_action_repair_jobs
        contract=build_frame_scene_contract(["A"],[Scene(Shot("one",.75),("A",))])
        sid=contract["scenes"][0]["id"];jobs=scene_render_jobs(contract,max_frames_per_job=6)
        repair=[{"scene_id":sid,"start_frame":6,"end_frame_exclusive":12,"causes":["static_run"]}]
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);events=[]
            def rec(path):return {"path":str(path),"fingerprint":{"schema_version":1,"bytes":path.stat().st_size,"sha256":hashlib.sha256(path.read_bytes()).hexdigest()}}
            artifacts={}
            for i,row in enumerate(jobs):
                p=root/f"old{i}";p.write_bytes(f"old{i}".encode());artifacts[row["id"]]=rec(p)
            def render(job):
                events.append(("render",job["id"]))
                p=root/"new";p.write_bytes(b"repaired");return rec(p)
            def snap(jid,value):
                events.append(("snapshot",jid))
                data=Path(value["path"]).read_bytes()
                if hashlib.sha256(data).hexdigest()!=value["fingerprint"]["sha256"]:raise ValueError("changed")
                p=root/(jid+".copy");p.write_bytes(data);return p
            out=execute_scene_action_repair_jobs(jobs,repair,artifacts,render_job=render,snapshot_job=snap)
            self.assertEqual((out["rendered_jobs"],out["reused_jobs"]),(1,2))
            self.assertEqual([Path(r["path"]).read_bytes() for r in out["clips"]],[b"old0",b"repaired",b"old2"])
            self.assertEqual(events[:2],[("snapshot",jobs[0]["id"]),("snapshot",jobs[2]["id"])])
            self.assertEqual([x for x in events if x[0]=="render"],[("render",jobs[1]["id"])])
            self.assertEqual((root/"old1").read_bytes(),b"old1")
            (root/"old0").write_bytes(b"changed")
            events.clear()
            with self.assertRaisesRegex(ValueError,"changed"):execute_scene_action_repair_jobs(jobs,repair,artifacts,render_job=render,snapshot_job=snap)
            self.assertFalse(any(e[0]=="render" for e in events))

    def test_bounded_action_retries_and_stop_conditions(self):
        import tempfile,hashlib
        from pathlib import Path
        from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs,run_bounded_scene_action_repairs
        contract=build_frame_scene_contract(["A"],[Scene(Shot("one",.25),("A",)),Scene(Shot("two",.5),("A",))])
        sid=contract["scenes"][1]["id"];jobs=scene_render_jobs(contract,max_frames_per_job=6)
        window={"scene_id":sid,"start_frame":6,"end_frame_exclusive":12,"causes":["static_run"]}
        fail={"passed":False,"reasons":[f"scene_action_window:{sid}:6"],"action_repair_windows":[window]}
        passed={"passed":True,"reasons":[],"action_repair_windows":[]}
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);events=[]
            def rec(p):return {"path":str(p),"fingerprint":{"schema_version":1,"bytes":p.stat().st_size,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()}}
            artifacts={}
            for i,j in enumerate(jobs):
                p=root/f"old{i}";p.write_bytes(f"old{i}".encode());artifacts[j["id"]]=rec(p)
            def render(job,attempt):
                events.append(("render",attempt,job["id"]));p=root/f"new{attempt}";p.write_bytes(f"new{attempt}".encode());return rec(p)
            def snapshot(jid,value,attempt):
                p=root/(jid+str(attempt)+".copy");p.write_bytes(Path(value["path"]).read_bytes());self.assertEqual(rec(p)["fingerprint"],value["fingerprint"]);events.append(("snap",attempt,jid));return p
            def assemble(clips,attempt):
                events.append(("assemble",attempt));self.assertEqual([Path(r["path"]).read_bytes() for r in clips],[b"old0",f"new{attempt}".encode(),b"old2"])
                return {"published":attempt==2,"delivery":passed if attempt==2 else fail}
            def run(report=fail,**kwargs):
                return run_bounded_scene_action_repairs(jobs,report,artifacts,render_job=kwargs.pop("render_job",render),snapshot_job=snapshot,assemble_attempt=assemble,**kwargs)
            out=run(max_rendered_frames=12)
            self.assertEqual((out["status"],out["rendered_frames"],out["published"]),("passed",12,True))
            self.assertEqual(len(out["attempts"]),2)
            self.assertEqual(events[:2],[("snap",1,jobs[0]["id"]),("snap",1,jobs[2]["id"])])
            self.assertEqual((root/"old1").read_bytes(),b"old1")
            events.clear();self.assertEqual(run(max_rendered_frames=5)["status"],"frame_budget");self.assertEqual(events,[])
            self.assertEqual(run({**fail,"reasons":fail["reasons"]+["audio_missing"]})["status"],"non_action_failure");self.assertEqual(events,[])
            self.assertEqual(run(passed)["status"],"already_passed")
            self.assertEqual(run(max_attempts=1)["status"],"attempt_limit")
            events.clear()
            def unchanged(job,attempt):
                p=root/"same";p.write_bytes(b"old1");return rec(p)
            self.assertEqual(run(render_job=unchanged)["status"],"no_progress")
            self.assertFalse(any(e[0]=="assemble" for e in events))
            events.clear()
            def cycle(job,attempt):
                p=root/f"cycle{attempt}";p.write_bytes(b"new1" if attempt==1 else b"old1");return rec(p)
            out=run_bounded_scene_action_repairs(jobs,fail,artifacts,render_job=cycle,snapshot_job=snapshot,assemble_attempt=assemble,max_attempts=3,max_rendered_frames=18)
            self.assertEqual((out["status"],out["rendered_frames"],out["published"]),("no_progress",12,False))
            self.assertEqual(out["attempts"][-1]["reason"],"repeated_artifact_state")
            self.assertEqual(sum(e[0]=="assemble" for e in events),1)

    def test_fact_clear_deltas_are_exported_and_replayable(self):
        from video_engine.story_scene_contract import build_frame_scene_contract
        scenes=[Scene(Shot("transfer",1),("Mira",),requires=(("key","held"),),clears=("key",)),
                Scene(Shot("find",1),("Mira",),updates=(("key","found"),))]
        c=build_frame_scene_contract(["Mira"],scenes,iter([("key","held"),("place","station")]),fps=24,include_fact_trace=True)
        restored=json.loads(json.dumps(c))
        state=dict(restored["initial_facts"])
        self.assertEqual(restored["scenes"][0]["clears"],["key"])
        for row in restored["scenes"]:
            self.assertTrue(all(state[k]==v for k,v in row["requires"].items()))
            for key in row.get("clears",[]):del state[key]
            state.update(row["updates"])
        self.assertEqual(state,restored["final_facts"])
        self.assertEqual(restored["scenes"][1]["start_frame"],24)
        legacy=build_scene_contract(["Mira"],[Scene(Shot("a",1),("Mira",))])
        self.assertNotIn("initial_facts",legacy)
        self.assertNotIn("clears",legacy["scenes"][0])
        with self.assertRaisesRegex(ValueError,"fact trace"):build_scene_contract(["Mira"],scenes,include_fact_trace=1)

    def test_selected_fact_trace_snapshots_validate_hidden_scenes(self):
        from video_engine.story_scene_contract import replay_scene_fact_trace
        scenes=[Scene(Shot("leave",1),("Mira",),requires=(("key","held"),),clears=("key",)),
                Scene(Shot("find",1),("Mira",),updates=(("key","found"),)),
                Scene(Shot("return",1),("Mira",),requires=(("key","found"),),updates=(("place","home"),))]
        c=build_scene_contract(["Mira"],scenes,[("key","held"),("place","station")],include_fact_trace=True)
        target=c["scenes"][1]["id"]
        r=replay_scene_fact_trace(c,scene_ids=[target],fact_keys=["key"])
        self.assertEqual(r["scenes"],[{"scene_id":target,"before":{},"after":{"key":"found"}}])
        self.assertEqual((r["scenes_checked"],r["snapshot_entries"]),(3,1))
        all_states=replay_scene_fact_trace(c)
        self.assertGreater(all_states["snapshot_entries"],r["snapshot_entries"])
        broken=json.loads(json.dumps(c));broken["scenes"][0]["requires"]["key"]="missing"
        with self.assertRaisesRegex(ValueError,"continuity mismatch"):
            replay_scene_fact_trace(broken,scene_ids=[target],fact_keys=["key"])
        broken=json.loads(json.dumps(c));broken["final_facts"]["key"]="fake"
        with self.assertRaisesRegex(ValueError,"final state mismatch"):replay_scene_fact_trace(broken,scene_ids=[target])
        with self.assertRaisesRegex(ValueError,"snapshot budget"):replay_scene_fact_trace(c,max_snapshot_entries=1)
        with self.assertRaisesRegex(ValueError,"Unknown fact trace scene"):replay_scene_fact_trace(c,scene_ids=["unknown"])

    def test_localized_static_repair_preserves_source_reason_and_reuses_jobs(self):
        import tempfile,hashlib
        from pathlib import Path
        from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs,run_bounded_scene_action_repairs,select_localized_action_repair_windows
        contract=build_frame_scene_contract(["A"],[Scene(Shot("action",.5),("A",))])
        sid=contract["scenes"][0]["id"];jobs=scene_render_jobs(contract,max_frames_per_job=4)
        win={"scene_id":sid,"start_frame":0,"end_frame_exclusive":12,"causes":["static_run"]}
        spans=[[4,7]]
        evidence={"start_frame":0,"end_frame_exclusive":12,"pairs":11,"active_pairs":9,"min_active_pairs":0,"max_active_pairs":11,"max_static_run_limit":1,"max_static_run":2,"static_repair_spans":spans,"static_repair_span_count":1,"static_repair_spans_truncated":False}
        fail={"passed":False,"reasons":[f"scene_action_window:{sid}:0"],"action_repair_windows":[win],"localized_action_repair_windows":[{"scene_id":sid,"source_start_frame":0,"source_end_frame_exclusive":12,"spans":spans}],"inspection":{"scene_motion":[{"scene_id":sid,"action_windows":[evidence]}]}}
        self.assertEqual(select_localized_action_repair_windows(fail),[{**win,"start_frame":4,"end_frame_exclusive":7}])
        bad=json.loads(json.dumps(fail));bad["inspection"]["scene_motion"][0]["action_windows"][0]["static_repair_spans_truncated"]=True
        self.assertEqual(select_localized_action_repair_windows(bad),[win])
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);calls=[]
            def record(p):return {"path":str(p),"fingerprint":{"schema_version":1,"bytes":p.stat().st_size,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()}}
            artifacts={}
            for i,j in enumerate(jobs):
                p=root/f"old{i}";p.write_bytes(f"old{i}".encode());artifacts[j["id"]]=record(p)
            def render(job,attempt):
                calls.append(job["id"]);p=root/"new";p.write_bytes(b"new");return record(p)
            def snapshot(jid,value,attempt):
                p=root/(jid+".copy");p.write_bytes(Path(value["path"]).read_bytes());return p
            def assemble(clips,attempt):
                self.assertEqual([Path(r["path"]).read_bytes() for r in clips],[b"old0",b"new",b"old2"])
                return {"published":True,"delivery":{"passed":True,"reasons":[],"action_repair_windows":[]}}
            opts=dict(render_job=render,snapshot_job=snapshot,assemble_attempt=assemble,max_rendered_frames=4)
            self.assertEqual(run_bounded_scene_action_repairs(jobs,fail,artifacts,**opts)["status"],"frame_budget")
            r=run_bounded_scene_action_repairs(jobs,fail,artifacts,use_localized_static_repairs=True,**opts)
            self.assertEqual((r["status"],r["rendered_frames"],calls),("passed",4,[jobs[1]["id"]]))

    def test_localize_static_plus_motion_deficit_only_when_candidate_pairs_suffice(self):
        from video_engine.story_scene_contract import select_localized_action_repair_windows
        spans=[[4,8]]
        source={"scene_id":"a","start_frame":0,"end_frame_exclusive":12,"causes":["insufficient_motion","static_run"]}
        evidence={"start_frame":0,"end_frame_exclusive":12,"pairs":11,"active_pairs":7,"min_active_pairs":9,"max_active_pairs":11,
                  "max_static_run_limit":1,"max_static_run":3,"static_repair_spans":spans,"static_repair_span_count":1,"static_repair_spans_truncated":False}
        report={"action_repair_windows":[source],"localized_action_repair_windows":[{"scene_id":"a","source_start_frame":0,"source_end_frame_exclusive":12,"spans":spans}],
                "inspection":{"scene_motion":[{"scene_id":"a","action_windows":[evidence]}]}}
        self.assertEqual(select_localized_action_repair_windows(report),[{**source,"start_frame":4,"end_frame_exclusive":8}])
        evidence["min_active_pairs"]=11
        self.assertEqual(select_localized_action_repair_windows(report),[source])
        evidence["min_active_pairs"]=9;source["causes"]=["static_run"]
        self.assertEqual(select_localized_action_repair_windows(report),[source])

    def test_balanced_jobs_lower_peak_work_and_preserve_scene_timeline(self):
        from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs
        contract=build_frame_scene_contract(["A"],[Scene(Shot("first",25/24,camera="orbit"),("A",)),Scene(Shot("second",48/24),("A",))])
        legacy=scene_render_jobs(contract,max_frames_per_job=24,min_frames_per_job=2,continuous_orbit=True)
        balanced=scene_render_jobs(contract,max_frames_per_job=24,min_frames_per_job=2,continuous_orbit=True,balance_job_frames=True)
        self.assertEqual([j["frames"] for j in legacy],[23,2,24,24])
        self.assertEqual([j["frames"] for j in balanced],[13,12,24,24])
        self.assertEqual(len(legacy),len(balanced))
        self.assertEqual(sum(j["frames"] for j in balanced),73)
        self.assertEqual([j["orbit_frame_offset"] for j in balanced[:2]],[0,13])
        self.assertEqual([(j["start_frame"],j["end_frame_exclusive"]) for j in balanced],[(0,13),(13,25),(25,49),(49,73)])
        self.assertEqual(legacy[2:],balanced[2:])
        with self.assertRaisesRegex(ValueError,"balanced"):
            scene_render_jobs(contract,balance_job_frames=1)

    def test_long_render_jobs_preserve_scene_audio_review(self):
        from video_engine.story_scene_contract import summarize_scene_job_timeline,scene_review_windows,plan_scene_audio_cues,scene_audio_windows
        jobs=lambda intervals:[dict(scene_id=s,start_frame=a,end_frame_exclusive=b,frames=b-a,fps=24) for s,a,b in intervals]
        long=jobs([("a",0,48),("b",48,72)])
        split=jobs([("a",0,24),("a",24,48),("b",48,72)])
        opts=dict(max_job_frames=48)
        with self.assertRaisesRegex(ValueError,"timeline job bounds"):scene_review_windows(long)
        self.assertEqual(scene_review_windows(long,**opts),scene_review_windows(split))
        cues=[{"id":"cue","start_frame":20,"end_frame_exclusive":52}]
        plan=plan_scene_audio_cues(long,cues,**opts)
        self.assertEqual(plan,plan_scene_audio_cues(split,cues))
        self.assertEqual(scene_audio_windows(long,plan,**opts),scene_audio_windows(split,plan))
        self.assertEqual(summarize_scene_job_timeline(long,**opts)["scene_cut_boundaries"],[48])
        for bad in (True,1,97):
            with self.assertRaisesRegex(ValueError,"timeline budget"):scene_review_windows(long,max_job_frames=bad)
        print("Jobs: 3 -> 2, identical scene and audio sample windows")

    def test_long_repair_job_budget_and_exact_reuse(self):
        import tempfile,hashlib
        from pathlib import Path
        from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs,plan_scene_action_motion_limits,run_bounded_scene_action_repairs
        contract=build_frame_scene_contract(["A"],[Scene(Shot("action",3),("A",))])
        sid=contract["scenes"][0]["id"];jobs=scene_render_jobs(contract,max_frames_per_job=48)
        self.assertEqual([j["frames"] for j in jobs],[48,24])
        authored={sid:[{"start_frame":0,"end_frame_exclusive":72,"min_active_pairs":10}]}
        with self.assertRaisesRegex(ValueError,"timeline job bounds"):plan_scene_action_motion_limits(jobs,authored)
        self.assertEqual(plan_scene_action_motion_limits(jobs,authored,max_job_frames=48),plan_scene_action_motion_limits(scene_render_jobs(contract,max_frames_per_job=24),authored))
        window={"scene_id":sid,"start_frame":2,"end_frame_exclusive":6,"causes":["static_run"]}
        fail={"passed":False,"reasons":[f"scene_action_window:{sid}:2"],"action_repair_windows":[window]}
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);calls=[]
            def record(p):return {"path":str(p),"fingerprint":{"schema_version":1,"bytes":p.stat().st_size,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()}}
            artifacts={}
            for i,j in enumerate(jobs):
                p=root/f"old{i}";p.write_bytes(f"old{i}".encode());artifacts[j["id"]]=record(p)
            def render(job,attempt):
                calls.append(job["id"]);p=root/"new";p.write_bytes(b"new");return record(p)
            def snapshot(jid,value,attempt):
                p=root/(jid+".copy");p.write_bytes(Path(value["path"]).read_bytes());return p
            def assemble(clips,attempt):
                self.assertEqual([r["frames"] for r in clips],[48,24])
                self.assertEqual([Path(r["path"]).read_bytes() for r in clips],[b"new",b"old1"])
                return {"published":True,"delivery":{"passed":True,"reasons":[],"action_repair_windows":[]}}
            opts=dict(render_job=render,snapshot_job=snapshot,assemble_attempt=assemble,max_job_frames=48)
            self.assertEqual(run_bounded_scene_action_repairs(jobs,fail,artifacts,max_rendered_frames=47,**opts)["status"],"frame_budget")
            self.assertEqual(calls,[])
            r=run_bounded_scene_action_repairs(jobs,fail,artifacts,max_rendered_frames=48,**opts)
            self.assertEqual((r["status"],r["rendered_frames"],r["attempts"][0]["reused_jobs"]),("passed",48,1))
            self.assertEqual(calls,[jobs[0]["id"]])
            self.assertEqual(Path(artifacts[jobs[0]["id"]]["path"]).read_bytes(),b"old0")

    def test_local_glb_design_request_and_offline_identity(self):
        from video_engine.story_scene_contract import build_character_generation_requests
        contract=build_scene_contract(["A"],[Scene(Shot("one",1),("A",)),Scene(Shot("two",1),("A",))])
        cid=contract["characters"][0]["id"];fp={"schema_version":1,"bytes":123,"sha256":"a"*64}
        design={cid:{"prompt":"Original armor","model_id":"kimho-local-glb","dimension":"3d","views":["front","back"]}}
        local={"fingerprint":fp,"view_profile":"cpu96_s1_v1","asset_path":"assets/armor.glb"}
        online=build_character_generation_requests(contract,design,local_glb_assets={cid:local})
        offline=build_character_generation_requests(contract,design,local_glb_assets={cid:{k:v for k,v in local.items() if k!="asset_path"}})
        self.assertEqual(online[cid]["seed"],offline[cid]["seed"])
        self.assertEqual(online[cid]["local_glb"]["fingerprint"],fp)
        self.assertIsNot(online[cid]["local_glb"]["fingerprint"],fp)
        self.assertEqual({k:v for k,v in online[cid]["local_glb"].items() if k!="asset_path"},offline[cid]["local_glb"])
        for invalid in ({**local,"view_profile":""},{**local,"asset_path":"file.png"},{**local,"fingerprint":{**fp,"bytes":True}}):
            with self.assertRaisesRegex(ValueError,"local GLB"):build_character_generation_requests(contract,design,local_glb_assets={cid:invalid})
        with self.assertRaisesRegex(ValueError,"local GLB design backend"):build_character_generation_requests(contract,design)
        with self.assertRaisesRegex(ValueError,"local GLB design backend"):build_character_generation_requests(contract,design,local_glb_assets={cid:local},reference_paths={cid:"ref.png"})

    def test_structured_procedural_3d_preview_profile_is_canonical(self):
        from video_engine.story_scene_contract import build_character_generation_requests
        contract=build_scene_contract(["A"],[Scene(Shot("one",1),("A",))]);cid=contract["characters"][0]["id"]
        base={"prompt":"Original explorer","model_id":"kimho-procedural-3d","dimension":"3d"}
        def request(**design):return build_character_generation_requests(contract,{cid:{**base,**design}})[cid]
        profile={"resolution":[128,160],"samples":2,"lighting":"soft","denoise":True,"transparent":True}
        result=request(preview_profile=profile)
        self.assertEqual(result["model_version"],"1:cpu-preview-v2:128x160:s2:soft:d1:a1")
        self.assertEqual(result,request(preview_profile=dict(reversed(list(profile.items())))))
        self.assertEqual(result,request(model_version=result["model_version"]))
        self.assertEqual(request()["model_version"],"1")
        self.assertEqual(request(preview_profile={})["model_version"],"1:cpu-preview-v2:192x192:s4:studio:d1")
        for bad in ({"resolution":[127,128]},{"samples":True},{"transparent":1},{"lighting":"bad"},{"unused":1}):
            with self.assertRaisesRegex(ValueError,"preview profile"):request(preview_profile=bad)
        for bad in ({"model_version":"1"},{"model_id":"other"},{"dimension":"2d"}):
            with self.assertRaisesRegex(ValueError,"profile binding"):request(preview_profile=profile,**bad)
        with self.assertRaisesRegex(ValueError,"profile binding"):
            build_character_generation_requests(contract,{cid:{**base,"preview_profile":profile}},reference_paths={cid:"ref.png"})
