import unittest
from unittest.mock import patch
from PIL import Image
from video_engine.structural_quality import block_luma_ssim,source_quality_gate
class IdentityPSNR(unittest.TestCase):
    def test_identity_skips_contraction_and_conversion(self):
        a=Image.new("L",(17,13),100)
        with patch("video_engine.structural_quality.np.einsum",side_effect=AssertionError("unneeded contraction")),patch.object(Image.Image,"convert",side_effect=AssertionError("unneeded conversion")):
            self.assertEqual(block_luma_ssim(a,a.copy()),1.)
    def test_optional_psnr_gate(self):
        r={"block_luma_ssim":1.,"mae":0.,"exact":True,"psnr_db":None}
        self.assertTrue(source_quality_gate(r,min_psnr_db=40)["passed"])
        self.assertIn("low_psnr",source_quality_gate(dict(r,exact=False,psnr_db=30),min_psnr_db=40)["reasons"])
        self.assertIn("missing_psnr",source_quality_gate(dict(r,exact=False),min_psnr_db=40)["reasons"])
        with self.assertRaises(ValueError):source_quality_gate(r,min_psnr_db=float("nan"))
