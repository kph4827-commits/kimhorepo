import unittest
from video_engine.storyboard import Shot, shot_at
from video_engine.story_continuity import Scene, Dialogue, compile_story

class StoryContinuityTests(unittest.TestCase):
    def test_compile_and_timeline(self):
        scenes=[
            Scene(Shot("arrival",2),("Mira",),requires=(("gate","shut"),),
                  updates=(("gate","open"),),dialogue=(Dialogue("Mira","We are here."),)),
            Scene(Shot("departure",3,"tracking"),("Mira","Ren"),requires=(("gate","open"),))]
        r=compile_story(["Mira","Ren"],scenes,[("gate","shut")])
        self.assertEqual(r.duration,5)
        self.assertEqual(r.final_facts["gate"],"open")
        self.assertEqual(shot_at(r.shots,2.5),(scenes[1].shot,.5))
    def test_invalid_cast_dialogue_and_duplicates(self):
        for scenes in [
            [Scene(Shot("a",1),("Unknown",))],
            [Scene(Shot("a",1),("Mira",),dialogue=(Dialogue("Ren","Hi"),))],
            [Scene(Shot("a",1),()),Scene(Shot("a",1),())],
            [Scene(Shot("a",1),(),updates=(("x","a"),("x","b")))],
        ]:
            with self.subTest(scenes=scenes),self.assertRaises(ValueError):
                compile_story(["Mira","Ren"],scenes)
    def test_missing_fact(self):
        with self.assertRaisesRegex(ValueError,"Continuity mismatch"):
            compile_story(["Mira"],[Scene(Shot("a",1),(),requires=(("gate","open"),))])

    def test_explicit_fact_clear_and_reintroduce(self):
        scene=Scene(Shot("handoff",1),("Mira",),requires=(("key","held"),),clears=("key",))
        r=compile_story(["Mira"],[scene],(("key","held"),))
        self.assertNotIn("key",r.final_facts)
        with self.assertRaisesRegex(ValueError,"Continuity mismatch"):
            compile_story(["Mira"],[scene,Scene(Shot("later",1),(),requires=(("key","held"),))],(("key","held"),))
        r=compile_story(["Mira"],[scene,Scene(Shot("find",1),(),updates=(("key","found"),))],(("key","held"),))
        self.assertEqual(r.final_facts["key"],"found")

    def test_invalid_fact_clear(self):
        for clears,updates in [(("missing",),()),(("key","key"),()),(("key",),(("key","new"),)),((" ",),())]:
            with self.subTest(clears=clears,updates=updates), self.assertRaises(ValueError):
                compile_story(["Mira"],[Scene(Shot("a",1),(),clears=clears,updates=updates)],(("key","held"),))

    def test_resource_budgets_limit_generator_consumption(self):
        from video_engine.story_scene_contract import build_scene_contract
        def counted(limit, factory, consumed):
            for i in range(limit + 2):
                consumed.append(i)
                yield factory(i)
            self.fail("unbounded iterable consumed beyond validation limit")
        for limit, factory, invoke in (
            (128, lambda i: str(i), lambda it: compile_story(it, [Scene(Shot("s",1),())])),
            (512, lambda i: Scene(Shot(str(i),1),()), lambda it: build_scene_contract(["Mira"],it)),
            (4096, lambda i: (str(i),"v"), lambda it: build_scene_contract(["Mira"],[Scene(Shot("s",1),())],it,include_fact_trace=True)),
        ):
            with self.subTest(limit=limit):
                consumed=[]
                with self.assertRaisesRegex(ValueError,"budget"):
                    invoke(counted(limit,factory,consumed))
                self.assertEqual(len(consumed),limit+1)

    def test_scene_fields_are_bounded_and_replayable(self):
        from video_engine.story_scene_contract import build_scene_contract
        for scene in (
            Scene(Shot("s",1),(),updates=iter((("x","y"),))),
            Scene(Shot("s",1),("Mira",),dialogue=(Dialogue("Mira","hi") for _ in range(1))),
            Scene(Shot("s",1),("Mira",),dialogue=(Dialogue("Mira","x"*8193),)),
            Scene(Shot("s",1),("Mira",),dialogue=(Dialogue("Mira","x"),)*129),
            Scene(Shot("s",1),(),updates=(("x", "y"*4097),)),
            Scene(Shot("s\0",1),()),
            Scene(Shot("s",1),("Mira",),dialogue=(Dialogue("Mira","\ud800"),)),
        ):
            with self.subTest(scene=type(scene.updates).__name__),self.assertRaises(ValueError):
                build_scene_contract(["Mira"],[scene])

    def test_aggregate_budget_and_duration(self):
        from video_engine.story_scene_contract import build_frame_scene_contract
        scenes=[Scene(Shot(str(i),1),("Mira",),dialogue=(Dialogue("Mira","x"*8192),)*128) for i in range(3)]
        with self.assertRaisesRegex(ValueError,"text budget"):
            compile_story(["Mira"], scenes)
        facts=tuple((str(i),"x") for i in range(4096))
        with self.assertRaisesRegex(ValueError,"state budget"):
            compile_story(["Mira"],[Scene(Shot("s",1),(),updates=(("new","x"),))],facts)
        with self.assertRaisesRegex(ValueError,"cumulative"):
            compile_story(["Mira"],[Scene(Shot("a",1e308),()),Scene(Shot("b",1e308),())])
        with self.assertRaisesRegex(ValueError,"numeric bounds"):
            build_frame_scene_contract(["Mira"],[Scene(Shot("a",1e308),())])

    def test_generator_input_preserves_unicode_dialogue_and_fact_trace(self):
        from video_engine.story_scene_contract import build_scene_contract,replay_scene_fact_trace
        scene=Scene(Shot("첫 장면",2),("미라",),updates=(("장소","성"),),dialogue=(Dialogue("미라","음향 지시: 조용히",.2,1),))
        direct=build_scene_contract(["미라"],[scene],[("장소","숲")],include_fact_trace=True)
        self.assertEqual(direct,build_scene_contract(iter(["미라"]),iter([scene]),iter([("장소","숲")]),include_fact_trace=True))
        trace=replay_scene_fact_trace(direct)
        self.assertEqual(trace["scenes"][0]["before"],{"장소":"숲"})
        self.assertEqual(trace["scenes"][0]["after"],{"장소":"성"})
        direct["final_facts"]["장소"]="x"*4097
        with self.assertRaisesRegex(ValueError,"trace mapping"):
            replay_scene_fact_trace(direct)
