import hashlib
import io
import json
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import Mock, patch
from kimho_pc.knowledge import KnowledgeStore
from kimho_pc.runtime import LocalRuntime, download_with_retry, download
from kimho_pc.updates import latest_release, download_release, RELEASES_API, Release, REPO
from kimho_pc.shared import SharedChat

def release(tag="kimho-ai-pc-v0.1.4", **extra):
    result={"tag_name":tag,"draft":False,"prerelease":True,"assets":[{
        "name":"Kimho_AI_PC.exe","state":"uploaded","size":1234,
        "digest":"sha256:"+"a"*64,
        "browser_download_url":f"https://github.com/{REPO}/releases/download/{tag}/Kimho_AI_PC.exe"
    }]}
    result.update(extra)
    return result

def response(data):
    return lambda req,timeout:io.BytesIO(json.dumps(data).encode())

class RecoveryUpdateTests(unittest.TestCase):
    def test_current_and_invalid_releases_are_skipped(self):
        invalid=release("kimho-ai-pc-v9.0.0")
        invalid["assets"][0]["browser_download_url"]="https://evil.example/payload.exe"
        unverified=release("kimho-ai-pc-v8.0.0");unverified["assets"][0]["digest"]=None
        wrong=release("kimho-ai-pc-v7.0.0",draft=True)
        def opener(req,timeout):
            self.assertEqual(req.full_url, RELEASES_API)
            self.assertNotIn("Authorization",req.headers)
            return response([invalid,unverified,wrong,release("kimho-ai-pc-v0.1.3"),release("kimho-ai-pc-v0.1.9"),release("kimho-ai-pc-v0.1.10")])(req,timeout)
        candidate=latest_release("0.1.3",opener)
        self.assertEqual(candidate.version,(0,1,10))
        self.assertIsNone(latest_release("0.1.10",opener))
    def test_verified_release_download_never_executes(self):
        candidate=latest_release("0.1.3",response([release()]))
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"new.exe";loader=Mock()
            self.assertEqual(download_release(candidate,path,lambda *_:None,loader),path)
            self.assertEqual(loader.call_args.args[:4],(candidate.url,path,1234,"a"*64))
            with self.assertRaises(ValueError):download_release(candidate,Path(d)/"new.txt",Mock(),loader)
            fake=Release((0,1,4),candidate.tag,"https://evil.example/payload.exe",1234,"a"*64)
            before=loader.call_count
            with self.assertRaises(ValueError):download_release(fake,path,Mock(),loader)
            self.assertEqual(loader.call_count,before)
    def test_retry_bad_range_and_network_once(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"engine.zip";part=path.with_suffix(".zip.part");part.write_bytes(b"partial")
            url="https://github.com/test"
            with patch("kimho_pc.runtime.download",side_effect=[urllib.error.HTTPError(url,416,"bad range",{},None),None]) as mocked,patch("kimho_pc.runtime.time.sleep"):
                download_with_retry(url,path,8,"a"*64,Mock())
                self.assertEqual(mocked.call_count,2);self.assertFalse(part.exists())
            with patch("kimho_pc.runtime.download",side_effect=ValueError("Unapproved source")) as mocked:
                with self.assertRaises(ValueError):download_with_retry(url,path,8,"a"*64,Mock())
                self.assertEqual(mocked.call_count,1)
    def test_offline_preparation_never_downloads_invalid_files(self):
        with tempfile.TemporaryDirectory() as d:
            # Patch module os.name while avoiding new Path construction in the mocked section.
            runtime=LocalRuntime(Path(d))
            with patch("kimho_pc.runtime.os.name","nt"),patch("kimho_pc.runtime.require_vc_runtime"),patch("kimho_pc.runtime.valid",return_value=False),patch("kimho_pc.runtime.download_with_retry") as dl:
                with self.assertRaisesRegex(RuntimeError,"오프라인 복구"):
                    runtime.prepare(Mock(),offline=True)
                dl.assert_not_called()
    def test_dead_process_detection(self):
        with tempfile.TemporaryDirectory() as d:
            rt=LocalRuntime(Path(d));rt.process=Mock();rt.port=8123
            rt.process.poll.return_value=None;self.assertTrue(rt.is_alive())
            rt.process.poll.return_value=1;self.assertFalse(rt.is_alive())
            rt.stop();self.assertIsNone(rt.port);self.assertFalse(rt.is_alive())
    def test_latest_correction_wins_and_old_note_preserved(self):
        with tempfile.TemporaryDirectory() as d:
            store=KnowledgeStore(Path(d)/"notes.db")
            old=store.add("삼성전자","예전 정보")
            new=store.add("삼성전자","정정된 정보")
            store.add("무관한 정보","커피")
            found=store.search("삼성전자에 대해 알려주세요")
            self.assertEqual([n.id for n in found],[new])
            self.assertIn(old,[n.id for n in store.list()])
    def test_bounded_two_exchange_context(self):
        relay=Mock(return_value={"choices":[{"message":{"content":"답변"}}]})
        chat=SharedChat(relay)
        for prompt in ("첫째","둘째","셋째"):
            chat.request({"messages":[{"role":"user","content":prompt}]},123)
        msgs=relay.call_args.args[0]["messages"]
        self.assertEqual([m["role"] for m in msgs],["system","user","assistant","user","assistant","user"])
        self.assertIn("첫째",msgs[1]["content"])

if __name__=="__main__":
    unittest.main()
