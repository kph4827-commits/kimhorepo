import unittest
from kimho_pc.library_refs import choose,augment,fetch,Research
from kimho_pc.research import prompt_reference
class LibraryTests(unittest.TestCase):
    def test_route(self):
        for goal,src,api in [("영상 보간","import numpy as np","interp"),("화면 리사이즈","from PIL import Image","resize"),("스토리 시간 검증","","isfinite"),("기억 검색","import sqlite3","execute")]:
            self.assertEqual(choose(goal,src,"")[0][2],api)
    def test_reference(self):
        def reader(url):
            self.assertNotIn("private",url)
            return b'<dt id="numpy.interp"></dt><dd><p>Linear interpolation using sorted coordinates as input data points.</p><pre>forbidden</pre></dd>'
        result=augment(Research(()),"private 영상 보간","import numpy","",reader)
        prompt=prompt_reference(result)
        self.assertIn("Linear interpolation",prompt)
        self.assertIn("np.interp",prompt)
        self.assertNotIn("forbidden",prompt)
        self.assertEqual(len(result.sources),1)
    def test_deny_unknown(self):
        with self.assertRaises(ValueError):fetch("https://example.com/")
        found=augment(Research(()),"스토리 시간","","",lambda url:b"")
        self.assertFalse(found.sources);self.assertTrue(found.errors)
