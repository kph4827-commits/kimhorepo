import struct
import unittest

import test_story_asset_animation as fixtures
from video_engine.story_animation_transport import compile_compact_scene_asset_animation
from video_engine.story_gpu_motion import iter_motion_gpu_commands, iter_motion_gpu_buffers
from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
from video_engine.story_scene_contract import build_frame_scene_contract
from video_engine.story_gpu_dispatch import build_scene_gpu_dispatch
from video_engine.story_character_assets import build_scene_character_asset_plan


class StoryGpuMotionTests(unittest.TestCase):
    def setUp(self):
        self.f = fixtures.StoryAssetAnimationTests()
        self.f.setUp()
        f = self.f
        self.compact = compile_compact_scene_asset_animation(
            f.contract, f.asset_plan, f.dispatch, animation_bindings=f.bindings,
            animation_asset_timing=f.timing, design_motion_profiles=f.profiles)

    def test_reference_offsets_and_padding(self):
        cmds = list(iter_motion_gpu_commands(self.compact, self.f.dispatch, lanes=8))
        rows = list(iter_motion_gpu_buffers(self.compact, self.f.dispatch, lanes=8))
        self.assertEqual(len(cmds), 6)
        for cmd, row, offset in zip(cmds, rows, [0,12,24,36,0,12]):
            self.assertEqual(cmd["group_counts"], [2,1,1])
            self.assertEqual(cmd["active_invocations"], 12)
            self.assertEqual(cmd["output_bytes"], 48)
            self.assertEqual(struct.unpack("<12I", row["buffer"]), tuple(range(offset,offset+12)))
            self.assertEqual(row["backend"], "cpu_reference")

    def test_two_characters_frame_major(self):
        c = build_frame_scene_contract(["A","B"], [Scene(Shot("duel",1),("A","B"))], fps=24)
        ids = c["scenes"][0]["character_ids"]
        designs = {cid: {"prompt":"original hero "+str(i),"outfit":"coat",
                         "model_id":"kimho-procedural-3d","dimension":"3d"} for i,cid in enumerate(ids)}
        assets = build_scene_character_asset_plan(c, designs)
        dispatch = build_scene_gpu_dispatch(c, resolution=(4,4), max_frames_per_dispatch=12)
        key, digest = self.f.key, self.f.digest
        profiles = {aid:{key:digest} for aid in assets["assets"]}
        binding = {c["scenes"][0]["id"]:{cid:{"asset_key":key,"animation_offset_frames":i*10}
                                         for i,cid in enumerate(ids)}}
        compact = compile_compact_scene_asset_animation(c,assets,dispatch,
            animation_bindings=binding,animation_asset_timing=self.f.timing,
            design_motion_profiles=profiles)
        row = next(iter_motion_gpu_buffers(compact,dispatch))
        self.assertEqual(row["character_ids"],ids)
        self.assertEqual(struct.unpack("<24I",row["buffer"]),
                         tuple(v for i in range(12) for v in (i,i+10)))

    def test_external_exact_and_snapshot(self):
        f = self.f
        expected = list(iter_motion_gpu_buffers(self.compact, f.dispatch))
        calls = []
        def submit(cmd):
            calls.append(cmd["job_id"])
            self.compact["scene_motions"].clear()
            f.dispatch["render_plan"]["jobs"].clear()
            return expected[len(calls)-1]["buffer"]
        rows = list(iter_motion_gpu_buffers(self.compact,f.dispatch,submit=submit))
        self.assertEqual([r["buffer"] for r in rows],[r["buffer"] for r in expected])
        self.assertEqual(len(calls),6)

    def test_preflight_and_bad_backend(self):
        calls = []
        def invalid(cmd):
            calls.append(cmd)
            return b"\0"*cmd["output_bytes"]
        with self.assertRaisesRegex(ValueError,"budget exceeded"):
            list(iter_motion_gpu_buffers(self.compact,self.f.dispatch,submit=invalid,max_output_bytes=287))
        self.assertEqual(calls,[])
        with self.assertRaisesRegex(ValueError,"backend buffer"):
            list(iter_motion_gpu_buffers(self.compact,self.f.dispatch,submit=invalid))
        self.assertEqual(len(calls),1)
        with self.assertRaisesRegex(ValueError,"GPU limits"):
            list(iter_motion_gpu_commands(self.compact,self.f.dispatch,lanes=3))
