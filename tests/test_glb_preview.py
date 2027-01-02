import hashlib,json,shutil,struct,tempfile,unittest
from pathlib import Path
from video_engine.glb_preview import render_glb_character_preview

def sample(path,external=False,colored=False):
    points=struct.pack("<12f",-.7,0,-.5,.7,0,-.5,0,1,0,0,0,.7)
    idx=struct.pack("<12H",0,1,2,0,3,1,1,3,2,0,2,3)
    binary=points+idx
    data={"asset":{"version":"2.0"},"scene":0,"scenes":[{"nodes":[0]}],"nodes":[{"mesh":0}],
          "meshes":[{"primitives":[{"attributes":{"POSITION":0},"indices":1}]}],
          "buffers":[{"byteLength":len(binary)}],"bufferViews":[{"buffer":0,"byteLength":len(points)},{"buffer":0,"byteOffset":len(points),"byteLength":len(idx)}],
          "accessors":[{"bufferView":0,"componentType":5126,"count":4,"type":"VEC3","min":[-.7,0,-.5],"max":[.7,1,.7]},
                       {"bufferView":1,"componentType":5123,"count":12,"type":"SCALAR"}]}
    if external:data["buffers"][0]["uri"]="elsewhere.bin"
    if colored:
        data["materials"]=[{"pbrMetallicRoughness":{"baseColorFactor":[.9,.03,.03,1],"metallicFactor":0}}]
        data["meshes"][0]["primitives"][0]["material"]=0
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

    def test_streamed_snapshot_matches_source_and_bounds_reads(self):
        from video_engine.glb_preview import _snapshot_glb
        from unittest.mock import patch
        import io
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);asset=root/"asset.glb";sample(asset)
            original=asset.read_bytes()
            # Add unused padded binary payload and update the container lengths.
            size=struct.unpack_from("<I",original,12)[0]
            data=json.loads(original[20:20+size])
            binary=original[28+size:]+bytes(3*1024*1024)
            data["buffers"][0]["byteLength"]=len(binary)
            header=json.dumps(data).encode();header+=b" "*(-len(header)%4)
            body=struct.pack("<I4s",len(header),b"JSON")+header+struct.pack("<I4s",len(binary),b"BIN\0")+binary
            asset.write_bytes(struct.pack("<4sII",b"glTF",2,len(body)+12)+body)
            expected=hashlib.sha256(asset.read_bytes()).hexdigest()
            cap=asset.stat().st_size
            requests=[]
            class TrackingReader(io.BytesIO):
                def read(self,n=-1):
                    requests.append(n)
                    return super().read(n)
            raw=asset.read_bytes()
            real_open=Path.open
            def tracked_open(path,*args,**kwargs):
                if path==asset and args==("rb",):return TrackingReader(raw)
                return real_open(path,*args,**kwargs)
            snapshot=root/"snapshot.glb"
            with patch.object(Path,"open",tracked_open):
                parsed,digest=_snapshot_glb(asset,snapshot,cap,expected)
            self.assertEqual(digest,expected)
            self.assertEqual(snapshot.read_bytes(),raw)
            self.assertEqual(parsed["buffers"][0]["byteLength"],len(binary))
            self.assertGreater(len(requests),1)
            self.assertLessEqual(max(requests),1024*1024)
            with self.assertRaisesRegex(ValueError,"asset size"):
                _snapshot_glb(asset,snapshot,cap-1,None)
            # A file that grows after the initial stat must still be capped.
            asset.write_bytes(original)
            with patch.object(Path,"open",tracked_open):
                with self.assertRaisesRegex(ValueError,"asset size"):
                    _snapshot_glb(asset,snapshot,cap-1,None)

    def test_streamed_snapshot_invalid_headers_rejected_before_blender(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            asset=Path(d)/"asset.glb";sample(asset)
            original=asset.read_bytes()
            cases=[original[:12],original[:-1],
                   original[:12]+struct.pack("<I",4*1024*1024+4)+original[16:]]
            with patch("video_engine.glb_preview.shutil.which",side_effect=AssertionError("Blender queried")):
                for raw in cases:
                    asset.write_bytes(raw)
                    with self.subTest(length=len(raw)),self.assertRaisesRegex(ValueError,"GLB (asset size|header)"):
                        render_glb_character_preview(asset)

    @unittest.skipUnless(shutil.which("blender"),"Blender required")
    def test_actual_cpu_import_preview(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);asset=p/"asset.glb";sample(asset)
            digest=hashlib.sha256(asset.read_bytes()).hexdigest()
            with self.assertRaisesRegex(ValueError,"HD preview"):
                render_glb_character_preview(asset,resolution=(1280,720))
            with self.assertRaisesRegex(ValueError,"workload budget"):
                render_glb_character_preview(asset,resolution=(1280,720),max_job_raw_rgb_bytes=1,max_job_pixel_samples=1280*720)
            result=render_glb_character_preview(asset,expected_sha256=digest,output_path=p/"preview.png",resolution=(1280,720),samples=1,max_job_raw_rgb_bytes=1280*720*3,max_job_pixel_samples=1280*720)
            self.assertEqual(result["resolution"],[1280,720])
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

    @unittest.skipUnless(shutil.which("blender") and shutil.which("ffmpeg"),"Blender/FFmpeg required")
    def test_single_cpu_turntable_avoids_rgb_copy(self):
        from unittest.mock import patch
        from PIL import Image
        import subprocess
        with tempfile.TemporaryDirectory() as d:
            asset=Path(d)/"asset.glb";sample(asset)
            output=Path(d)/"preview.mp4"
            with patch("video_engine.glb_preview._available_cpu_count",return_value=1) as count, patch("video_engine.glb_preview.subprocess.run",wraps=subprocess.run) as runs, patch.object(Image.Image,"convert",side_effect=AssertionError("RGB copy")):
                report=render_glb_character_preview(asset,output_path=output,resolution=(64,64),samples=1,frames=2,orbit_degrees=90)
            count.assert_called_once_with()
            commands=[call.args[0] for call in runs.call_args_list]
            blender=next(cmd for cmd in commands if "--python-exit-code" in cmd)
            encoder=next(cmd for cmd in commands if "-c:v" in cmd)
            self.assertEqual(blender[blender.index("-t")+1],"1")
            self.assertEqual([encoder[i+1] for i,v in enumerate(encoder) if v=="-threads"],["1","1"])
            self.assertEqual((report["worker_threads"],report["unique_rgb_frames"],report["codec"]),(1,2,"h264"))
            self.assertTrue(output.is_file())

    def test_actual_animated_rig_fixed_camera(self):
        # A self-authored triangular skinned mesh and one moving joint.
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);asset=p/"rig.glb"
            blob=bytearray();views=[];accessors=[]
            def add(raw,kind,component,count,**extra):
                offset=len(blob);blob.extend(raw);blob.extend(bytes(-len(blob)%4))
                views.append({"buffer":0,"byteOffset":offset,"byteLength":len(raw)})
                accessors.append({"bufferView":len(views)-1,"type":kind,"componentType":component,"count":count,**extra})
                return len(accessors)-1
            pos=add(struct.pack("<9f",-.5,0,0,.5,0,0,0,1,0),"VEC3",5126,3,min=[-.5,0,0],max=[.5,1,0])
            joints=add(bytes(12),"VEC4",5121,3)
            weights=add(struct.pack("<12f",*([1,0,0,0]*3)),"VEC4",5126,3)
            matrix=add(struct.pack("<16f",*(1 if i%5==0 else 0 for i in range(16))),"MAT4",5126,1)
            times=add(struct.pack("<2f",0,0.125),"SCALAR",5126,2,min=[0],max=[.125])
            shifts=add(struct.pack("<6f",0,0,0,1.5,0,0),"VEC3",5126,2)
            delta=add(struct.pack("<9f",0,0,0,0,0,0,0,.5,0),"VEC3",5126,3,min=[0,0,0],max=[0,.5,0])
            smile=add(struct.pack("<2f",0,1),"SCALAR",5126,2)
            data={"asset":{"version":"2.0"},"scene":0,"scenes":[{"nodes":[0,1]}],
                  "nodes":[{"mesh":0,"skin":0},{"name":"joint"}],
                  "meshes":[{"primitives":[{"attributes":{"POSITION":pos,"JOINTS_0":joints,"WEIGHTS_0":weights},"targets":[{"POSITION":delta}]}],"weights":[0],"extras":{"targetNames":["Smile"]}}],
                  "skins":[{"joints":[1],"inverseBindMatrices":matrix}],
                  "animations":[{"samplers":[{"input":times,"output":shifts,"interpolation":"LINEAR"},{"input":times,"output":smile,"interpolation":"LINEAR"}],
                    "channels":[{"sampler":0,"target":{"node":1,"path":"translation"}},{"sampler":1,"target":{"node":0,"path":"weights"}}]}],
                  "buffers":[{"byteLength":len(blob)}],"bufferViews":views,"accessors":accessors}
            raw=json.dumps(data).encode();raw+=b" "*(-len(raw)%4)
            body=struct.pack("<I4s",len(raw),b"JSON")+raw+struct.pack("<I4s",len(blob),b"BIN\0")+blob
            asset.write_bytes(struct.pack("<4sII",b"glTF",2,12+len(body))+body)
            r=render_glb_character_preview(asset,resolution=(64,64),samples=1,frames=3,fps=24,animate=True,orbit_degrees=0,animation_offset_frames=1,output_path=p/"rig.mp4",ground_plane_z=0.)
            from video_engine.glb_preview import GLB_CHARACTER_PREVIEW_CONTRACT_VERSION
            self.assertEqual(GLB_CHARACTER_PREVIEW_CONTRACT_VERSION,2)
            # The importer may add a hidden 42-vertex bone display sphere.
            # It must not inflate reported render geometry or ground bounds.
            self.assertEqual((r["mesh_objects"],r["vertices"]),(1,3))
            self.assertGreaterEqual(r["bounds_min"][2],-1e-5)
            self.assertEqual(r["ground_plane_z"],0.)
            self.assertIn("excluded_render_meshes",r)
            plan={"schema_version":1,"fps":24,"frames":3,"tracks":{"Smile":[0,1000,0]}}
            blended=render_glb_character_preview(asset,resolution=(64,64),samples=1,frames=3,fps=24,animate=True,orbit_degrees=0,animation_offset_frames=1,expression_plan=plan,camera_bounds=[[-3,-3,-3],[3,3,3]],verify_fixed_camera_bounds=True)
            self.assertTrue(blended["bounds_fit_verified"])
            self.assertEqual(blended["bounds_scan_frames"],3)
            self.assertEqual((blended["animated_pose_frames"],blended["animated_morph_frames"],blended["frames"]),(3,2,3))
            self.assertGreaterEqual(blended["unique_rgb_frames"],2)
            self.assertEqual(blended["animation_start_frame"],r["animation_start_frame"])
            self.assertEqual((r["armature_objects"],r["animated_pose_frames"],r["frames"]),(1,3,3))
            self.assertGreaterEqual(r["unique_rgb_frames"],2)
            self.assertTrue(r["animated"])
            self.assertEqual(r["bounds_scan_frames"],3)
            self.assertGreater(r["bounds_span"],1.8)
            self.assertGreater(r["animation_start_frame"],0)
            with self.assertRaisesRegex(ValueError,"budget"):
                render_glb_character_preview(asset,animation_offset_frames=1)

    def test_actual_animated_named_morph_weights(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);asset=p/"morph.glb";blob=bytearray();views=[];accessors=[]
            def add(raw,kind,count,**extra):
                offset=len(blob);blob.extend(raw);blob.extend(bytes(-len(blob)%4))
                views.append({"buffer":0,"byteOffset":offset,"byteLength":len(raw)})
                accessors.append({"bufferView":len(views)-1,"type":kind,"componentType":5126,"count":count,**extra})
                return len(accessors)-1
            pos=add(struct.pack("<9f",-.5,0,0,.5,0,0,0,1,0),"VEC3",3,min=[-.5,0,0],max=[.5,1,0])
            delta=add(struct.pack("<9f",0,0,0,0,0,0,0,.5,0),"VEC3",3,min=[0,0,0],max=[0,.5,0])
            time=add(struct.pack("<2f",0,.125),"SCALAR",2,min=[0],max=[.125])
            blink_delta=add(struct.pack("<9f",0,0,0,0,0,0,.15,0,0),"VEC3",3,min=[0,0,0],max=[.15,0,0])
            weights=add(struct.pack("<4f",0,0,1,1),"SCALAR",4)
            data={"asset":{"version":"2.0"},"scene":0,"scenes":[{"nodes":[0]}],"nodes":[{"mesh":0}],
                "meshes":[{"primitives":[{"attributes":{"POSITION":pos},"targets":[{"POSITION":delta},{"POSITION":blink_delta}]}],"weights":[0,0],"extras":{"targetNames":["Smile","Blink"]}}],
                "animations":[{"samplers":[{"input":time,"output":weights,"interpolation":"LINEAR"}],
                "channels":[{"sampler":0,"target":{"node":0,"path":"weights"}}]}],
                "buffers":[{"byteLength":len(blob)}],"bufferViews":views,"accessors":accessors}
            raw=json.dumps(data).encode();raw+=b" "*(-len(raw)%4)
            body=struct.pack("<I4s",len(raw),b"JSON")+raw+struct.pack("<I4s",len(blob),b"BIN\0")+blob
            asset.write_bytes(struct.pack("<4sII",b"glTF",2,12+len(body))+body)
            r=render_glb_character_preview(asset,resolution=(64,64),samples=1,frames=3,fps=24,animate=True,orbit_degrees=0)
            self.assertEqual(r["morph_mesh_objects"],1)
            self.assertEqual(r["morph_target_names"],["Blink","Smile"])
            self.assertEqual(r["animated_morph_frames"],3)
            self.assertGreaterEqual(r["unique_rgb_frames"],2)

            # Drive the same mesh without GLB animation through the versioned
            # story-compatible explicit milliweight plan.
            plan={"schema_version":1,"fps":24,"frames":3,"tracks":{"Smile":[0,1000,0]}}
            driven=render_glb_character_preview(asset,resolution=(64,64),samples=1,frames=3,fps=24,orbit_degrees=0,expression_plan=plan)
            self.assertEqual(driven["animated_morph_frames"],2)
            partial=render_glb_character_preview(asset,resolution=(64,64),samples=1,frames=3,fps=24,animate=True,orbit_degrees=0,expression_plan=plan)
            self.assertEqual(partial["morph_target_unique_values"],{"Blink":3,"Smile":2})
            self.assertGreaterEqual(partial["unique_rgb_frames"],2)
            self.assertEqual(driven["bounds_scan_frames"],3)
            self.assertTrue(driven["animated"])
            self.assertGreaterEqual(driven["unique_rgb_frames"],2)
            with self.assertRaisesRegex(ValueError,"expression plan tracks"):
                render_glb_character_preview(asset,frames=3,expression_plan={**plan,"tracks":{"Smile":[0,True,0]}})
            with self.assertRaisesRegex(ValueError,"expression plan timeline"):
                render_glb_character_preview(asset,frames=2,expression_plan=plan)

    def test_actual_emissive_particle_window_reuses_pool(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);asset=p/"character.glb";sample(asset)
            particles=[{"event_id":"contact-0","particle":0,"position":[0,-.8,.6],"opacity_milli":1000}]
            rows=[{"schema_version":1,"fps":24,"frame":i,"particles":particles if i==10 else []} for i in (10,11)]
            window={"schema_version":1,"fps":24,"start_frame":10,"end_frame_exclusive":12,"particle_frames":rows}
            r=render_glb_character_preview(asset,resolution=(64,64),samples=1,frames=2,fps=24,orbit_degrees=0,particle_window=window,camera_bounds=[[-2,-2,-2],[2,2,2]],verify_fixed_camera_bounds=True)
            self.assertEqual(r["particle_bounds_rows_verified"],1)
            self.assertEqual((r["particle_pool_objects"],r["particle_frame_counts"],r["unique_rgb_frames"]),(1,[1,0],2))
            self.assertEqual(r["bounds_scan_frames"],1)
            with self.assertRaisesRegex(ValueError,"particle preview frame"):
                render_glb_character_preview(asset,frames=2,particle_window={**window,"particle_frames":[{**rows[0],"frame":0},rows[1]]})

    @unittest.skipUnless(shutil.which("blender"),"Blender required")
    def test_fixed_camera_bounds_reuse_exact_framing(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);asset=p/"asset.glb";sample(asset)
            opts=dict(resolution=(64,64),samples=1)
            auto=render_glb_character_preview(asset,output_path=p/"auto.png",**opts)
            bounds=[auto["bounds_min"],auto["bounds_max"]]
            fixed=render_glb_character_preview(asset,output_path=p/"fixed.png",camera_bounds=bounds,**opts)
            self.assertEqual((auto["bounds_scan_frames"],fixed["bounds_scan_frames"]),(1,0))
            self.assertEqual((fixed["bounds_min"],fixed["bounds_max"]),tuple(bounds))
            from PIL import Image
            with Image.open(p/"auto.png") as a,Image.open(p/"fixed.png") as b:
                self.assertEqual(a.tobytes(),b.tobytes())
            for bad in ([[0,0,0],[0,0,0]],[[2,0,0],[1,1,1]],[[0,0,0],[float("nan"),1,1]]):
                with self.assertRaisesRegex(ValueError,"fixed camera bounds"):
                    render_glb_character_preview(asset,camera_bounds=bad)

    def test_lighting_preset_preflight(self):
        for bad in ("unlisted",None,[]):
            with self.assertRaisesRegex(ValueError,"lighting preset"):
                render_glb_character_preview("nonexistent.glb",lighting_preset=bad)

    @unittest.skipUnless(shutil.which("blender"),"Blender required")
    def test_lighting_presets_change_pixels_without_changing_bounds(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);asset=p/"asset.glb";sample(asset)
            reports=[];pixels=[]
            for name in ("studio","soft","dramatic"):
                r=render_glb_character_preview(asset,resolution=(64,64),samples=1,output_path=p/(name+".png"),lighting_preset=name)
                self.assertEqual(r["lighting_preset"],name);reports.append(r)
                with Image.open(p/(name+".png")) as im:pixels.append(im.tobytes())
            self.assertEqual(len(set(pixels)),3)
            self.assertTrue(all(r["bounds_min"]==reports[0]["bounds_min"] and r["bounds_max"]==reports[0]["bounds_max"] for r in reports))

    def test_material_mode_preflight(self):
        for bad in ("unsupported",None,[]):
            with self.assertRaisesRegex(ValueError,"material mode"):
                render_glb_character_preview("nonexistent.glb",material_mode=bad)

    @unittest.skipUnless(shutil.which("blender"),"Blender required")
    def test_clay_preview_preserves_source_and_framing(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);asset=p/"asset.glb";sample(asset,colored=True)
            digest=hashlib.sha256(asset.read_bytes()).hexdigest()
            reports=[];pixels=[]
            for mode in ("original","clay"):
                r=render_glb_character_preview(asset,resolution=(64,64),samples=1,output_path=p/(mode+".png"),material_mode=mode)
                reports.append(r)
                self.assertEqual(r["material_mode"],mode)
                with Image.open(p/(mode+".png")) as im:pixels.append(im.tobytes())
            self.assertNotEqual(*pixels)
            self.assertEqual(reports[0]["bounds_min"],reports[1]["bounds_min"])
            self.assertEqual(reports[0]["bounds_max"],reports[1]["bounds_max"])
            self.assertEqual(digest,hashlib.sha256(asset.read_bytes()).hexdigest())

    def test_camera_view_preflight(self):
        for bad in ("invalid",None,[]):
            with self.assertRaisesRegex(ValueError,"camera view"):
                render_glb_character_preview("nonexistent.glb",camera_view=bad)

    @unittest.skipUnless(shutil.which("blender"),"Blender required")
    def test_fixed_camera_views_differ_and_preserve_bounds(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);asset=p/"asset.glb";sample(asset)
            reports=[];pixels=[]
            for view in ("three_quarter","front","high"):
                r=render_glb_character_preview(asset,resolution=(64,64),samples=1,output_path=p/(view+".png"),camera_view=view)
                self.assertEqual(r["camera_view"],view);reports.append(r)
                with Image.open(p/(view+".png")) as im:pixels.append(im.tobytes())
            self.assertEqual(len(set(pixels)),3)
            self.assertTrue(all(r["bounds_min"]==reports[0]["bounds_min"] and r["bounds_max"]==reports[0]["bounds_max"] for r in reports))

    def test_camera_target_offset_preflight(self):
        for bad in ([.3,0,0],[0,0],[0,False,0],[0,0,float("nan")]):
            with self.assertRaisesRegex(ValueError,"camera target offset"):
                render_glb_character_preview("nonexistent.glb",camera_target_offset=bad)

    @unittest.skipUnless(shutil.which("blender"),"Blender required")
    def test_camera_target_offset_changes_framing_without_bounds_change(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);asset=p/"asset.glb";sample(asset)
            opts=dict(resolution=(64,64),samples=1,camera_view="front")
            a=render_glb_character_preview(asset,output_path=p/"a.png",**opts)
            b=render_glb_character_preview(asset,output_path=p/"b.png",camera_target_offset=(.15,0,0),**opts)
            self.assertEqual(a["bounds_min"],b["bounds_min"]);self.assertEqual(a["bounds_max"],b["bounds_max"])
            self.assertAlmostEqual(b["camera_target"][0]-a["camera_target"][0],a["bounds_span"]*.15,places=6)
            with Image.open(p/"a.png") as x,Image.open(p/"b.png") as y:self.assertNotEqual(x.tobytes(),y.tobytes())

    def test_camera_target_track_preflight(self):
        for bad in ([[0,0,0]],[[0,0,0],[.3,0,0]],[0,0],[[0,0,0],[0,True,0]]):
            with self.assertRaisesRegex(ValueError,"camera target track"):
                render_glb_character_preview("nonexistent.glb",frames=2,camera_target_track=bad)
        with self.assertRaisesRegex(ValueError,"camera target track"):
            render_glb_character_preview("nonexistent.glb",frames=2,camera_target_offset=(.1,0,0),camera_target_track=[[0,0,0]]*2)

    @unittest.skipUnless(shutil.which("blender") and shutil.which("ffmpeg"),"Blender and FFmpeg required")
    def test_actual_camera_target_track_produces_pan(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);asset=p/"asset.glb";sample(asset)
            r=render_glb_character_preview(asset,resolution=(64,64),samples=1,frames=2,orbit_degrees=0,camera_target_track=[[-.15,0,0],[.15,0,0]])
            self.assertEqual(r["unique_rgb_frames"],2)
            self.assertTrue(r["animated"])
            self.assertAlmostEqual(r["camera_targets"][1][0]-r["camera_targets"][0][0],.3*r["bounds_span"],places=6)
            self.assertEqual(r["camera_target"],r["camera_targets"][0])

    def test_camera_coverage_margin_preflight(self):
        for bad in (-.1,.26,True,float("nan")):
            with self.assertRaisesRegex(ValueError,"coverage margin"):
                render_glb_character_preview("nonexistent.glb",camera_min_margin=bad)

    @unittest.skipUnless(shutil.which("blender"),"Blender required")
    def test_actual_camera_coverage_accepts_safe_and_rejects_strict(self):
        import subprocess
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);asset=p/"asset.glb";sample(asset)
            opts=dict(resolution=(64,64),samples=1,camera_view="front",camera_bounds=[[-1,-1,-1],[1,1,1]],camera_target_offset=(.15,0,0))
            r=render_glb_character_preview(asset,camera_min_margin=.05,**opts)
            self.assertEqual(r["camera_coverage"]["corners_checked"],8)
            self.assertGreaterEqual(r["camera_coverage"]["min_margin"],.05)
            self.assertEqual(r["bounds_scan_frames"],0)
            with self.assertRaises(subprocess.CalledProcessError) as err:
                render_glb_character_preview(asset,output_path=p/"bad.png",camera_min_margin=.25,**opts)
            self.assertIn(b"Camera bounds outside requested margin",err.exception.stderr+err.exception.stdout)
            self.assertFalse((p/"bad.png").exists())

    def test_fixed_geometry_verification_preflight(self):
        for flag,bounds in [(True,None),(1,[[-1,-1,-1],[1,1,1]])]:
            with self.assertRaisesRegex(ValueError,"verification requires camera bounds"):
                render_glb_character_preview("missing.glb",verify_fixed_camera_bounds=flag,camera_bounds=bounds)

    @unittest.skipUnless(shutil.which("blender"),"Blender required")
    def test_actual_fixed_geometry_verification(self):
        import subprocess
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);asset=p/"asset.glb";sample(asset)
            opts=dict(resolution=(64,64),samples=1,verify_fixed_camera_bounds=True)
            safe=render_glb_character_preview(asset,camera_bounds=[[-2,-2,-2],[2,2,2]],**opts)
            self.assertTrue(safe["bounds_fit_verified"])
            self.assertEqual(safe["bounds_scan_frames"],1)
            with self.assertRaises(subprocess.CalledProcessError) as err:
                render_glb_character_preview(asset,camera_bounds=[[0,0,0],[.01,.01,.01]],output_path=p/"bad.png",**opts)
            self.assertIn(b"Fixed camera bounds do not contain evaluated geometry",err.exception.stdout+err.exception.stderr)
            self.assertFalse((p/"bad.png").exists())

    def test_strict_particle_bounds_reject_sphere_before_asset_io(self):
        row={"event_id":"hit","particle":0,"position":[.98,0,0],"opacity_milli":1000}
        frame={"schema_version":1,"fps":24,"frame":0,"particles":[row]}
        window={"schema_version":1,"fps":24,"start_frame":0,"end_frame_exclusive":1,"particle_frames":[frame]}
        with self.assertRaisesRegex(ValueError,"visible spark radius"):
            render_glb_character_preview("missing.glb",camera_bounds=[[-1,-1,-1],[1,1,1]],verify_fixed_camera_bounds=True,particle_window=window)
        # The same center with no visible spark is not rejected.
        row["opacity_milli"]=0
        with self.assertRaises(FileNotFoundError):
            render_glb_character_preview("missing.glb",camera_bounds=[[-1,-1,-1],[1,1,1]],verify_fixed_camera_bounds=True,particle_window=window)

    @unittest.skipUnless(shutil.which("blender"),"Blender required")
    def test_auto_camera_bounds_include_only_visible_spark_envelopes(self):
        with tempfile.TemporaryDirectory() as d:
            asset=Path(d)/"asset.glb";sample(asset)
            row={"event_id":"hit","particle":0,"position":[3,0,0],"opacity_milli":250}
            hidden={**row,"particle":1,"position":[100,0,0],"opacity_milli":0}
            window={"schema_version":1,"fps":24,"start_frame":0,"end_frame_exclusive":1,"particle_frames":[{"schema_version":1,"fps":24,"frame":0,"particles":[row,hidden]}]}
            r=render_glb_character_preview(asset,resolution=(64,64),samples=1,particle_window=window,include_particle_camera_bounds=True,camera_min_margin=.05)
            self.assertEqual(r["particle_auto_bounds"]["visible_rows"],1)
            self.assertEqual(r["bounds_scan_frames"],1)
            self.assertGreaterEqual(r["bounds_max"][0]+1e-6,3+.02*r["bounds_span"])
            self.assertLess(r["bounds_max"][0],4)
            self.assertAlmostEqual(r["bounds_min"][0],-.7,places=5)
            with self.assertRaisesRegex(ValueError,"Automatic particle bounds"):
                render_glb_character_preview("missing.glb",include_particle_camera_bounds=True)
            with self.assertRaisesRegex(ValueError,"Automatic particle bounds"):
                render_glb_character_preview("missing.glb",particle_window=window,include_particle_camera_bounds=True,camera_bounds=[[-1,-1,-1],[1,1,1]])

    @unittest.skipUnless(shutil.which("blender"),"Blender required")
    def test_auto_particle_opacity_envelopes_preserve_far_faded_edge(self):
        with tempfile.TemporaryDirectory() as d:
            asset=Path(d)/"asset.glb";sample(asset)
            particles=[{"event_id":"hit","particle":0,"position":[3,0,0],"opacity_milli":250},{"event_id":"hit","particle":1,"position":[0,0,0],"opacity_milli":1000}]
            window={"schema_version":1,"fps":24,"start_frame":0,"end_frame_exclusive":1,"particle_frames":[{"schema_version":1,"fps":24,"frame":0,"particles":particles}]}
            r=render_glb_character_preview(asset,resolution=(64,64),samples=1,particle_window=window,include_particle_camera_bounds=True,camera_min_margin=.05)
            self.assertEqual(r["particle_auto_bounds"]["opacity_envelope_count"],2)
            self.assertEqual(r["particle_auto_bounds"]["visible_rows"],2)
            self.assertGreaterEqual(r["bounds_max"][0]+1e-6,3+.02*r["bounds_span"])
            self.assertLess(r["bounds_max"][0],3+.04*r["bounds_span"])
            self.assertAlmostEqual(r["bounds_min"][0],-.7,places=5)

    @unittest.skipUnless(shutil.which("blender"),"Blender required")
    def test_adaptive_camera_scale_fits_margin_and_supports_fixed_reuse(self):
        with tempfile.TemporaryDirectory() as d:
            asset=Path(d)/"asset.glb";sample(asset)
            opts=dict(resolution=(96,64),samples=1,camera_view="front",camera_bounds=[[-1,-1,-1],[1,1,1]],camera_target_offset=(.1,0,0),camera_min_margin=.1)
            fitted=render_glb_character_preview(asset,camera_fit_margin=.1,**opts)
            self.assertLess(fitted["camera_ortho_scale"],fitted["default_camera_ortho_scale"])
            coverage=fitted["camera_coverage"]
            self.assertAlmostEqual(coverage["min_margin"],.1,places=4)
            self.assertGreaterEqual(coverage["horizontal_margin"],.1)
            self.assertGreaterEqual(coverage["vertical_margin"],.1)
            self.assertEqual((coverage["corners_checked"],coverage["worst_frame"]),(8,0))
            reused=render_glb_character_preview(asset,camera_ortho_scale=fitted["camera_ortho_scale"],**opts)
            self.assertEqual(reused["camera_ortho_scale"],fitted["camera_ortho_scale"])
            self.assertAlmostEqual(reused["camera_coverage"]["min_margin"],coverage["min_margin"],places=6)
            self.assertEqual(reused["bounds_scan_frames"],0)
        with self.assertRaisesRegex(ValueError,"camera fit margin"):
            render_glb_character_preview("missing.glb",camera_fit_margin=.05,camera_min_margin=.1)
        with self.assertRaisesRegex(ValueError,"explicit camera scale"):
            render_glb_character_preview("missing.glb",camera_fit_margin=.1,camera_ortho_scale=2)


    @unittest.skipUnless(shutil.which("blender"),"Blender required")
    def test_shared_shot_scale_preflights_different_job_targets(self):
        from video_engine.glb_preview import plan_fixed_shot_camera_scale
        bounds=[[-1,-1,-1],[1,1,1]]
        jobs=[{"frames":1,"camera_view":"front","orbit_degrees":0,"camera_target_offset":(0,0,0)},
              {"frames":1,"camera_view":"high","orbit_degrees":0,"camera_target_offset":(.25,0,.25)}]
        result=plan_fixed_shot_camera_scale(bounds,jobs,resolution=(64,96),margin=.1)
        self.assertEqual(result["axis_projections"],4)
        self.assertGreater(result["job_required_scales"][1],result["job_required_scales"][0])
        self.assertEqual(result["worst_job"],1)
        with tempfile.TemporaryDirectory() as d:
            asset=Path(d)/"asset.glb";sample(asset)
            for j in jobs:
                # Single-frame non-animated render requires nonzero orbit, which
                # has no effect at frame zero.
                r=render_glb_character_preview(asset,resolution=(64,96),samples=1,
                    camera_view=j["camera_view"],camera_target_offset=j["camera_target_offset"],
                    camera_bounds=bounds,camera_ortho_scale=result["camera_ortho_scale"],camera_min_margin=.1)
                self.assertGreaterEqual(r["camera_coverage"]["min_margin"],.1)
                self.assertAlmostEqual(r["camera_ortho_scale"],result["camera_ortho_scale"],places=5)
        with self.assertRaisesRegex(ValueError,"camera job"):
            plan_fixed_shot_camera_scale(bounds,[{**jobs[0],"frames":25}])

    @unittest.skipUnless(shutil.which("blender") and shutil.which("ffmpeg"),"Blender/FFmpeg required")
    def test_split_glb_orbit_matches_whole_shot_and_actual_render(self):
        from video_engine.glb_preview import plan_fixed_shot_camera_scale
        bounds=[[-1,-1,-1],[1,1,1]]
        common={"camera_view":"three_quarter","orbit_degrees":60}
        whole=plan_fixed_shot_camera_scale(bounds,[{**common,"frames":4}],resolution=(96,64),margin=.12)
        chunks=[{**common,"frames":2,"orbit_frame_offset":offset,"orbit_total_frames":4} for offset in (0,2)]
        split=plan_fixed_shot_camera_scale(bounds,chunks,resolution=(96,64),margin=.12)
        self.assertAlmostEqual(whole["camera_ortho_scale"],split["camera_ortho_scale"],places=10)
        angles=[]
        with tempfile.TemporaryDirectory() as d:
            asset=Path(d)/"asset.glb";sample(asset)
            for job in chunks:
                r=render_glb_character_preview(asset,resolution=(96,64),samples=1,
                    camera_bounds=bounds,camera_ortho_scale=split["camera_ortho_scale"],camera_min_margin=.12,**job)
                angles+=r["orbit_angles_degrees"]
                self.assertGreaterEqual(r["camera_coverage"]["min_margin"],.12)
        self.assertEqual(angles,[0,20,40,60])
        with self.assertRaisesRegex(ValueError,"orbit frame window"):
            plan_fixed_shot_camera_scale(bounds,[{**chunks[1],"orbit_frame_offset":3}])
        with self.assertRaisesRegex(ValueError,"orbit frame window"):
            render_glb_character_preview("missing.glb",frames=2,orbit_frame_offset=1)

    @unittest.skipUnless(shutil.which("blender") and shutil.which("ffmpeg"),"Blender/FFmpeg required")
    def test_smooth_orbit_reports_evaluated_bounds_without_extra_pose_scan(self):
        from video_engine.glb_preview import plan_fixed_shot_camera_scale
        bounds=[[-2,-2,-2],[2,2,2]]
        full={"frames":4,"camera_view":"front","orbit_degrees":40,"orbit_easing":"smooth"}
        split=[{**full,"frames":2,"orbit_frame_offset":i,"orbit_total_frames":4} for i in (0,2)]
        plan=plan_fixed_shot_camera_scale(bounds,split,resolution=(96,64),margin=.1)
        self.assertAlmostEqual(plan["camera_ortho_scale"],plan_fixed_shot_camera_scale(bounds,[full],resolution=(96,64),margin=.1)["camera_ortho_scale"])
        with tempfile.TemporaryDirectory() as d:
            asset=Path(d)/"asset.glb";sample(asset)
            r=render_glb_character_preview(asset,resolution=(96,64),samples=1,camera_bounds=bounds,
                verify_fixed_camera_bounds=True,camera_ortho_scale=plan["camera_ortho_scale"],camera_min_margin=.1,**split[1])
            self.assertEqual(r["bounds_scan_frames"],1)
            lo,hi=r["evaluated_pose_bounds"]
            self.assertTrue(all(a<=b<=c<=d for a,b,c,d in zip(bounds[0],lo,hi,bounds[1])))
            self.assertLess(max(b-a for a,b in zip(lo,hi)),4)
            self.assertAlmostEqual(r["orbit_angles_degrees"][0],40*20/27)
            self.assertEqual(r["orbit_angles_degrees"][1],40)
            self.assertEqual(r["orbit_easing"],"smooth")
        with self.assertRaisesRegex(ValueError,"orbit easing"):
            plan_fixed_shot_camera_scale(bounds,[{**full,"orbit_easing":"bogus"}])

    def test_global_orbit_step_limit_checks_midpoint_even_in_edge_chunk(self):
        from video_engine.glb_preview import _glb_orbit_angles,_glb_orbit_peak_step,plan_fixed_shot_camera_scale
        import math
        n=12;angle=60
        all_angles=_glb_orbit_angles(n,angle,easing="smooth")
        peak=max(abs(b-a) for a,b in zip(all_angles,all_angles[1:]))
        self.assertAlmostEqual(peak,_glb_orbit_peak_step(angle,n,"smooth"))
        local=_glb_orbit_angles(2,angle,0,n,"smooth")
        self.assertLess(local[1]-local[0],peak)
        with self.assertRaisesRegex(ValueError,"step limit exceeded"):
            _glb_orbit_angles(2,angle,0,n,"smooth",peak-.01)
        bounds=[[-1,-1,-1],[1,1,1]]
        job={"frames":2,"camera_view":"front","orbit_degrees":angle,"orbit_frame_offset":0,"orbit_total_frames":n,"orbit_easing":"smooth","max_orbit_step_degrees":peak}
        self.assertGreater(plan_fixed_shot_camera_scale(bounds,[job])["camera_ortho_scale"],0)
        with self.assertRaisesRegex(ValueError,"step limit exceeded"):
            render_glb_character_preview("missing.glb",frames=2,orbit_degrees=angle,orbit_total_frames=n,orbit_easing="smooth",max_orbit_step_degrees=peak-.01)

