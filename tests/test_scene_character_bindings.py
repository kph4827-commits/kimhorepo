import json
import tempfile
import unittest
from unittest.mock import patch
from video_engine import character_asset_cache as c


class SceneCharacterBindingTests(unittest.TestCase):
    def setUp(self):
        self.contract={"schema_version":1,"type":"kimho_scene_contract",
            "characters":[{"id":"character_a","name":"A"},{"id":"character_b","name":"B"}],
            "scenes":[{"id":"scene_1","character_ids":["character_a","character_b"]},
                      {"id":"scene_2","character_ids":["character_a"]}]}

    def test_two_scenes_verify_each_bundle_once_and_preserve_contract(self):
        with tempfile.TemporaryDirectory() as d:
            a=c.materialize_character_assets(d,"character_a","explorer",1,views=["front"])
            b=c.materialize_character_assets(d,"character_b","mechanic",2,views=["front"])
            before=json.dumps(self.contract)
            with patch.object(c,"verify_stage_artifact",wraps=c.verify_stage_artifact) as verify:
                r=c.bind_scene_character_assets(d,self.contract,{"character_a":a["cache_key"],"character_b":b["cache_key"]})
                self.assertEqual(verify.call_count,2)
            self.assertEqual(r["verified_characters"],2)
            self.assertEqual(r["scenes"][1]["character_ids"],["character_a"])
            self.assertEqual(r["characters"]["character_a"]["cache_key"],a["cache_key"])
            self.assertEqual(r["asset_bytes"],sum(x["manifest"]["assets"]["front.png"]["bytes"] for x in (a,b)))
            self.assertEqual(json.dumps(self.contract),before)
            self.assertNotIn(d,json.dumps(r))

    def test_reject_missing_swapped_corrupted_and_budget(self):
        with tempfile.TemporaryDirectory() as d:
            a=c.materialize_character_assets(d,"character_a","explorer",1,views=["front"])
            b=c.materialize_character_assets(d,"character_b","mechanic",2,views=["front"])
            opts={"character_a":a["cache_key"],"character_b":b["cache_key"]}
            with self.assertRaisesRegex(ValueError,"Missing or unexpected"):
                c.bind_scene_character_assets(d,self.contract,{"character_a":a["cache_key"]})
            with self.assertRaisesRegex(ValueError,"ID mismatch"):
                c.bind_scene_character_assets(d,self.contract,{"character_a":b["cache_key"],"character_b":a["cache_key"]})
            with self.assertRaisesRegex(ValueError,"Invalid cached character"):
                c.bind_scene_character_assets(d,self.contract,opts,max_total_asset_bytes=10)
            a["assets"]["front.png"].write_bytes(b"bad")
            with self.assertRaisesRegex(ValueError,"Invalid cached character"):
                c.bind_scene_character_assets(d,self.contract,opts)

    def test_empty_cast_and_invalid_identity(self):
        contract={"schema_version":1,"type":"kimho_scene_contract","characters":[],"scenes":[{"id":"scene_1","character_ids":[]}]}
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(c.bind_scene_character_assets(d,contract,{})["asset_bytes"],0)
            contract["scenes"].append({"id":"scene_1","character_ids":[]})
            with self.assertRaisesRegex(ValueError,"Invalid scene"):
                c.bind_scene_character_assets(d,contract,{})


    def test_3d_consumer_cannot_silently_use_2d_preview(self):
        with tempfile.TemporaryDirectory() as d:
            a=c.materialize_character_assets(d,"character_a","explorer",1,views=["front"])
            b=c.materialize_character_assets(d,"character_b","mechanic",2,views=["front"])
            opts={"character_a":a["cache_key"],"character_b":b["cache_key"]}
            self.assertEqual(c.bind_scene_character_assets(d,self.contract,opts,required_dimension="2d")["required_dimension"],"2d")
            with self.assertRaisesRegex(ValueError,"dimension mismatch"):
                c.bind_scene_character_assets(d,self.contract,opts,required_dimension="3d")
            with self.assertRaisesRegex(ValueError,"required character dimension"):
                c.bind_scene_character_assets(d,self.contract,opts,required_dimension="fake")
