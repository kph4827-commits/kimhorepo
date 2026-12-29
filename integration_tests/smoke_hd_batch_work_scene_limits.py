"""Verified multi-shot Full HD cache assembly, nonmusical cue timing and AAC mux."""
import json,tempfile,time,wave,struct,random
from pathlib import Path
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs,recommend_scene_render_profile,summarize_scene_job_timeline,plan_scene_audio_cues,scene_audio_windows,scene_review_windows
from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
from video_engine.arm_ik3d import arm_motion_contract,pack_motion_contract,reverse_arm_motion,join_arm_motion,slice_arm_motion,plan_segmented_motion_effect_cues,mirror_arm_motion,rotate_arm_motion,segmented_motion_speed_report,unpack_motion_contract
from video_engine.render_job_cache import materialize_scene_jobs,plan_scene_jobs,assemble_cached_scene_jobs,mux_verified_scene_audio,mix_pcm_scene_cues,materialize_scene_audio_mix
from video_engine.blender_smoke import render_blender_motion_smoke,recommend_motion_preview_samples,recommend_motion_batch_samples
from video_engine.decoded_quality import validate_render_delivery,compare_encoded_mp4,inspect_audio_cue_energy,compare_audio_waveform
start=time.monotonic()
width,height,fps,frames,n=1920,1080,24,48,4
pixels=width*height;raw=frames*pixels*3
story=build_frame_scene_contract(["original_robot"],[Scene(Shot("gesture",24/fps,"wide"),("original_robot",)),Scene(Shot("reaction",24/fps,"medium"),("original_robot",))])
profile=recommend_scene_render_profile(story,max_frames_per_job=n,min_frames_per_job=2,max_samples=2,max_job_raw_rgb_bytes=n*pixels*3,max_job_pixel_samples=n*pixels*2,max_total_pixel_samples=frames*pixels*2)
assert profile["resolution"]==[width,height] and profile["samples"]==2
samples=profile["samples"]
jobs=scene_render_jobs(story,max_frames_per_job=n,min_frames_per_job=2,resolution=(width,height),samples=samples,max_job_raw_rgb_bytes=profile["peak_job_raw_rgb_bytes"],max_job_pixel_samples=profile["peak_job_pixel_samples"],max_total_raw_rgb_bytes=profile["raw_rgb_bytes"],max_total_pixel_samples=profile["pixel_samples"])
timeline=summarize_scene_job_timeline(jobs)
assert timeline["job_frames"]==[4]*12 and timeline["scene_cut_boundaries"]==[24]
clip=pack_motion_contract(arm_motion_contract((.61,0,1.65),[(1.1,0,.8),(.75,.4,1.0),(.45,.75,1.1),(.75,.4,1.0)],(0,0,1),fps=fps,steps_per_segment=1,upper=.6,lower=.6,easing="sine"))
recommendation=recommend_motion_preview_samples(frames=4,fps=fps,motion=unpack_motion_contract(clip),resolution=(width,height),target_samples=4,min_samples=2,max_rendered_pixel_samples=3*pixels*2,reuse_static_frames=True,reuse_repeated_frames=True)
assert recommendation["samples"]==samples==2 and recommendation["planned_rendered_frames"]==3
clip_b=rotate_arm_motion(clip,axis="z",degrees=15,origin=(.61,0,1.65))
clip_c=pack_motion_contract(arm_motion_contract((.61,0,1.65),[(1.1,0,.8),(.75,.4,1.0),(.45,.75,1.1),(.60,.5,1.05)],(0,0,1),fps=fps,steps_per_segment=1,upper=.6,lower=.6,easing="sine"))
motion=join_arm_motion([clip]*5+[clip_c]+[clip_b]*6,max_frames=frames,require_continuity=False)
assert slice_arm_motion(motion,0,4)!=slice_arm_motion(motion,24,28)
assert len(motion["pose_rows"])==frames and slice_arm_motion(motion,0,4)==slice_arm_motion(motion,4,8)
motion["secondary_rows"]=mirror_arm_motion(motion)["pose_rows"]
review=scene_review_windows(jobs);motion_windows=[(w["start_frame"],w["end_frame_exclusive"]) for w in review["windows"]]
speeds=segmented_motion_speed_report(motion,motion_windows,max_speed=40,min_path_length=.1,scene_limits={24:{"max_speed":25}})
batch_budget=10*pixels*samples
expanded=unpack_motion_contract(motion)
clips=[dict(motion=dict(schema_version=1,fps=fps,poses=expanded["poses"][a:b],secondary_poses=expanded["secondary_poses"][a:b]),camera=camera) for a,b,camera in ((0,4,"wide"),(20,24,"wide"),(24,28,"medium"))]
batch_samples=recommend_motion_batch_samples(clips,resolution=(width,height),target_samples=4,min_samples=2,max_rendered_pixel_samples=batch_budget,reuse_static_frames=True,reuse_repeated_frames=True)
assert batch_samples["job_rendered_frames"]==[3,4,3] and batch_samples["samples"]==samples
batch_plan=plan_scene_jobs("round17",jobs,motion,resolution=(width,height),samples=samples,max_raw_rgb_bytes=profile["peak_job_raw_rgb_bytes"],max_pixel_samples=profile["peak_job_pixel_samples"],reuse_static_frames=True,reuse_repeated_frames=True,include_render_work=True,max_unique_rendered_pixel_samples=batch_budget)
assert batch_plan["unique_jobs"]==3 and batch_plan["unique_rendered_frames"]==10 and batch_plan["unique_rendered_pixel_samples"]==batch_budget
assert speeds["passed"]
reports=[]
def render(**kw):
    t=time.monotonic()
    r=render_blender_motion_smoke(**kw,timeout=120)
    reports.append({"camera":kw["camera"],"elapsed":round(time.monotonic()-t,3),"rendered":r["rendered_frames"],"denoised":r["denoised_unique_frames"],"pixel_samples":r["planned_rendered_pixel_samples"]})
    return r
