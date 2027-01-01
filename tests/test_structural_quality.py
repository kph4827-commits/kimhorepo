import tempfile,shutil,unittest
from pathlib import Path
from PIL import Image
from video_engine.structural_quality import block_luma_ssim,source_quality_gate
from video_engine.decoded_quality import compare_mp4
from video_engine.encode import encode_mp4

class StructuralTests(unittest.TestCase):
    def test_identity_and_edges(self):
        for size in [(1,1),(7,13),(16,16),(17,8)]:
            a=Image.new("RGB",size,"gray")
            self.assertAlmostEqual(block_luma_ssim(a,a),1)
            self.assertLess(block_luma_ssim(a,Image.new("RGB",size,"black")),.2)
        with self.assertRaises(ValueError):block_luma_ssim(a,a,0)
    def test_gate(self):
        self.assertTrue(source_quality_gate({"block_luma_ssim":.98,"mae":2})["passed"])
        self.assertEqual(source_quality_gate({"block_luma_ssim":.6,"mae":20})["reasons"],("low_block_similarity","high_rgb_error"))
    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
    def test_encoded(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"out.mp4";refs=[Image.new("RGBA",(18,18),(v,80,30,255)) for v in (40,60)]
            encode_mp4((x.tobytes() for x in refs),p,18,18,2)
            r=compare_mp4(p,refs,structural=True)
            self.assertEqual(r["frames"],2)
            self.assertGreater(r["block_luma_ssim"],.9)
