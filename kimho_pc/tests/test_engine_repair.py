import tempfile,threading,unittest,zipfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from kimho_pc.runtime import extract_engine,provisioning_lock

class EngineRepair(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.root=Path(d.name);self.target=self.root/"llama-b13638";self.z=self.root/"engine.zip"
        with zipfile.ZipFile(self.z,"w") as z:
            z.writestr("bin/llama-server.exe",b"verified")
            z.writestr("bin/core.dll",b"library")
    def test_win183_and_cached_reuse(self):
        old=self.root/"llama-b13638.tmp"
        for p in (old,self.target):
            p.mkdir();(p/"keep").write_bytes(b"old")
        with (self.target/"keep").open("rb") as busy:
            exe=extract_engine(self.z,self.target)
            self.assertEqual(busy.read(),b"old")
            self.assertEqual(exe.read_bytes(),b"verified")
            self.assertNotIn(self.target,exe.parents)
            self.assertEqual(extract_engine(self.z,self.target),exe)
        self.assertEqual((old/"keep").read_bytes(),b"old")
        self.assertEqual((self.target/"keep").read_bytes(),b"old")
    def test_tampered_same_size_dll(self):
        exe=extract_engine(self.z,self.target)
        dll=exe.parent/"core.dll";dll.write_bytes(b"damaged")
        new=extract_engine(self.z,self.target)
        self.assertNotEqual(exe,new)
        self.assertEqual(dll.read_bytes(),b"damaged")
        self.assertEqual((new.parent/"core.dll").read_bytes(),b"library")
    def test_concurrent_start(self):
        waiting=threading.Event()
        def prepare():
            with provisioning_lock(self.root,lambda *_:waiting.set()):return extract_engine(self.z,self.target)
        with ThreadPoolExecutor(1) as pool:
            with provisioning_lock(self.root,lambda *_:None):
                second=pool.submit(prepare)
                self.assertTrue(waiting.wait(4))
                first=extract_engine(self.z,self.target)
            self.assertEqual(first,second.result(timeout=8))
