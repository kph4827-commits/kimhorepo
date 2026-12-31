import gc,statistics,timeit,tracemalloc
from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
from video_engine.story_scene_contract import build_frame_scene_contract
from video_engine.story_character_assets import build_scene_character_asset_plan
from video_engine.story_gpu_dispatch import build_scene_gpu_dispatch
from video_engine.story_animation_transport import compile_compact_scene_asset_animation
from video_engine.story_gpu_motion import _commands
names=tuple('Hero'+str(i) for i in range(24))
c=build_frame_scene_contract(names,[Scene(Shot('shot'+str(i),8),names) for i in range(12)],fps=24)
designs={r['id']:{'prompt':r['name']+' original hero','outfit':'coat','model_id':'kimho-procedural-3d','dimension':'3d'} for r in c['characters']}
assets=build_scene_character_asset_plan(c,designs)
dispatch=build_scene_gpu_dispatch(c,resolution=(4,4),max_frames_per_dispatch=12)
key,digest='a'*64,'b'*64
timing={key:{'schema_version':1,'unique_time_accessors':1,'time_keys_checked':2,'clips':[{'start_seconds':0.0,'end_seconds':8.0}],'asset_sha256':digest}}
profiles={aid:{key:digest} for aid in assets['assets']}
bindings={s['id']:{cid:{'asset_key':key,'animation_offset_frames':0} for cid in s['character_ids']} for s in c['scenes']}
compact=compile_compact_scene_asset_animation(c,assets,dispatch,animation_bindings=bindings,animation_asset_timing=timing,design_motion_profiles=profiles)
def run(): return _commands(compact,dispatch,32,32*1024*1024,65536)
assert len(run())==192
measure=[]
for _ in range(5):
    gc.collect();tracemalloc.start()
    keep=run()
    current,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
    measure.append(peak);del keep
print('jobs',len(dispatch['render_plan']['jobs']),'bindings',len(dispatch['render_plan']['jobs'])*len(names),'median_peak_bytes',statistics.median(measure),'median_ms',round(statistics.median(timeit.repeat(run,number=20,repeat=5))/20*1000,3))