with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    results=materialize_scene_jobs(root/"cache","round17",jobs,motion,resolution=(width,height),samples=samples,max_raw_rgb_bytes=profile["peak_job_raw_rgb_bytes"],max_pixel_samples=profile["peak_job_pixel_samples"],max_total_pixel_samples=profile["pixel_samples"],renderer=render,reuse_static_frames=True,reuse_repeated_frames=True,bilateral_sigma=35,bilateral_stripe_rows=16,postprocess_png_compression=1,surface_style="matte_ceramic",edge_bevel=.06,lighting="studio",camera_scale=1.1,camera_shift=(.02,-.02),exposure_ev=.25,light_energy_scale=1.1,light_size_scale=1.2,max_rendered_frames=4,max_rendered_pixel_samples=4*pixels*samples,max_unique_rendered_pixel_samples=batch_budget,max_bounces=2,encode_preset="ultrafast",crf=18,reuse_verified_jobs=True)
    assert [r["cache_hit"] for r in results]==[False]+[True]*4+[False,False]+[True]*5 and len(reports)==3
    t=time.monotonic()
    result=assemble_cached_scene_jobs(results,jobs,root/"assembled.mp4")
    assembly_s=round(time.monotonic()-t,3)
    events=plan_segmented_motion_effect_cues(motion,motion_windows,reference_speed=30.,duration_frames=3,fade_in_frames=1,fade_out_frames=1,min_speed=.1,min_gap_frames=24,pan_extent=1.5,timing_offset_frames=1)["events"]
    assert len(events)==4 and events[0]["pan_milli"]!=events[1]["pan_milli"]
    for i,event in enumerate(events):event["source_start_sample"]=i*2000
    cues=plan_scene_audio_cues(jobs,events,max_overlap=2,include_mix_stats=True,scene_gain_milli={jobs[0]['scene_id']:800},reject_cross_scene_cues=True)
    assert cues["mix_stats"]["max_overlap"]==2
    windows=scene_audio_windows(jobs,cues);assert len(windows["scenes"])==2 and all(len(w["cues"])==2 for w in windows["scenes"])
    rng=random.Random(42);src=root/"effect.wav"
    # Local non-musical diagnostic noise; reuse one fixture for both arms.
    n=max(c["source_start_sample"]+c["samples"] for c in cues["cues"]);pcm=[int(rng.uniform(-5000,5000)) for _ in range(n)]
    with wave.open(str(src),"wb") as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(cues["sample_rate"]);w.writeframes(struct.pack("<"+"h"*len(pcm),*pcm))
    entry=materialize_scene_audio_mix(root/"audio_cache","round17",cues,{"motion_effect":src},block_samples=1024,channels=2,require_provenance=True)
    hit=materialize_scene_audio_mix(root/"audio_cache","round17",cues,{"motion_effect":src},block_samples=1024,channels=2,cache_only=True,require_provenance=True)
    assert not entry["cache_hit"] and hit["cache_hit"] and entry["path"]==hit["path"]
    wav=entry["path"];mixed=entry["mix_report"]
    uncached=mix_pcm_scene_cues(cues,{"motion_effect":src},root/"uncached.wav",block_samples=1024,max_cached_pcm_bytes=0,channels=2,skip_silent_blocks=False)
    assert mixed["clipped_samples"]==0 and wav.read_bytes()==Path(uncached["path"]).read_bytes() and mixed["read_source_samples"]==12000 and uncached["read_source_samples"]==24000
    t=time.monotonic()
    mux=mux_verified_scene_audio(result["path"],wav,root/"delivery.mp4",frames=frames,fps=fps)
    mux_s=round(time.monotonic()-t,3)
    delivery=validate_render_delivery(mux["path"],width=width,height=height,frames=frames,fps=fps,max_flicker_candidates=frames-1,max_longest_static_pairs=0,max_decoded_rgb_bytes=raw,seam_boundaries=timeline["continuation_boundaries"],max_seam_change=.12,av_tolerance_ms=25)
    assert delivery["passed"],delivery["reasons"]
    energy=inspect_audio_cue_energy(mux["path"],[(x["start_sample"],x["end_sample_exclusive"]) for x in cues["cues"]],sample_rate=cues["sample_rate"],total_samples=cues["total_samples"],cue_rms_limits=[(50,10000)]*len(cues['cues']),max_peak_abs=20000,max_outside_rms=1000,channels=2,activity_threshold=250,edge_tolerance_samples=1000,edge_search_samples=2000)
    assert energy["passed"],energy
    waveform=compare_audio_waveform(mux["path"],wav,sample_rate=cues["sample_rate"],total_samples=cues["total_samples"],channels=2,max_rms_error=3000,min_similarity=.45,segment_windows=[(w["start_sample"],w["end_sample_exclusive"]) for w in review["windows"]],min_segment_similarity=.45,max_segment_rms_error=3000,segment_limits=[{},{"min_similarity":.55}])
    assert waveform["passed"],waveform
    comparison=compare_encoded_mp4(mux["path"],result["path"],require_timing_match=True,max_frames=frames,max_decoded_rgb_bytes=2*raw,exact_prefilter=True,min_exact_frame_fraction=1.0)
    assert comparison["passed"],comparison
    print(json.dumps({"status":"pass","resolution":[width,height],"frames":frames,"fps":fps,"codec":delivery["inspection"]["codec"],"timeline":timeline,"cache_hits":[r["cache_hit"] for r in results],"reports":reports,"rendered_frames":sum(r["rendered"] for r in reports),"rendered_pixel_samples":sum(r["pixel_samples"] for r in reports),"output_pixel_samples":profile["pixel_samples"],"assembly_mode":result["mode"],"assembly_seconds":assembly_s,"mux_seconds":mux_s,"mux_mode":mux["mode"],"av_alignment":mux["av_alignment"],"mux_bytes":mux["output_bytes"],"audio_samples":cues["total_samples"],"cue_frames":[x["start_frame"] for x in cues["cues"]],"mix_stats":cues["mix_stats"],"mixed":mixed,"audio_cache_hit":hit["cache_hit"],"provenance_verified":bool(hit["manifest"].get("provenance")),"sample_recommendation":recommendation,"batch_samples":batch_samples,"batch_plan":batch_plan,"motion_quality":speeds,"waveform":waveform,"scene_audio_windows":windows,"uncached_read_samples":uncached["read_source_samples"],"baseline_mixed_blocks":uncached["mixed_blocks"],"gains":[c["gain_milli"] for c in cues["cues"]],"pans":[c["pan_milli"] for c in cues["cues"]],"energy":energy,"comparison_passed":comparison["passed"],"output_bytes":result["output_bytes"],"seams":delivery["inspection"]["seams"],"candidate_cuts":delivery["inspection"]["quality"]["candidate_cuts"],"processed_rgb_bytes":delivery["inspection"]["processed_rgb_bytes"],"elapsed":round(time.monotonic()-start,3)},ensure_ascii=False))