class SignatureMemoryTests(unittest.TestCase):
    def test_bounded_signature_matches_rounded_tuple_distinct_counts(self):
        import ast
        from video_engine.glb_preview import _SCRIPT
        ns={"hashlib":hashlib,"struct":struct}
        function=next(n for n in ast.parse(_SCRIPT).body if isinstance(n,ast.FunctionDef) and n.name=="signature")
        exec(compile(ast.Module(body=[function],type_ignores=[]),"<signature>","exec"),ns)
        rows=[[0.,-0.,.12345621],[0.,0.,.12345629],[0.,0.,.123457]]
        sig=ns["signature"]
        self.assertEqual(len({sig(iter(row)) for row in rows}),len({tuple(round(v,6) for v in row) for row in rows}))
        self.assertEqual(len(sig(i/10000 for i in range(16000))),32)
        self.assertNotEqual(sig([1,2]),sig([2,1]))

class LongPreviewTests(unittest.TestCase):
    def test_long_preview_preflight(self):
        from video_engine.glb_preview import _glb_orbit_angles
        self.assertEqual(len(_glb_orbit_angles(25,90,frame_limit=25)),25)
        self.assertEqual(_glb_orbit_angles(25,90,frame_limit=25)[-1],90)
        missing=Path("nonexistent-long-preview.glb")
        with self.assertRaisesRegex(ValueError,"turntable budget"):
            render_glb_character_preview(missing,frames=25)
        with self.assertRaisesRegex(ValueError,"Long preview"):
            render_glb_character_preview(missing,frames=25,max_preview_frames=25)
        with self.assertRaisesRegex(ValueError,"workload budget"):
            render_glb_character_preview(missing,frames=25,max_preview_frames=25,max_job_raw_rgb_bytes=1,max_job_pixel_samples=25*96*96*2)
        with self.assertRaisesRegex(ValueError,"turntable budget"):
            render_glb_character_preview(missing,frames=25,max_preview_frames=97)

    @unittest.skipUnless(shutil.which("blender") and shutil.which("ffmpeg"),"Blender/FFmpeg required")
    def test_actual_long_continuous_preview(self):
        from unittest.mock import patch
        import subprocess
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);asset=p/"asset.glb";sample(asset)
            with patch("video_engine.glb_preview.subprocess.run",wraps=subprocess.run) as runs:
                r=render_glb_character_preview(asset,output_path=p/"long.mp4",resolution=(64,64),samples=1,frames=25,max_preview_frames=25,orbit_degrees=90,max_job_raw_rgb_bytes=25*64*64*3,max_job_pixel_samples=25*64*64,timeout=120)
            self.assertEqual((r["frames"],r["fps"],r["codec"],r["bounds_scan_frames"]),(25,24,"h264",1))
            self.assertEqual((r["orbit_angles_degrees"][0],r["orbit_angles_degrees"][-1]),(0,90))
            self.assertEqual(sum("--python-exit-code" in c.args[0] for c in runs.call_args_list),1)
            self.assertGreater(r["unique_rgb_frames"],1)

