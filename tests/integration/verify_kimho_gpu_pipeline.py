"""Cross-role 157 smoke: C99 ALU -> bounded grid -> story motion -> tensor -> raster -> real MP4.

Run with the five role source roots and prior engine modules on PYTHONPATH.
The story uses synthetic verified-shape motion metadata; it does not load GLBs
or infer a real character. All generated binaries and video are temporary.
"""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
import struct
import subprocess
import tracemalloc
from PIL import Image
from video_engine.kimho_gpu_core import NativeU32Core,execute_u32,encode_instruction,execute_program_u32
from video_engine.kimho_gpu_scheduler import dispatch_u32_grid,dispatch_u32_program_grid,contiguous_u32_transactions
from video_engine.kimho_gpu_tensor import matmul_i8_requantized,NativeI8TileBackend
from video_engine.kimho_gpu_raster import rasterize_tiles
from video_engine.kimho_gpu_camera import project_camera_triangles
from video_engine.story_gpu_motion_simt import SimtMotionBackend
from video_engine.story_gpu_motion import iter_motion_gpu_buffers,iter_motion_gpu_commands
from video_engine.story_gpu_motion_batch import iter_motion_gpu_batch_buffers
from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
from video_engine.story_scene_contract import build_frame_scene_contract
from video_engine.story_character_assets import build_scene_character_asset_plan
from video_engine.story_gpu_dispatch import build_scene_gpu_dispatch
from video_engine.story_animation_transport import compile_compact_scene_asset_animation
from video_engine.encode import encode_mp4
from video_engine.decoded_quality import validate_render_delivery

def motion_fixture():
    contract=build_frame_scene_contract(["Aster","Ember"],[Scene(Shot("duel",1),("Aster","Ember"))],fps=24)
    ids=contract["scenes"][0]["character_ids"];sid=contract["scenes"][0]["id"]
    descriptions={cid:{"prompt":"Original test robot "+str(i),"outfit":"armor","model_id":"kimho-procedural-3d","dimension":"3d"}
                  for i,cid in enumerate(ids)}
    assets=build_scene_character_asset_plan(contract,descriptions)
    dispatch=build_scene_gpu_dispatch(contract,resolution=(64,64),max_frames_per_dispatch=11)
    key,digest="a"*64,"b"*64
    timing={key:{"schema_version":1,"unique_time_accessors":1,"time_keys_checked":2,
        "clips":[{"start_seconds":0.0,"end_seconds":3.0}],"asset_sha256":digest}}
    bindings={sid:{cid:{"asset_key":key,"animation_offset_frames":i*20} for i,cid in enumerate(ids)}}
    profiles={aid:{key:digest} for aid in assets["assets"]}
    compact=compile_compact_scene_asset_animation(contract,assets,dispatch,animation_bindings=bindings,
        animation_asset_timing=timing,design_motion_profiles=profiles)
    return compact,dispatch

def memory_bench(native):
    n=16385
    def ops(i):return i,i*3
    def materialized():
        a=[i for i in range(n)];b=[i*3 for i in range(n)]
        return dispatch_u32_grid("add",n,lambda i:(a[i],b[i]),executor=native,lanes=128,workers=1).buffer
    def streamed():
        return dispatch_u32_grid("add",n,ops,executor=native,lanes=128,workers=1).buffer
    def measure(fn):
        tracemalloc.start();start=perf_counter()
        result=fn();elapsed=perf_counter()-start;_,peak=tracemalloc.get_traced_memory()
        tracemalloc.stop();return result,peak,elapsed
    a,base,t0=measure(materialized);b,now,t1=measure(streamed)
    assert a==b and now<base
    threaded=dispatch_u32_grid("add",n,ops,executor=native,lanes=128,workers=4)
    assert threaded.buffer==a and threaded.max_inflight==4
    print("Actual allocation peak bytes:",base,"->",now,"reduction %.1f%%"%(100*(base-now)/base),
        "equal output bytes",len(a),"1-worker seconds (materialized/generated)",round(t0,4),round(t1,4),
        "4-worker exact parity",threaded.plan.groups,"groups, max pending",threaded.max_inflight,
        "modeled 64-byte contiguous lines",contiguous_u32_transactions(n),flush=True)

