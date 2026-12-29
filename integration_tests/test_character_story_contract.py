import tempfile
import unittest
from video_engine.storyboard import Shot
from video_engine.story_continuity import Scene
from video_engine.story_scene_contract import build_frame_scene_contract
from video_engine.character_asset_cache import materialize_character_assets, bind_scene_character_assets


class CharacterStoryIntegration(unittest.TestCase):
    def test_real_story_ids_link_to_shared_preview(self):
        contract=build_frame_scene_contract(("Asha","Noor"),
            (Scene(Shot("arrival",1),("Asha","Noor")),
             Scene(Shot("departure",1),("Asha",))),fps=24)
        with tempfile.TemporaryDirectory() as root:
            bindings={}
            for index,char in enumerate(contract["characters"]):
                asset=materialize_character_assets(root,char["id"],"original adventurer",index,views=["front"])
                bindings[char["id"]]=asset["cache_key"]
            result=bind_scene_character_assets(root,contract,bindings)
            self.assertEqual(result["verified_characters"],2)
            self.assertEqual(result["scenes"][1]["character_ids"],[contract["characters"][0]["id"]])
            self.assertEqual(contract["frame_count"],48)
