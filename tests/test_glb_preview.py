import hashlib,json,shutil,struct,tempfile,unittest
from pathlib import Path
from video_engine.glb_preview import render_glb_character_preview

def sample(path,external=False):
    points=struct.pack("<12f",-.7,0,-.5,.7,0,-.5,0,1,0,0,0,.7)
    idx=struct.pack("<12H",0,1,2,0,3,1,1,3,2,0,2,3)
    binary=points+idx
    data={"asset":{"version":"2.0"},"scene":0,"scenes":[{"nodes":[0]}],"nodes":[{"mesh":0}],
          "meshes":[{"primitives":[{"attributes":{"POSITION":0},"indices":1}]}],
          "buffers":[{"byteLength":len(binary)}],"bufferViews":[{"buffer":0,"byteLength":len(points)},{"buffer":0,"byteOffset":len(points),"byteLength":len(idx)}],
          "accessors":[{"bufferView":0,"componentType":5126,"count":4,"type":"VEC3","min":[-.7,0,-.5],"max":[.7,1,.7]},
                       {"bufferView":1,"componentType":5123,"count":12,"type":"SCALAR"}]}
    if external:data["buffers"][0]["uri"]="elsewhere.bin"
    raw=json.dumps(data).encode();raw+=b" "*(-len(raw)%4)
    payload=struct.pack("<I4s",len(raw),b"JSON")+raw+struct.pack("<I4s",len(binary),b"BIN\0")+binary
    path.write_bytes(struct.pack("<4sII",b"glTF",2,12+len(payload))+payload)

class GLBPreviewTests(unittest.TestCase):
    def test_preflight_rejects_bad_identity_and_external(self):
        with tempfile.TemporaryDirectory() as d:
            asset=Path(d)/"asset.glb";sample(asset)
            with self.assertRaisesRegex(ValueError,"fingerprint"):render_glb_character_preview(asset,expected_sha256="bad")
            sample(asset,external=True)
            with self.assertRaisesRegex(ValueError,"self-contained"):render_glb_character_preview(asset)

    @unittest.skipUnless(shutil.which("blender"),"Blender required")
    def test_actual_cpu_import_preview(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);asset=p/"asset.glb";sample(asset)
            digest=hashlib.sha256(asset.read_bytes()).hexdigest()
            result=render_glb_character_preview(asset,expected_sha256=digest,output_path=p/"preview.png",resolution=(64,64),samples=1)
            self.assertEqual((result["status"],result["mesh_objects"],result["vertices"]),("pass",1,4))
            self.assertEqual(result["asset_sha256"],digest)
            self.assertTrue((p/"preview.png").is_file())

    @unittest.skipUnless(shutil.which("blender") and shutil.which("ffmpeg"),"Blender/FFmpeg required")
    def test_actual_turntable_h264_import_once(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);asset=p/"asset.glb";sample(asset)
            result=render_glb_character_preview(asset,output_path=p/"turntable.mp4",resolution=(64,64),samples=1,frames=2,fps=24,orbit_degrees=90)
            self.assertEqual((result["status"],result["codec"],result["frames"],result["fps"]),("pass","h264",2,24))
            self.assertEqual(result["mesh_objects"],1);self.assertEqual(result["unique_rgb_frames"],2)
            self.assertTrue((p/"turntable.mp4").is_file())
            with self.assertRaisesRegex(ValueError,"output extension"):
                render_glb_character_preview(asset,frames=2,output_path=p/"wrong.png")