class LongCameraPlannerTests(unittest.TestCase):
    def test_long_fixed_state_reuses_projections_and_cap(self):
        from video_engine.glb_preview import plan_fixed_shot_camera_scale as plan
        b=[[-1,-1,-1],[1,1,1]]
        job={"frames":96,"camera_view":"front","orbit_degrees":0}
        result=plan(b,[job],max_preview_frames=96)
        split=plan(b,[{**job,"frames":24}]*4)
        self.assertEqual(result["camera_ortho_scale"],split["camera_ortho_scale"])
        self.assertEqual((result["frames_checked"],result["axis_projections"],result["computed_axis_projections"]),(96,192,2))
        self.assertEqual((result["worst_job"],result["worst_frame"]),(0,0))
        with self.assertRaisesRegex(ValueError,"camera job"):plan(b,[job])
        with self.assertRaisesRegex(ValueError,"frame limit"):plan(b,[job],max_preview_frames=97)
        with self.assertRaisesRegex(ValueError,"total frame budget"):plan(b,[job]*257,max_preview_frames=96)

    @unittest.skipUnless(shutil.which("blender") and shutil.which("ffmpeg"),"Blender/FFmpeg required")
    def test_long_orbit_plan_matches_split_and_actual_coverage(self):
        from video_engine.glb_preview import plan_fixed_shot_camera_scale as plan
        b=[[-1,-1,-1],[1,1,1]]
        job={"frames":25,"camera_view":"three_quarter","orbit_degrees":90}
        whole=plan(b,[job],max_preview_frames=25,resolution=(64,64),margin=.1)
        split=plan(b,[{**job,"frames":12,"orbit_frame_offset":0,"orbit_total_frames":25},{**job,"frames":13,"orbit_frame_offset":12,"orbit_total_frames":25}],resolution=(64,64),margin=.1)
        self.assertAlmostEqual(whole["camera_ortho_scale"],split["camera_ortho_scale"],places=10)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);asset=p/"asset.glb";sample(asset)
            r=render_glb_character_preview(asset,resolution=(64,64),frames=25,samples=1,max_preview_frames=25,orbit_degrees=90,
                camera_bounds=b,camera_ortho_scale=whole["camera_ortho_scale"],camera_min_margin=.1,
                max_job_raw_rgb_bytes=25*64*64*3,max_job_pixel_samples=25*64*64,timeout=120)
            self.assertEqual(r["frames"],25)
            self.assertGreaterEqual(r["camera_coverage"]["min_margin"],.1)