def run(core_source,tensor_source=None):
    start=perf_counter()
    with TemporaryDirectory() as d:
        root=Path(d);lib=root/"core.so"
        subprocess.run(["cc","-std=c99","-O2","-Wall","-Wextra","-Werror","-shared","-fPIC",str(core_source),"-o",str(lib)],check=True)
        native=NativeU32Core(lib)
        tensor_backend=None
        if tensor_source is not None:
            tlib=root/"tensor.so"
            subprocess.run(["cc","-std=c99","-O2","-Wall","-Wextra","-Werror","-shared","-fPIC",str(tensor_source),"-o",str(tlib)],check=True)
            tensor_backend=NativeI8TileBackend(tlib)
        selected=lambda w,b,output_register,mask:native.execute_program_selected(w,b,output_register=output_register,mask=mask,verify=False)
        prog=[encode_instruction("add",2,0,1),encode_instruction("mul",2,2,1),encode_instruction("xor",3,2,0)]
        registers=[(2,10),(3,20),(99,98),(77,76)]+[(0,0)]*4
        assert execute_program_u32(prog,registers,mask=(1,0),executor=native)==execute_program_u32(prog,registers,mask=(1,0))
        compact,dispatch=motion_fixture()
        backend=SimtMotionBackend(native,verifier=execute_u32,workers=2,
            selected_executor=selected,program_dispatcher=dispatch_u32_program_grid,program_verifier=execute_program_u32)
        rows=list(iter_motion_gpu_batch_buffers(compact,dispatch,lanes=8,submit_batch=backend.submit_batch,max_batch_jobs=3))
        reference=list(iter_motion_gpu_buffers(compact,dispatch,lanes=8))
        assert [r["buffer"] for r in rows]==[r["buffer"] for r in reference]
        values=struct.unpack("<48I",b"".join(r["buffer"] for r in rows))
        assert values==tuple(x for f in range(24) for x in (f,f+20))
        print("Native story motion:",backend.last_stats,flush=True)
        # Reuse a longer story command for two shorter prefixes, without
        # changing the existing scene-batch format or output order.
        cmd=next(iter_motion_gpu_commands(compact,dispatch,lanes=8))
        def prefix(frames):
            n=len(cmd["offsets"])*frames
            return dict(cmd,frames=frames,active_invocations=n,output_bytes=n*4,
                        group_counts=[(n+7)//8,1,1])
        requests=[prefix(2),prefix(11),prefix(1)]
        pref=SimtMotionBackend(native,verifier=execute_u32,workers=2,reuse_prefix=True,
            selected_executor=selected,program_dispatcher=dispatch_u32_program_grid,program_verifier=execute_program_u32)
        assert pref.submit_batch(requests)==backend.submit_batch(requests)
        assert pref.last_stats.reused_commands==2
        print("Story prefix integration:",pref.last_stats,flush=True)
        # Fused program maps each motion index to x=v+8 in one workgroup run.
        code=[encode_instruction("add",3,0,1),encode_instruction("mul",4,3,2),encode_instruction("shr",5,4,6)]
        mapped=dispatch_u32_program_grid(code,len(values),lambda i:(values[i],8,2,0,0,0,1,0),
            selected_executor=selected,
            verifier=execute_program_u32,output_register=5,lanes=8,workers=2)
        xs=struct.unpack("<48I",mapped.buffer)
        assert xs==tuple(v+8 for v in values)
        print("Fused program integration:",mapped.plan.groups,"groups,",mapped.plan.output_bytes,"bytes",flush=True)
        out_frames=[];unique=set();candidates=coverage=skipped=executed=projected=0
        for frame in range(24):
            v0,v1=values[2*frame:2*frame+2]
            # Quantized linear coordinate transform by the independent tensor kernel.
            tensor=matmul_i8_requantized(bytes((v0,1,v1,1)),bytes((1,0,0,8,12,0)),
                m=2,k=2,n=3,tile_rows=1,tile_columns=1,shift=0,skip_zero_tiles=True,submit_tile=tensor_backend)
            x0,y0,z0,x1,y1,z1=struct.unpack("6b",tensor.buffer)
            assert (x0,x1)==xs[2*frame:2*frame+2] and (z0,y0,z1,y1)==(0,12,0,12)
            skipped+=tensor.skipped_tiles;executed+=tensor.tile_calls
            world=[]
            for x,y,color,z in ((x0,y0+10,(60,210,250),3.5+frame/100),(x1,y1+28,(245,138,35),4.5-frame/100)):
                # Actual camera-space quad corners at different depths, tilted
                # in depth rather than a screen-space rectangle.
                cx=(x-32)/12;cy=(32-y)/12
                p=[(cx+dx,cy+dy,z+dz) for dx,dy,dz in ((-.35,.45,-.15),(.35,.45,.15),(.35,-.45,.15),(-.35,-.45,-.15))]
                dark=tuple(c//2 for c in color);bright=tuple(min(255,c+24) for c in color)
                world.extend(({"vertices":[p[0],p[1],p[2]],"vertex_rgb":[dark,color,bright]},
                              {"vertices":[p[0],p[2],p[3]],"vertex_rgb":[dark,bright,color]}))
            camera=project_camera_triangles(world,64,64,fov_y=75,near=1,far=10)
            triangles=camera.triangles;projected+=len(triangles)
            r=rasterize_tiles(triangles,64,64,background=(32,42,56))
            assert r.depth_writes>0 and r.covered_samples>0
            if frame==0:
                depth=rasterize_tiles(triangles,64,64,depth_only=True)
                assert depth.rgb==b"" and depth.depth_u32le==r.depth_u32le
            candidates+=r.candidate_pixels;coverage+=r.covered_samples
            unique.add(r.rgb)
            out_frames.append(Image.frombytes("RGB",(64,64),r.rgb).convert("RGBA").tobytes())
        assert len(unique)==24 and skipped==48
        print("Tensor integration:",executed,"verified tiles",("native C99" if tensor_backend else "Python"),skipped,"zero tiles skipped; depth-only parity verified",flush=True)
        print("3D perspective integration:",projected,"projected tilted camera-space triangles across 24 frames",flush=True)
        mp4=root/"compute_preview.mp4";assert encode_mp4(out_frames,mp4,64,64,24)==24
        check=validate_render_delivery(mp4,width=64,height=64,frames=24,fps=24,
                        max_dark_fraction=0,max_flicker_candidates=24,max_longest_static_pairs=0,
                        dark_span_limit=8,max_dark_run_frames=0)
        assert check["passed"],check["reasons"]
        print("Raster/encode: 24 distinct 64x64 frames, 24fps, candidate pixels",candidates,
              "covered samples",coverage,"MP4 bytes",mp4.stat().st_size,"dark spans",check["inspection"]["luminance"]["dark_spans"],flush=True)
        memory_bench(native)
    print("Cross-role integration seconds %.3f"%(perf_counter()-start),flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--core-source",type=Path,required=True);p.add_argument("--tensor-source",type=Path);args=p.parse_args();run(args.core_source,args.tensor_source)
