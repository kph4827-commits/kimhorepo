import unittest
from copy import deepcopy
from unittest.mock import patch

import test_story_gpu_motion as fixtures
from video_engine.story_animation_transport import (
    _dispatch_digest, expand_compact_scene_asset_animation)
from video_engine.story_gpu_motion import _commands, iter_motion_gpu_commands, iter_motion_gpu_buffers


class CompactMotionCommandTests(unittest.TestCase):
    def setUp(self):
        self.f = fixtures.StoryGpuMotionTests()
        self.f.setUp()

    def test_compact_matches_legacy_wire_and_shares_scene_tuples(self):
        c,d = self.f.compact,self.f.f.dispatch
        expanded = expand_compact_scene_asset_animation(c,d)
        commands = _commands(c,d,8,10000,65536)
        for cmd, job in zip(commands,d["render_plan"]["jobs"]):
            rows = expanded["animation_jobs"][job["id"]]
            order = tuple(k for k in d["render_plan"]["scenes"][job["scene_index"]]["character_ids"] if k in rows)
            self.assertEqual(cmd.character_ids,order)
            self.assertEqual(cmd.offsets,tuple(rows[k]["animation_offset_frames"] for k in order))
            self.assertEqual(cmd.asset_keys,tuple(rows[k]["asset_key"] for k in order))
            self.assertEqual(cmd.fingerprints,tuple(rows[k]["expected_sha256"] for k in order))
        self.assertIs(commands[0].character_ids,commands[1].character_ids)
        self.assertIs(commands[0].asset_keys,commands[1].asset_keys)
        self.assertIs(commands[0].fingerprints,commands[1].fingerprints)

    def test_no_expanded_map_needed(self):
        with patch("video_engine.story_animation_transport.expand_compact_scene_asset_animation",
                   side_effect=AssertionError("legacy materialization not allowed")), \
             patch("video_engine.story_gpu_motion.expand_compact_scene_asset_animation",
                   create=True, side_effect=AssertionError("legacy materialization not allowed")):
            rows = list(iter_motion_gpu_buffers(self.f.compact,self.f.f.dispatch))
        self.assertEqual(len(rows),6)

    def test_reject_malformed_scene_cast_before_callbacks(self):
        for cast in (None,["duplicate","duplicate"],[123],[""],[["unhashable"]]):
            with self.subTest(cast=cast):
                c,d = deepcopy((self.f.compact,self.f.f.dispatch))
                d["render_plan"]["scenes"][0]["character_ids"] = cast
                c["dispatch_sha256"] = _dispatch_digest(d["render_plan"])
                calls = []
                with self.assertRaisesRegex(ValueError,"dispatch cast"):
                    list(iter_motion_gpu_buffers(c,d,submit=lambda x:calls.append(x)))
                self.assertEqual(calls,[])

    def test_budget_validation_remains_before_native_submit(self):
        with self.assertRaisesRegex(ValueError,"job binding budget"):
            list(iter_motion_gpu_commands(self.f.compact,self.f.f.dispatch,max_job_bindings=5))