class StaticFrameReuseTests(unittest.TestCase):
    def test_static_reuse_rejects_dynamic_inputs_before_io(self):
        missing=Path("not-a-model.glb")
        for opts in ({"animate":True},{"expression_plan":{}},{"particle_window":{}},{"reuse_static_frames":1}):
            with self.subTest(opts=opts),self.assertRaisesRegex(ValueError,"Static frame reuse"):
                render_glb_character_preview(missing,**{"reuse_static_frames":True,**opts})

    @unittest.skipUnless(shutil.which("blender") and shutil.which("ffmpeg"),"Blender/FFmpeg required")
    def test_actual_static_camera_hold_reuses_identical_frames(self):
        import subprocess
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);asset=p/"asset.glb";sample(asset)
            track=[(0,0,0),(0,0,0),(.1,0,0),(.1,0,0)]
            opts=dict(resolution=(64,64),samples=1,frames=4,fps=24,orbit_degrees=0,camera_target_track=track)
            legacy=render_glb_character_preview(asset,output_path=p/"legacy.mp4",**opts)
            r=render_glb_character_preview(asset,output_path=p/"reuse.mp4",reuse_static_frames=True,**opts)
            def decoded(path):
                return subprocess.check_output(["ffmpeg","-v","error","-i",str(path),"-f","rawvideo","-pix_fmt","rgb24","-"])
            self.assertEqual(decoded(p/"legacy.mp4"),decoded(p/"reuse.mp4"))
            self.assertEqual((legacy["rendered_frames"],r["rendered_frames"],r["reused_static_frames"],r["frames"]),(4,2,2,4))
            self.assertGreaterEqual(r["unique_rgb_frames"],2)

    @unittest.skipUnless(shutil.which("blender") and shutil.which("ffmpeg"),"Blender/FFmpeg required")
    def test_nonconsecutive_static_camera_states_reuse_exact_frames(self):
        import subprocess
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);asset=p/"asset.glb";sample(asset)
            track=[(0,0,0),(.1,0,0),(0,0,0),(.1,0,0)]
            opts=dict(resolution=(64,64),samples=1,frames=4,fps=24,orbit_degrees=0,camera_target_track=track)
            legacy=render_glb_character_preview(asset,output_path=p/"baseline.mp4",**opts)
            r=render_glb_character_preview(asset,output_path=p/"optimized.mp4",reuse_static_frames=True,**opts)
            def decoded(path):
                return subprocess.check_output(["ffmpeg","-v","error","-i",str(path),"-f","rawvideo","-pix_fmt","rgb24","-"])
            self.assertEqual(decoded(p/"baseline.mp4"),decoded(p/"optimized.mp4"))
            self.assertEqual((legacy["rendered_frames"],r["rendered_frames"],r["reused_static_frames"]),(4,2,2))
            self.assertEqual(legacy["validated_png_files"],4)
            self.assertIn(r["validated_png_files"],(2,3,4))
            hold=render_glb_character_preview(asset,frames=2,orbit_degrees=0,reuse_static_frames=True,resolution=(64,64),samples=1)
            self.assertEqual((hold["rendered_frames"],hold["reused_static_frames"]),(1,1))

    def test_png_validation_skips_only_shared_private_inode(self):
        import os
        from PIL import Image
        from video_engine.glb_preview import _validate_preview_pngs
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);a=root/"a.png";b=root/"b.png";c=root/"c.png";bad=root/"bad.png"
            im=Image.new("RGB",(64,64));im.putpixel((0,0),(255,0,0));im.save(a)
            os.link(a,b);shutil.copyfile(a,c)
            base=_validate_preview_pngs([a,b,c],(64,64))
            fast=_validate_preview_pngs([a,b,c],(64,64),reuse_static_frames=True)
            self.assertEqual(base[:2],fast[:2])
            self.assertEqual((base[2],fast[2]),(3,2))
            Image.new("RGB",(64,64)).save(bad)
            with self.assertRaisesRegex(ValueError,"Uniform"):
                _validate_preview_pngs([a,b,bad],(64,64),reuse_static_frames=True)

    def test_denoise_setting_preflight(self):
        for value in (1,"yes",None):
            with self.assertRaisesRegex(ValueError,"denoising"):
                render_glb_character_preview("missing.glb",denoise=value)

    @unittest.skipUnless(shutil.which("blender"),"Blender required")
    def test_cpu_denoise_preserves_geometry_and_sample_budget(self):
        from PIL import Image,ImageChops,ImageStat
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);asset=root/"asset.glb";sample(asset,colored=True)
            reports=[]
            for name,samples,denoise in (("raw",1,False),("clean",1,True),("reference",16,False)):
                reports.append(render_glb_character_preview(asset,output_path=root/(name+".png"),resolution=(64,64),samples=samples,denoise=denoise,lighting_preset="dramatic"))
            with Image.open(root/"reference.png") as ref,Image.open(root/"raw.png") as raw,Image.open(root/"clean.png") as clean:
                mae=lambda img:sum(ImageStat.Stat(ImageChops.difference(img,ref)).mean)/3
                raw_error,clean_error=mae(raw),mae(clean)
                print(f"\nLow-sample reference MAE (raw -> denoised): {raw_error:.5f} -> {clean_error:.5f}")
                self.assertNotEqual(raw.tobytes(),clean.tobytes())
            self.assertEqual((reports[0]["samples"],reports[1]["samples"]),(1,1))
            self.assertTrue(reports[1]["denoise"])
            self.assertEqual(reports[0]["bounds_min"],reports[1]["bounds_min"])
            self.assertEqual(reports[0]["bounds_max"],reports[1]["bounds_max"])
            self.assertEqual(reports[0]["asset_sha256"],reports[1]["asset_sha256"])

    def test_denoise_validates_and_filters_hardlinked_frame_once(self):
        import os
        from PIL import Image,ImageFilter,ImageDraw
        from video_engine.glb_preview import _validate_preview_pngs
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);a=root/"a.png";b=root/"b.png";c=root/"c.png"
            im=Image.new("RGB",(64,64),"black")
            ImageDraw.Draw(im).rectangle((12,12,48,48),fill="white")
            im.putpixel((5,5),(255,0,0));im.save(a)
            expected=im.filter(ImageFilter.MedianFilter(3)).tobytes()
            os.link(a,b);shutil.copyfile(a,c)
            hashes,nbytes,checked=_validate_preview_pngs([a,b,c],(64,64),reuse_static_frames=True,denoise=True)
            self.assertEqual((len(hashes),checked),(1,2))
            self.assertEqual(nbytes,sum(p.stat().st_size for p in (a,b,c)))
            for path in (a,b,c):
                with Image.open(path) as out:self.assertEqual(out.tobytes(),expected)

    @unittest.skipUnless(shutil.which("blender"),"Blender required")
    def test_actual_turnaround_views_share_scale_and_are_distinct(self):
        from PIL import Image
        from video_engine.glb_preview import plan_fixed_shot_camera_scale
        box=[[-1,-1,-1],[1,1,1]]
        views=("front","side","back")
        jobs=[{"frames":1,"camera_view":v,"orbit_degrees":0} for v in views]
        scale=plan_fixed_shot_camera_scale(box,jobs,resolution=(64,64),margin=.1)["camera_ortho_scale"]
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);asset=root/"asset.glb";sample(asset,colored=True)
            hashes=set()
            for v in views:
                png=root/(v+".png")
                r=render_glb_character_preview(asset,output_path=png,resolution=(64,64),samples=1,camera_view=v,camera_bounds=box,camera_ortho_scale=scale,camera_min_margin=.1)
                self.assertEqual(r["camera_view"],v)
                self.assertGreaterEqual(r["camera_coverage"]["min_margin"],.1)
                with Image.open(png) as img: hashes.add(hashlib.sha256(img.tobytes()).hexdigest())
            self.assertEqual(len(hashes),3)
            print("Turnaround: 3 distinct decoded views, one shared framing scale")
        with self.assertRaisesRegex(ValueError,"camera view"):
            render_glb_character_preview("missing.glb",camera_view="invalid")

    @unittest.skipUnless(shutil.which("blender"),"Blender required")
    def test_ground_stage_preserves_imported_geometry_and_framing(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);asset=root/"asset.glb";sample(asset,colored=True)
            base=render_glb_character_preview(asset,output_path=root/"base.png",resolution=(64,64),samples=1,camera_view="front")
            stage=render_glb_character_preview(asset,output_path=root/"stage.png",resolution=(64,64),samples=1,camera_view="front",ground_plane_z=base["bounds_min"][2])
            for key in ("bounds_min","bounds_max","vertices","mesh_objects","camera_ortho_scale","asset_sha256"):
                self.assertEqual(base[key],stage[key])
            self.assertEqual(stage["ground_plane_z"],base["bounds_min"][2])
            with Image.open(root/"base.png") as a, Image.open(root/"stage.png") as b:
                self.assertNotEqual(a.tobytes(),b.tobytes())
            print("Ground stage: unchanged character bounds and one different rendered stage image")
        for invalid in (True,float("inf"),1e6):
            with self.assertRaisesRegex(ValueError,"ground plane"):
                render_glb_character_preview("missing.glb",ground_plane_z=invalid)

    def test_alpha_png_denoise_keeps_silhouette_and_rejects_fake_alpha(self):
        from PIL import Image,ImageDraw
        from video_engine.glb_preview import _validate_preview_pngs
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"alpha.png"
            im=Image.new("RGBA",(32,32),(0,0,0,0));draw=ImageDraw.Draw(im)
            draw.rectangle((7,7,24,24),fill=(120,40,60,255))
            im.putpixel((7,7),(210,80,90,127));im.putpixel((15,15),(255,255,255,255));im.save(p)
            _validate_preview_pngs([p],im.size,denoise=True,transparent_background=True)
            with Image.open(p) as clean:
                self.assertEqual(clean.mode,"RGBA")
                self.assertEqual(clean.getchannel("A").tobytes(),im.getchannel("A").tobytes())
                self.assertEqual(clean.getpixel((7,7)),im.getpixel((7,7)))
                self.assertEqual(clean.getpixel((8,7)),im.getpixel((8,7)))
                self.assertEqual(clean.getpixel((15,15)),(120,40,60,255))
            for image in (Image.new("RGB",im.size),Image.new("RGBA",im.size,(0,0,0,0)),Image.new("RGBA",im.size,(30,60,90,255))):
                image.save(p)
                with self.assertRaisesRegex(ValueError,"transparent"):
                    _validate_preview_pngs([p],im.size,transparent_background=True)

    def test_transparent_png_preflight(self):
        for opts in ({"transparent_background":1},{"transparent_background":True,"frames":2},{"transparent_background":True,"ground_plane_z":0}):
            with self.assertRaisesRegex(ValueError,"Transparent preview"):
                render_glb_character_preview("missing.glb",**opts)

    @unittest.skipUnless(shutil.which("blender"),"Blender required")
    def test_actual_transparent_character_png(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);asset=root/"asset.glb";sample(asset,colored=True)
            out=root/"alpha.png"
            r=render_glb_character_preview(asset,output_path=out,resolution=(64,64),samples=2,transparent_background=True,denoise=True)
            self.assertEqual(r["status"],"pass");self.assertTrue(r["transparent_background"])
            with Image.open(out) as image:
                self.assertEqual(image.mode,"RGBA")
                self.assertEqual(image.getchannel("A").getextrema(),(0,255))
                self.assertGreater(sum(image.getchannel("A").histogram()[1:]),100)
