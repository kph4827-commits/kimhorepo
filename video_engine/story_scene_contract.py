"""Versioned JSON-ready storyboard contract for downstream 3D consumers."""
from hashlib import sha256
from .story_continuity import (_compile_story, _bounded_tuple, _valid_text,
                               _MAX_CHARACTERS, _MAX_SCENES, _MAX_FACTS, _MAX_TEXT_CHARS)

def _id(kind,text):
    return kind+"_"+sha256(text.encode("utf-8")).hexdigest()[:24]

def build_scene_contract(characters,scenes,initial_facts=(),*,include_fact_trace=False):
    """Validate continuity using existing engine; emit stable IDs and absolute shot times.
    Unknown dialogue intervals remain null rather than guessing.
    No geometry, motion, voice or renderer is generated here.
    Optional trace stores initial facts once and scene deltas, not full copies.
    """
    if type(include_fact_trace) is not bool:raise ValueError("Invalid fact trace option")
    if include_fact_trace:initial_facts=_bounded_tuple(initial_facts,_MAX_FACTS,"Initial fact")
    characters=_bounded_tuple(characters,_MAX_CHARACTERS,"Character")
    scenes=_bounded_tuple(scenes,_MAX_SCENES,"Scene")
    story,timings=_compile_story(characters,scenes,initial_facts,collect_timing=True)
    cast_map={c:_id("character",c) for c in characters}
    timeline=[];start=0.
    for scene,intervals in zip(scenes,timings):
        shot=scene.shot
        sid=_id("scene",shot.name);dialogue=[]
        for i,line in enumerate(scene.dialogue):
            bounds=intervals[i] if intervals is not None else None
            dialogue.append({"id":_id("cue",sid+":"+str(i)),"character_id":cast_map[line.speaker],
                             "text":line.text,"start_seconds":start+bounds[0] if bounds else None,
                             "end_seconds":start+bounds[1] if bounds else None})
        end=start+shot.seconds
        timeline.append({"id":sid,"name":shot.name,"start_seconds":start,"end_seconds":end,
                         "camera":shot.camera,"transition":shot.transition,
                         "character_ids":[cast_map[c] for c in scene.cast],
                         "requires":dict(scene.requires),"updates":dict(scene.updates),"dialogue":dialogue})
        if scene.clears:timeline[-1]["clears"]=list(scene.clears)
        start=end
    result={"schema_version":1,"type":"kimho_scene_contract","duration_seconds":story.duration,
            "characters":[{"id":cast_map[c],"name":c} for c in characters],
            "scenes":timeline,"final_facts":dict(story.final_facts)}
    if include_fact_trace:result["initial_facts"]=dict(initial_facts)
    return result

def replay_scene_fact_trace(contract,*,scene_ids=None,fact_keys=None,max_snapshot_entries=4096):
    """Verify the complete exported fact trace and snapshot only selected scenes/keys.

    Returned before/after maps are independent and ordered by the authored
    scene sequence. Missing keys are omitted, including explicit clears.
    This is contract verification, not geometric or visual consistency.
    """
    if not isinstance(contract,dict) or type(contract.get("schema_version")) is not int or contract["schema_version"]!=1 or contract.get("type")!="kimho_scene_contract":
        raise ValueError("Invalid scene fact contract")
    if type(max_snapshot_entries) is not int or not 1<=max_snapshot_entries<=65536:
        raise ValueError("Invalid fact snapshot budget")
    # Export may repeat initial/updated values in final_facts; allow that
    # second copy, while bounding the total external trace text inspected.
    text_chars=0
    def charge(count):
        nonlocal text_chars
        text_chars+=count
        if text_chars>2*_MAX_TEXT_CHARS:raise ValueError("Fact trace text budget exceeded")
    def facts(value):
        if not isinstance(value,dict) or len(value)>4096:
            raise ValueError("Invalid fact trace mapping")
        for k,v in value.items():
            if not _valid_text(k,256) or not _valid_text(v,4096):raise ValueError("Invalid fact trace mapping")
            charge(len(k)+len(v))
        return value
    def selection(value,limit,label):
        if value is None:return None
        if not isinstance(value,(list,tuple)) or not 1<=len(value)<=limit or any(not _valid_text(v,256) for v in value) or len(set(value))!=len(value):
            raise ValueError("Invalid "+label+" selection")
        return set(value)
    wanted=selection(scene_ids,512,"scene");keys=selection(fact_keys,128,"fact")
    state=dict(facts(contract.get("initial_facts")));final=facts(contract.get("final_facts"))
    scenes=contract.get("scenes")
    if not isinstance(scenes,list) or not 1<=len(scenes)<=512:raise ValueError("Invalid fact trace scenes")
    seen=set();snapshots=[];copied=0;delta_count=0
    def snapshot():
        nonlocal copied
        selected=state.keys() if keys is None else (k for k in sorted(keys) if k in state)
        result={}
        for k in selected:
            copied+=1
            if copied>max_snapshot_entries:raise ValueError("Fact snapshot budget exceeded")
            result[k]=state[k]
        return result
    for row in scenes:
        sid=row.get("id") if isinstance(row,dict) else None
        if not _valid_text(sid,256) or sid in seen:raise ValueError("Invalid fact trace scene identity")
        seen.add(sid)
        required=facts(row.get("requires"));updates=facts(row.get("updates"));clears=row.get("clears",[])
        if not isinstance(clears,list) or len(clears)>4096 or any(not _valid_text(k,256) for k in clears) or len(set(clears))!=len(clears):
            raise ValueError("Invalid fact trace clears")
        charge(sum(map(len,clears)))
        delta_count+=len(required)+len(updates)+len(clears)
        if delta_count>32768:raise ValueError("Fact trace delta budget exceeded")
        if any(state.get(k)!=v for k,v in required.items()) or any(k not in state or k in updates for k in clears):
            raise ValueError("Fact trace continuity mismatch: "+sid)
        take=wanted is None or sid in wanted
        before=snapshot() if take else None
        for k in clears:del state[k]
        state.update(updates)
        if len(state)>4096:raise ValueError("Fact trace state budget exceeded")
        if take:snapshots.append({"scene_id":sid,"before":before,"after":snapshot()})
    if wanted is not None and not wanted<=seen:raise ValueError("Unknown fact trace scene")
    if state!=final:raise ValueError("Fact trace final state mismatch")
    return {"schema_version":1,"type":"kimho_scene_fact_states","scenes_checked":len(seen),"snapshot_entries":copied,"scenes":snapshots}


def build_character_generation_requests(contract,designs,*,project_seed=0,reference_paths=None,reference_fingerprints=None,local_glb_assets=None):
    """Return portable per-ID character requests for the materialization adapter.

    All used characters must have an authored original design prompt. Stable
    seed derives from project seed and character ID, not scene or list order.
    Local GLB version-1 adapter metadata can identify an authorized existing
    asset by fingerprint/profile, with an optional local path for materialization.
    No images/models are generated or downloaded here.
    """
    import re
    if type(project_seed) is not int or not 0<=project_seed<2**32:raise ValueError("Invalid character project seed")
    if not isinstance(contract,dict) or contract.get("schema_version")!=1 or contract.get("type")!="kimho_scene_contract" or not isinstance(designs,dict):
        raise ValueError("Invalid character design contract")
    chars=contract.get("characters");scenes=contract.get("scenes")
    if not isinstance(chars,list) or len(chars)>128 or not isinstance(scenes,list) or not 1<=len(scenes)<=512:raise ValueError("Invalid character design bounds")
    declared=set()
    for char in chars:
        cid=char.get("id") if isinstance(char,dict) else None
        if not isinstance(cid,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}",cid) or cid in declared:raise ValueError("Invalid character design identity")
        declared.add(cid)
    used=set()
    for scene in scenes:
        cast=scene.get("character_ids") if isinstance(scene,dict) else None
        if not isinstance(cast,list) or len(cast)>len(declared) or any(not isinstance(cid,str) or cid not in declared for cid in cast) or len(set(cast))!=len(cast):raise ValueError("Invalid scene design cast")
        used.update(cast)
    if set(designs)!=used:raise ValueError("Missing or unexpected character design")
    if reference_paths is not None and (not isinstance(reference_paths,dict) or reference_paths.keys()-used or
        any(not isinstance(v,str) or not 1<=len(v.strip())<=4096 or "\0" in v for v in reference_paths.values())):
        raise ValueError("Invalid local character reference mapping")
    references=reference_paths or {}
    fingerprints=reference_fingerprints or {}
    if reference_fingerprints is not None and (not isinstance(reference_fingerprints,dict) or reference_fingerprints.keys()-references.keys()):
        raise ValueError("Invalid character reference fingerprint mapping")
    for fp in fingerprints.values():
        if not isinstance(fp,dict) or set(fp)!={"schema_version","bytes","sha256"} or type(fp["schema_version"]) is not int or fp["schema_version"]!=1 or type(fp["bytes"]) is not int or not 1<=fp["bytes"]<=16*1024*1024 or not isinstance(fp["sha256"],str) or not re.fullmatch(r"[0-9a-f]{64}",fp["sha256"]):
            raise ValueError("Invalid character reference fingerprint")
    local_glb_assets={} if local_glb_assets is None else local_glb_assets
    if not isinstance(local_glb_assets,dict) or local_glb_assets.keys()-used:raise ValueError("Invalid local GLB asset mapping")
    for local in local_glb_assets.values():
        if not isinstance(local,dict) or not {"fingerprint","view_profile"}<=local.keys() or local.keys()-{"fingerprint","view_profile","asset_path"}:raise ValueError("Invalid local GLB request")
        fp=local["fingerprint"];profile=local["view_profile"];path=local.get("asset_path")
        if (not isinstance(fp,dict) or set(fp)!={"schema_version","bytes","sha256"} or type(fp["schema_version"]) is not int or fp["schema_version"]!=1 or type(fp["bytes"]) is not int or not 1<=fp["bytes"]<=64*1024*1024 or not isinstance(fp["sha256"],str) or not re.fullmatch(r"[0-9a-f]{64}",fp["sha256"]) or not isinstance(profile,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,40}",profile)):raise ValueError("Invalid local GLB identity")
        if "asset_path" in local and (not isinstance(path,str) or not 1<=len(path)<=4096 or "\0" in path or not path.lower().endswith(".glb")):raise ValueError("Invalid local GLB path")
    result={}
    for cid in sorted(used):
        design=designs[cid]
        if not isinstance(design,dict) or design.keys()-{"prompt","model_id","model_version","dimension","views","outfit_color","appearance","body_type","outfit","expression","palette","design_revision","seed","face","hair","eyes","required_morph_targets","preview_profile"}:raise ValueError("Invalid character design")
        prompt=design.get("prompt")
        if not isinstance(prompt,str) or not 1<=len(prompt.strip())<=2048:raise ValueError("Invalid character design prompt")
        # Canonical order keeps the prompt/cache identity independent of input
        # mapping order; authored descriptors remain explicit, not invented.
        parts=[prompt.strip()]
        for key,label in (("appearance","Appearance"),("body_type","Body type"),("outfit","Outfit"),("expression","Expression"),("palette","Palette"),("face","Face"),("hair","Hair"),("eyes","Eyes")):
            if key in design:
                v=design[key]
                if not isinstance(v,str) or not 1<=len(v.strip())<=256:raise ValueError("Invalid character design descriptor")
                parts.append(f"{label}: {v.strip()}")
        prompt="; ".join(parts)
        if len(prompt)>2048:raise ValueError("Character design prompt exceeds budget")
        model=design.get("model_id","kimho-procedural-preview");version=design.get("model_version","1");dimension=design.get("dimension","2d")
        if any(not isinstance(v,str) or not 1<=len(v.strip())<=128 for v in (model,version)) or dimension not in ("2d","3d") or (model=="kimho-procedural-preview" and (dimension!="2d" or version!="1")):raise ValueError("Invalid character design backend")
        if "preview_profile" in design:
            # Versioned, dependency-free request contract; the recovery
            # adapter owns rendering and validates the exact profile again.
            profile=design["preview_profile"]
            if model!="kimho-procedural-3d" or dimension!="3d" or cid in references or cid in local_glb_assets or "model_version" in design or not isinstance(profile,dict) or profile.keys()-{"resolution","samples","lighting","denoise","transparent"}:
                raise ValueError("Invalid procedural 3D preview profile binding")
            size=profile.get("resolution",(192,192));samples=profile.get("samples",4);lighting=profile.get("lighting","studio")
            denoise=profile.get("denoise",True);alpha=profile.get("transparent",False)
            if (not isinstance(size,(list,tuple)) or len(size)!=2 or any(type(n) is not int or not 64<=n<=512 or n%2 for n in size)
                    or type(samples) is not int or not 1<=samples<=16 or lighting not in ("studio","soft","dramatic") or type(denoise) is not bool or type(alpha) is not bool):
                raise ValueError("Invalid procedural 3D preview profile")
            version=f"1:cpu-preview-v2:{size[0]}x{size[1]}:s{samples}:{lighting}:d{int(denoise)}"+(":a1" if alpha else "")
        views=design.get("views",["front","side","back"]);color=design.get("outfit_color")
        if not isinstance(views,(list,tuple)) or not 1<=len(views)<=3 or any(v not in ("front","side","back") for v in views) or len(set(views))!=len(views):raise ValueError("Invalid character design views")
        if color is not None and (not isinstance(color,str) or not re.fullmatch(r"#[0-9a-fA-F]{6}",color)):raise ValueError("Invalid character design color")
        revision=design.get("design_revision",0);explicit=design.get("seed")
        if type(revision) is not int or not 0<=revision<2**32 or (explicit is not None and (type(explicit) is not int or not 0<=explicit<2**32 or revision)):
            raise ValueError("Invalid character design revision or seed")
        seed_input=f"{project_seed}:{cid}" if revision==0 else f"{project_seed}:{cid}:revision:{revision}"
        seed=explicit if explicit is not None else int.from_bytes(sha256(seed_input.encode()).digest()[:4],"big")
        result[cid]={"prompt":prompt.strip(),"seed":seed,"model_id":model,"model_version":version,"dimension":dimension,
                     "views":[v for v in ("front","side","back") if v in views],"outfit_color":color.lower() if color else None}
        if "required_morph_targets" in design:
            targets=design["required_morph_targets"]
            if dimension!="3d" or not isinstance(targets,(tuple,list)) or not 1<=len(targets)<=32 or any(not isinstance(n,str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,128}",n) for n in targets) or len(set(targets))!=len(targets):
                raise ValueError("Invalid required morph target design")
            result[cid]["required_morph_targets"]=sorted(targets)
        if model=="kimho-local-glb":
            if dimension!="3d" or version!="1" or cid not in local_glb_assets or cid in references:raise ValueError("Invalid local GLB design backend")
            local=local_glb_assets[cid]
            result[cid]["local_glb"]={**local,"fingerprint":dict(local["fingerprint"])}
        elif cid in local_glb_assets:raise ValueError("Local GLB design requires local backend")
        if cid in references:
            if model=="kimho-procedural-preview":raise ValueError("Reference image requires a compatible adapter")
            result[cid]["reference_path"]=references[cid]
            if cid in fingerprints:result[cid]["expected_reference_fingerprint"]=dict(fingerprints[cid])
    return result


def _compile_character_expression_tracks(request,keyframes,*,fps,frames,max_frames):
    """Build version-1 bounded render tracks from local clip keyframes.

    Keys are [local_frame, milliweight] pairs, covering both endpoints.
    Explicit endpoints avoid ambiguous holds across scene cuts. Only named
    targets required by the 3D character request can be animated.
    """
    import re
    if type(fps) is not int or not 24<=fps<=60 or type(frames) is not int or not 1<=frames<=max_frames:
        raise ValueError("Invalid expression preview timeline")
    names=request.get("required_morph_targets") if isinstance(request,dict) and request.get("dimension")=="3d" else None
    if (not isinstance(names,list) or not 1<=len(names)<=32 or
        any(not isinstance(n,str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,128}",n) for n in names) or
        len(set(names))!=len(names) or not isinstance(keyframes,dict) or not keyframes or not set(keyframes)<=set(names)):
        raise ValueError("Expression targets require a compatible 3D character request")
    tracks={}
    for name,keys in sorted(keyframes.items()):
        if (not isinstance(keys,(list,tuple)) or not 1<=len(keys)<=frames or
            any(not isinstance(k,(tuple,list)) or len(k)!=2 or type(k[0]) is not int or
                type(k[1]) is not int or not 0<=k[0]<frames or not 0<=k[1]<=1000 for k in keys) or
            keys[0][0]!=0 or keys[-1][0]!=frames-1 or
            any(a[0]>=b[0] for a,b in zip(keys,keys[1:]))):
            raise ValueError("Invalid expression keyframes")
        values=[]
        for (a,x),(b,y) in zip(keys,keys[1:]):
            span=b-a
            # Exact integer, half-up interpolation; no accumulated float drift.
            values.extend((x*(b-i)+y*(i-a)+span//2)//span for i in range(a,b))
        values.append(keys[-1][1])
        tracks[name]=values
    return tracks


def plan_character_expression_preview(request,keyframes,*,fps=24,frames):
    """Emit one version-1 render clip, at most 24 frames."""
    tracks=_compile_character_expression_tracks(request,keyframes,fps=fps,frames=frames,max_frames=24)
    return {"schema_version":1,"fps":fps,"frames":frames,"tracks":tracks}


def plan_character_expression_jobs(request,keyframes,*,fps=24,frames,max_frames_per_job=24):
    """Compile one continuous shot then slice it into bounded render jobs.

    Keyframes are shot-local; interpolation is computed once before slicing
    so resumed jobs exactly match the source timeline without seam drift.
    Never interpolates across separate shots/cuts. Each child plan is v1.
    """
    if type(max_frames_per_job) is not int or not 1<=max_frames_per_job<=24:
        raise ValueError("Invalid expression job frame limit")
    tracks=_compile_character_expression_tracks(request,keyframes,fps=fps,frames=frames,max_frames=768)
    jobs=[]
    for start in range(0,frames,max_frames_per_job):
        end=min(frames,start+max_frames_per_job)
        jobs.append({"start_frame":start,"end_frame_exclusive":end,"expression_plan":{
            "schema_version":1,"fps":fps,"frames":end-start,"tracks":{name:values[start:end] for name,values in tracks.items()}}})
    return {"schema_version":1,"fps":fps,"frames":frames,"jobs":jobs}


def build_frame_scene_contract(characters,scenes,initial_facts=(),*,fps=24,include_fact_trace=False):
    """Convert absolute scene boundaries to half-open integer frame ranges.

    Rounding cumulative boundaries (rather than each duration) avoids drift.
    A shot shorter than the frame grid is rejected, not silently dropped.
    Dialogue intervals remain null if unknown; a known sub-frame cue may
    have zero frame duration but its exact seconds are retained.
    """
    from math import floor, isfinite
    if type(fps) is not int or not 1<=fps<=120:raise ValueError("Invalid frame rate")
    result=build_scene_contract(characters,scenes,initial_facts,include_fact_trace=include_fact_trace)
    def frame(t):
        scaled=float(t)*fps
        if not isfinite(scaled):raise ValueError("Frame timeline exceeds numeric bounds")
        return floor(scaled+.5)
    for scene in result["scenes"]:
        first,last=frame(scene["start_seconds"]),frame(scene["end_seconds"])
        if last<=first:raise ValueError("Scene has no frames at requested rate")
        scene.update(start_frame=first,end_frame_exclusive=last)
        for cue in scene["dialogue"]:
            a,b=cue["start_seconds"],cue["end_seconds"]
            cue.update(start_frame=frame(a) if a is not None else None,
                       end_frame_exclusive=frame(b) if b is not None else None)
    result.update(fps=fps,frame_count=frame(result["duration_seconds"]))
    return result

def recommend_orbit_frames(orbit_degrees,max_step_degrees,*,easing="linear"):
    """Conservative whole-shot frame count; never modifies authored scene timing."""
    from math import isfinite,ceil
    if type(orbit_degrees) not in (int,float) or not isfinite(orbit_degrees) or not 1<=abs(orbit_degrees)<=180:raise ValueError("Invalid orbit sweep")
    if type(max_step_degrees) not in (int,float) or not isfinite(max_step_degrees) or not 0<max_step_degrees<=180 or easing not in ("linear","smooth"):raise ValueError("Invalid orbit step budget")
    ratio=abs(orbit_degrees)*(1.5 if easing=="smooth" else 1)/max_step_degrees
    if not isfinite(ratio) or ratio>99999:raise ValueError("Orbit frame recommendation exceeds bounds")
    return max(2,ceil(ratio)+1)


def summarize_orbit_requirements(contract,orbit_degrees,max_step_degrees,*,easing="linear"):
    """Report deficient orbit scenes before expanding render jobs; never retime."""
    minimum=recommend_orbit_frames(orbit_degrees,max_step_degrees,easing=easing)
    if not isinstance(contract,dict) or contract.get("schema_version")!=1 or type(contract.get("fps")) is not int or not 1<=contract["fps"]<=120 or type(contract.get("frame_count")) is not int or not 1<=contract["frame_count"]<=100000:raise ValueError("Expected frame scene contract")
    scenes=contract.get("scenes")
    if not isinstance(scenes,list) or not 1<=len(scenes)<=512:raise ValueError("Invalid scene list")
    cursor=0;rows=[];deficit=0
    for scene in scenes:
        first,last=scene.get("start_frame"),scene.get("end_frame_exclusive")
        if type(first) is not int or type(last) is not int or first!=cursor or not first<last<=contract["frame_count"]:raise ValueError("Noncontiguous scene frame ranges")
        if scene.get("camera")=="orbit":
            frames=last-first;extra=max(0,minimum-frames);deficit+=extra
            rows.append({"scene_id":scene["id"],"frames":frames,"recommended_frames":minimum,"additional_frames":extra})
        cursor=last
    if cursor!=contract["frame_count"]:raise ValueError("Incomplete timeline")
    return {"passed":deficit==0,"orbit_scenes":rows,"additional_frames":deficit,"additional_seconds":deficit/contract["fps"]}


def recommend_scene_job_frame_limit(*,resolution=(96,96),samples=2,max_frames_per_job=24,min_frames_per_job=2,max_job_raw_rgb_bytes=None,max_job_pixel_samples=None):
    """Find a per-job frame cap from workload bounds; never changes story timing."""
    if type(max_frames_per_job) is not int or type(min_frames_per_job) is not int or not 1<=min_frames_per_job<=max_frames_per_job<=240:raise ValueError("Invalid job frame limit")
    if not isinstance(resolution,(list,tuple)) or len(resolution)!=2 or any(type(x) is not int or not 1<=x<=4096 for x in resolution):raise ValueError("Invalid preview resolution")
    if type(samples) is not int or not 1<=samples<=32:raise ValueError("Invalid render sample count")
    cap=max_frames_per_job;pixels=resolution[0]*resolution[1]
    for limit,cost in ((max_job_raw_rgb_bytes,pixels*3),(max_job_pixel_samples,pixels*samples)):
        if limit is not None:
            if type(limit) is not int or limit<1:raise ValueError("Invalid per-job workload budget")
            cap=min(cap,limit//cost)
    if cap<min_frames_per_job:raise ValueError("Per-job workload cannot satisfy minimum frames")
    return cap


def summarize_scene_render_budget(contract,*,max_frames_per_job=24,min_frames_per_job=1,resolution=(96,96),max_jobs=100000,max_raw_rgb_bytes=None,samples=2,max_pixel_samples=None,max_job_raw_rgb_bytes=None,max_job_pixel_samples=None):
    """Read-only total and per-job workload estimates without job allocation."""
    if type(max_frames_per_job) is not int or type(min_frames_per_job) is not int or not 1<=min_frames_per_job<=max_frames_per_job<=240:raise ValueError("Invalid job frame limit")
    if type(max_jobs) is not int or not 1<=max_jobs<=100000:raise ValueError("Invalid job count limit")
    if not isinstance(resolution,(list,tuple)) or len(resolution)!=2 or any(type(x) is not int or not 1<=x<=4096 for x in resolution):raise ValueError("Invalid preview resolution")
    if type(samples) is not int or not 1<=samples<=32:raise ValueError("Invalid render sample count")
    if max_pixel_samples is not None and (type(max_pixel_samples) is not int or max_pixel_samples<1):raise ValueError("Invalid pixel sample budget")
    if max_raw_rgb_bytes is not None and (type(max_raw_rgb_bytes) is not int or max_raw_rgb_bytes<1):raise ValueError("Invalid raw RGB budget")
    for limit in (max_job_raw_rgb_bytes,max_job_pixel_samples):
        if limit is not None and (type(limit) is not int or limit<1):raise ValueError("Invalid per-job workload budget")
    if not isinstance(contract,dict) or contract.get("schema_version")!=1 or type(contract.get("fps")) is not int or not 1<=contract["fps"]<=120 or type(contract.get("frame_count")) is not int or not 1<=contract["frame_count"]<=100000:raise ValueError("Expected frame scene contract")
    scenes=contract.get("scenes")
    if not isinstance(scenes,list) or not 1<=len(scenes)<=512:raise ValueError("Invalid scene list")
    jobs=cursor=peak_frames=0
    for scene in scenes:
        first,last=scene.get("start_frame"),scene.get("end_frame_exclusive")
        if type(first) is not int or type(last) is not int or first!=cursor or not first<last<=contract["frame_count"]:raise ValueError("Noncontiguous scene frame ranges")
        n=last-first;chunks=(n+max_frames_per_job-1)//max_frames_per_job
        if n<chunks*min_frames_per_job:raise ValueError("Scene cannot satisfy job frame limits")
        # The first chunk is the largest under the existing split policy.
        peak_frames=max(peak_frames,min(max_frames_per_job,n-(chunks-1)*min_frames_per_job))
        jobs+=chunks;cursor=last
    if cursor!=contract["frame_count"]:raise ValueError("Incomplete timeline")
    frame_pixels=resolution[0]*resolution[1]
    pixels=cursor*frame_pixels;payload=pixels*3;pixel_samples=pixels*samples
    rgb_ok=max_raw_rgb_bytes is None or payload<=max_raw_rgb_bytes
    sample_ok=max_pixel_samples is None or pixel_samples<=max_pixel_samples
    peak_rgb=peak_frames*frame_pixels*3;peak_samples=peak_frames*frame_pixels*samples
    peak_rgb_ok=max_job_raw_rgb_bytes is None or peak_rgb<=max_job_raw_rgb_bytes
    peak_sample_ok=max_job_pixel_samples is None or peak_samples<=max_job_pixel_samples
    result={"jobs":jobs,"frames":cursor,"raw_rgb_bytes":payload,"pixel_samples":pixel_samples,
            "peak_job_frames":peak_frames,"peak_job_raw_rgb_bytes":peak_rgb,"peak_job_pixel_samples":peak_samples,
            "job_budget_passed":jobs<=max_jobs,"rgb_budget_passed":rgb_ok,"pixel_sample_budget_passed":sample_ok,
            "passed":jobs<=max_jobs and rgb_ok and sample_ok and peak_rgb_ok and peak_sample_ok}
    if max_job_raw_rgb_bytes is not None:result["peak_job_rgb_budget_passed"]=peak_rgb_ok
    if max_job_pixel_samples is not None:result["peak_job_pixel_sample_budget_passed"]=peak_sample_ok
    return result


def recommend_scene_render_samples(contract,*,resolution=(96,96),max_frames_per_job=24,min_frames_per_job=1,min_samples=1,max_samples=32,max_total_pixel_samples=None,max_job_pixel_samples=None):
    """Choose the highest integer sample count that fits a fixed timeline/job split.

    Budget counts every output pixel; it conservatively ignores geometry reuse.
    A higher count is not a guarantee of higher perceptual quality.
    """
    if type(min_samples) is not int or type(max_samples) is not int or not 1<=min_samples<=max_samples<=32:raise ValueError("Invalid render sample range")
    for limit in (max_total_pixel_samples,max_job_pixel_samples):
        if limit is not None and (type(limit) is not int or limit<1):raise ValueError("Invalid pixel sample budget")
    budget=summarize_scene_render_budget(contract,resolution=resolution,max_frames_per_job=max_frames_per_job,min_frames_per_job=min_frames_per_job,samples=1)
    cap=max_samples
    if max_total_pixel_samples is not None:cap=min(cap,max_total_pixel_samples//budget["pixel_samples"])
    if max_job_pixel_samples is not None:cap=min(cap,max_job_pixel_samples//budget["peak_job_pixel_samples"])
    if cap<min_samples:raise ValueError("Pixel sample budget cannot satisfy minimum samples")
    return cap


def recommend_scene_render_profile(contract,*,resolutions=((1920,1080),(1280,720),(854,480),(512,288)),max_frames_per_job=24,min_frames_per_job=1,min_samples=1,max_samples=32,max_total_raw_rgb_bytes=None,max_job_raw_rgb_bytes=None,max_total_pixel_samples=None,max_job_pixel_samples=None):
    """Pick the first feasible preferred resolution, then the highest affordable samples.

    Fixed story timing and split; conservative all-output-frame workload. This
    ranks by caller preference, not subjective quality; no jobs are allocated.
    """
    if not isinstance(resolutions,(tuple,list)) or not 1<=len(resolutions)<=16:raise ValueError("Invalid resolution candidates")
    for size in resolutions:
        if not isinstance(size,(tuple,list)) or len(size)!=2 or any(type(v) is not int or not 64<=v<=1920 or v%2 for v in size) or size[0]*size[1]>1920*1080:raise ValueError("Invalid resolution candidate")
    if type(min_samples) is not int or type(max_samples) is not int or not 1<=min_samples<=max_samples<=32:raise ValueError("Invalid render sample range")
    for limit in (max_total_raw_rgb_bytes,max_job_raw_rgb_bytes,max_total_pixel_samples,max_job_pixel_samples):
        if limit is not None and (type(limit) is not int or limit<1):raise ValueError("Invalid render profile workload budget")
    base=summarize_scene_render_budget(contract,resolution=(1,1),samples=1,max_frames_per_job=max_frames_per_job,min_frames_per_job=min_frames_per_job)
    n,peak=base["frames"],base["peak_job_frames"]
    for w,h in resolutions:
        output=w*h*n;job=w*h*peak
        # HD renderer requires both explicit per-job caps, even when the
        # recommendation has enough total resources.
        if max(w,h)>512 and (max_job_raw_rgb_bytes is None or max_job_pixel_samples is None):continue
        if (max_total_raw_rgb_bytes is not None and output*3>max_total_raw_rgb_bytes) or (max_job_raw_rgb_bytes is not None and job*3>max_job_raw_rgb_bytes):continue
        cap=max_samples
        if max_total_pixel_samples is not None:cap=min(cap,max_total_pixel_samples//output)
        if max_job_pixel_samples is not None:cap=min(cap,max_job_pixel_samples//job)
        if cap>=min_samples:
            return {"resolution":[w,h],"samples":cap,"frames":n,"jobs":base["jobs"],"raw_rgb_bytes":output*3,"peak_job_raw_rgb_bytes":job*3,"pixel_samples":output*cap,"peak_job_pixel_samples":job*cap}
    raise ValueError("No render profile fits workload budgets")


def scene_render_jobs(contract,*,max_frames_per_job=24,min_frames_per_job=1,max_jobs=100000,max_dialogue_windows=None,continuous_orbit=False,resolution=(96,96),samples=2,max_job_raw_rgb_bytes=None,max_job_pixel_samples=None,max_total_raw_rgb_bytes=None,max_total_pixel_samples=None,balance_job_frames=False):
    """Split scene intervals, optionally deriving the frame cap from per-job resource budgets."""
    from itertools import pairwise
    if type(continuous_orbit) is not bool:raise ValueError("Invalid continuous orbit setting")
    if type(balance_job_frames) is not bool:raise ValueError("Invalid balanced job setting")
    if max_dialogue_windows is not None and (type(max_dialogue_windows) is not int or max_dialogue_windows<0):raise ValueError("Invalid dialogue window limit")
    if type(max_jobs) is not int or not 1<=max_jobs<=100000:raise ValueError("Invalid job count limit")
    if type(max_frames_per_job) is not int or not 1<=max_frames_per_job<=240:
        raise ValueError("Invalid job frame limit")
    if type(min_frames_per_job) is not int or not 1<=min_frames_per_job<=max_frames_per_job:raise ValueError("Invalid minimum frame count")
    if any(v is not None for v in (max_job_raw_rgb_bytes,max_job_pixel_samples,max_total_raw_rgb_bytes,max_total_pixel_samples)):
        max_frames_per_job=recommend_scene_job_frame_limit(resolution=resolution,samples=samples,max_frames_per_job=max_frames_per_job,min_frames_per_job=min_frames_per_job,max_job_raw_rgb_bytes=max_job_raw_rgb_bytes,max_job_pixel_samples=max_job_pixel_samples)
    if not isinstance(contract,dict) or contract.get("schema_version")!=1 or type(contract.get("fps")) is not int or type(contract.get("frame_count")) is not int:
        raise ValueError("Expected frame scene contract")
    fps=contract["fps"];cursor=0;jobs=[];window_count=0
    if not 1<=fps<=120 or not 1<=contract["frame_count"]<=100000:raise ValueError("Invalid timeline bounds")
    # Check global output workload before walking scenes or allocating job records.
    for limit,channels,label in ((max_total_raw_rgb_bytes,3,"raw RGB"),(max_total_pixel_samples,samples,"pixel sample")):
        if limit is not None:
            if type(limit) is not int or limit<1:raise ValueError("Invalid total "+label+" budget")
            if contract["frame_count"]*resolution[0]*resolution[1]*channels>limit:raise ValueError("Total "+label+" budget exceeded")
    scenes=contract.get("scenes")
    if not isinstance(scenes,list) or not 1<=len(scenes)<=512:raise ValueError("Invalid scene list")
    # Preflight all scene ranges and chunk counts before allocating job records.
    planned=[];total_jobs=0
    for scene in scenes:
        if not isinstance(scene,dict):raise ValueError("Invalid scene")
        first,last=scene.get("start_frame"),scene.get("end_frame_exclusive")
        if type(first) is not int or type(last) is not int or first!=cursor or not first<last<=contract["frame_count"]:
            raise ValueError("Noncontiguous scene frame ranges")
        length=last-first
        chunks=(length+max_frames_per_job-1)//max_frames_per_job
        if length<chunks*min_frames_per_job:raise ValueError("Scene cannot satisfy job frame limits")
        total_jobs+=chunks
        if total_jobs>max_jobs:raise ValueError("Render job count limit exceeded")
        planned.append((scene,first,last,chunks));cursor=last
    if cursor!=contract["frame_count"]:raise ValueError("Incomplete timeline")
    for scene,first,last,chunks in planned:
        length=last-first
        timed=[];unmapped=[]
        for cue in scene["dialogue"]:
            a,b=cue["start_frame"],cue["end_frame_exclusive"]
            if a is None or b is None or a==b:unmapped.append(cue["id"])
            else:timed.append(cue)
        ordered=all(a["end_frame_exclusive"]<=b["start_frame"] for a,b in pairwise(timed))
        cue_index=0
        start=first
        # Preserve chunk count, scene boundary and authored time. Balance
        # only when requested, so legacy job identities remain unchanged.
        equal,remainder=divmod(length,chunks)
        for index in range(chunks):
            remaining=chunks-index-1
            end=start+equal+int(index<remainder) if balance_job_frames else min(start+max_frames_per_job,last-remaining*min_frames_per_job)
            windows=[];pending=list(unmapped) if index==0 else []
            if ordered:
                while cue_index<len(timed) and timed[cue_index]["end_frame_exclusive"]<=start:cue_index+=1
                stop=cue_index
                while stop<len(timed) and timed[stop]["start_frame"]<end:stop+=1
                candidates=(timed[i] for i in range(cue_index,stop))
            else:candidates=timed
            for cue in candidates:
                a,b=cue["start_frame"],cue["end_frame_exclusive"]
                lo,hi=max(start,a),min(end,b)
                if lo<hi:
                    if max_dialogue_windows is not None and window_count>=max_dialogue_windows:raise ValueError("Dialogue window limit exceeded")
                    window_count+=1
                    windows.append({"cue_id":cue["id"],"character_id":cue["character_id"],"start_frame":lo-start,"end_frame_exclusive":hi-start,"continues_before":a<start,"continues_after":b>end})
            jobs.append({"id":_id("job",scene["id"]+":"+str(fps)+":"+str(start)+":"+str(end)),
                "scene_id":scene["id"],"character_ids":list(scene["character_ids"]),"dialogue_windows":windows,"pending_dialogue_ids":pending,"camera":scene["camera"],"transition":scene["transition"] if index==0 else None,"fps":fps,"start_frame":start,"end_frame_exclusive":end,"frames":end-start,"scene_start_frame":start-first,"scene_end_frame_exclusive":end-first})
            if continuous_orbit and scene["camera"]=="orbit":
                jobs[-1].update(orbit_frame_offset=start-first,orbit_total_frames=length)
            start=end
    return jobs


def bind_scene_expression_jobs(contract,jobs,requests,expressions,*,max_track_samples=24576,animation_bindings=None,animation_asset_timing=None,require_animation_fingerprint=False,required_animation_paths=None,required_scene_animation_paths=None,required_scene_joint_channels=None,required_scene_skin_joint_channels=None):
    """Attach per-character shot-local expressions to existing render job IDs.

    Compile each used character/shot track once, then slice exact existing
    job offsets; no changes to job IDs or asset generation requests. Only
    expression-authored scenes require plans. Return an independent V1 map.
    Optional scene/character bindings name a cached asset and its shot-local
    animation start; job-local offsets are derived without copying the tracks.
    Optional clip_frames rejects shot overruns before compiling expressions.
    continue_previous derives offsets from an adjacent matching character asset.
    Optional verified asset timing map derives clip lengths once per asset at scene fps;
    available asset fingerprints are forwarded to the renderer for identity checks.
    Optional scene/character path policy requires a matching verified binding.
    Joint channel policies also require fingerprint-bound verified skin metadata.
    Per-skin policies distinguish joint channels for separate linked rigs;
    optional mesh_node_ids also require verified membership of those meshes.
    """
    if (not isinstance(contract,dict) or type(contract.get("schema_version")) is not int or contract["schema_version"]!=1 or
        type(contract.get("fps")) is not int or not 24<=contract["fps"]<=60 or
        type(contract.get("frame_count")) is not int or not 1<=contract["frame_count"]<=100000 or
        not isinstance(contract.get("scenes"),list) or not 1<=len(contract["scenes"])<=512 or
        not isinstance(jobs,list) or not 1<=len(jobs)<=100000 or
        not isinstance(requests,dict) or not isinstance(expressions,dict) or
        type(max_track_samples) is not int or not 1<=max_track_samples<=1000000):
        raise ValueError("Invalid expression job binding contract")
    fps=contract["fps"];scenes={};cursor=0
    for scene in contract["scenes"]:
        if (not isinstance(scene,dict) or not isinstance(scene.get("id"),str) or scene["id"] in scenes or
            type(scene.get("start_frame")) is not int or type(scene.get("end_frame_exclusive")) is not int or
            scene["start_frame"]!=cursor or not cursor<scene["end_frame_exclusive"]<=contract["frame_count"] or
            not isinstance(scene.get("character_ids"),list) or any(not isinstance(c,str) for c in scene["character_ids"])):
            raise ValueError("Invalid expression scene timeline")
        scenes[scene["id"]]=scene;cursor=scene["end_frame_exclusive"]
    if cursor!=contract["frame_count"] or not set(expressions)<=set(scenes):raise ValueError("Invalid expression scene mapping")
    if type(require_animation_fingerprint) is not bool or (require_animation_fingerprint and animation_asset_timing is None):
        raise ValueError("Animation fingerprint policy requires verified timing")
    def valid_paths(paths):
        return isinstance(paths,(list,tuple)) and 1<=len(paths)<=4 and all(isinstance(p,str) and p in ("translation","rotation","scale","weights") for p in paths) and len(set(paths))==len(paths)
    def valid_node_map(row,paths):
        return isinstance(row,dict) and 1<=len(row)<=len(paths) and all(p in paths and isinstance(ids,(list,tuple)) and 1<=len(ids)<=4096 and all(type(i) is int and 0<=i<100000 for i in ids) and len(set(ids))==len(ids) for p,ids in row.items())
    def valid_joint_map(row):return valid_node_map(row,("translation","rotation","scale"))
    def valid_node_ids(ids):return isinstance(ids,(list,tuple)) and 1<=len(ids)<=4096 and all(type(i) is int and 0<=i<100000 for i in ids) and len(set(ids))==len(ids)
    def valid_skin_map(rows,authored=False):
        return isinstance(rows,list) and 1<=len(rows)<=4096 and all(isinstance(r,dict) and (set(r)=={"skin_index","channels"} or (authored and set(r)=={"skin_index","channels","mesh_node_ids"} and valid_node_ids(r["mesh_node_ids"]))) and type(r["skin_index"]) is int and 0<=r["skin_index"]<=1000000 and valid_joint_map(r["channels"]) for r in rows) and len({r["skin_index"] for r in rows})==len(rows) and sum(len(ids) for r in rows for ids in r["channels"].values())<=16384 and sum(len(r.get("mesh_node_ids",())) for r in rows)<=16384
    def validate_scene_policy(policy,validator,label):
        if animation_asset_timing is None or not isinstance(policy,dict) or not policy or not set(policy)<=set(scenes) or not isinstance(animation_bindings,dict):raise ValueError("Invalid scene "+label+" policy")
        for sid,rows in policy.items():
            authored=animation_bindings.get(sid)
            if not isinstance(rows,dict) or not rows or not isinstance(authored,dict) or not set(rows)<=set(authored) or not set(rows)<=set(scenes[sid]["character_ids"]) or not all(validator(v) for v in rows.values()):raise ValueError("Invalid or missing required scene "+label.replace(" path","")+" binding")
    if required_scene_animation_paths is not None:validate_scene_policy(required_scene_animation_paths,valid_paths,"animation path")
    if required_scene_joint_channels is not None:validate_scene_policy(required_scene_joint_channels,valid_joint_map,"joint channel")
    if required_scene_skin_joint_channels is not None:validate_scene_policy(required_scene_skin_joint_channels,lambda rows:valid_skin_map(rows,authored=True),"skin joint channel")
    if required_animation_paths is not None:
        if animation_asset_timing is None or not isinstance(required_animation_paths,dict) or not 1<=len(required_animation_paths)<=4096:
            raise ValueError("Animation path policy requires verified timing")
        for key,paths in required_animation_paths.items():
            if (not isinstance(key,str) or len(key)!=64 or any(c not in "0123456789abcdef" for c in key) or
                not valid_paths(paths)):
                raise ValueError("Invalid required animation paths")
    bindings={};verified_lengths={};verified_digests={};verified_paths={};verified_joints={};verified_skin_joints={};verified_skin_meshes={}
    if animation_asset_timing is not None:
        from math import isfinite,ceil,floor
        if animation_bindings is None or not isinstance(animation_asset_timing,dict) or not 1<=len(animation_asset_timing)<=4096:
            raise ValueError("Invalid animation asset timing map")
        for key,timing in animation_asset_timing.items():
            if (not isinstance(key,str) or len(key)!=64 or any(c not in "0123456789abcdef" for c in key) or
                not isinstance(timing,dict) or type(timing.get("schema_version")) is not int or timing["schema_version"]!=1 or
                type(timing.get("unique_time_accessors")) is not int or not 1<=timing["unique_time_accessors"]<=4096 or
                type(timing.get("time_keys_checked")) is not int or not 1<=timing["time_keys_checked"]<=250000 or
                not isinstance(timing.get("clips"),list) or len(timing["clips"])!=1):
                raise ValueError("Invalid single-clip asset timing")
            clip=timing["clips"][0]
            if not isinstance(clip,dict) or set(clip)!={"start_seconds","end_seconds"}:raise ValueError("Invalid animation clip time range")
            a,b=clip["start_seconds"],clip["end_seconds"]
            if any(type(x) not in (int,float) or not isfinite(x) or not 0<=x<=1000000 for x in (a,b)) or a>b:
                raise ValueError("Invalid animation clip time range")
            length=floor(b*fps)-ceil(a*fps)+1
            if not 1<=length<=100001:raise ValueError("Invalid derived clip length")
            verified_lengths[key]=length
            if "clip_channel_paths" in timing:
                rows=timing["clip_channel_paths"]
                if (not isinstance(rows,list) or len(rows)!=1 or not isinstance(rows[0],list) or not 1<=len(rows[0])<=4 or
                    any(not isinstance(p,str) or p not in ("translation","rotation","scale","weights") for p in rows[0]) or len(set(rows[0]))!=len(rows[0])):
                    raise ValueError("Invalid verified animation paths")
                verified_paths[key]=set(rows[0])
            if "clip_joint_channel_nodes" in timing:
                rows=timing["clip_joint_channel_nodes"]
                if not isinstance(rows,list) or len(rows)!=1 or not isinstance(rows[0],dict) or (rows[0] and not valid_joint_map(rows[0])):raise ValueError("Invalid verified joint channels")
                joints={p:set(ids) for p,ids in rows[0].items()}
                if joints:
                    channels=timing.get("clip_channel_nodes")
                    if not isinstance(channels,list) or len(channels)!=1 or not valid_node_map(channels[0],("translation","rotation","scale","weights")) or any(not ids<=set(channels[0].get(p,())) for p,ids in joints.items()):raise ValueError("Invalid verified joint channel subset")
                verified_joints[key]=joints
            if "clip_skin_joint_channel_nodes" in timing:
                rows=timing["clip_skin_joint_channel_nodes"]
                if not isinstance(rows,list) or len(rows)!=1 or not isinstance(rows[0],list) or (rows[0] and not valid_skin_map(rows[0])):raise ValueError("Invalid verified skin joint channels")
                by_skin={r["skin_index"]:{p:set(ids) for p,ids in r["channels"].items()} for r in rows[0]}
                aggregate={}
                for channels in by_skin.values():
                    for p,ids in channels.items():aggregate.setdefault(p,set()).update(ids)
                if aggregate!=verified_joints.get(key,{}):raise ValueError("Invalid verified skin joint channel coverage")
                verified_skin_joints[key]=by_skin
            if "verified_skin_mesh_nodes" in timing:
                rows=timing["verified_skin_mesh_nodes"]
                if not isinstance(rows,list) or len(rows)>4096 or any(not isinstance(r,dict) or set(r)!={"skin_index","mesh_node_ids"} or type(r["skin_index"]) is not int or not 0<=r["skin_index"]<=1000000 or not valid_node_ids(r["mesh_node_ids"]) for r in rows) or len({r["skin_index"] for r in rows})!=len(rows):raise ValueError("Invalid verified skin mesh nodes")
                flattened=[node for r in rows for node in r["mesh_node_ids"]]
                if len(flattened)>16384 or len(flattened)!=len(set(flattened)) or not set(verified_skin_joints.get(key,{}))<={r["skin_index"] for r in rows}:raise ValueError("Invalid verified skin mesh coverage")
                verified_skin_meshes[key]={r["skin_index"]:set(r["mesh_node_ids"]) for r in rows}
            if "asset_sha256" in timing:
                digest=timing["asset_sha256"]
                if not isinstance(digest,str) or len(digest)!=64 or any(c not in "0123456789abcdef" for c in digest):
                    raise ValueError("Invalid verified asset fingerprint")
                verified_digests[key]=digest
    if animation_bindings is not None:
        if not isinstance(animation_bindings,dict) or not set(animation_bindings)<=set(scenes):
            raise ValueError("Invalid animation scene mapping")
        previous={};previous_frames=0
        # Resolve authored continuation in timeline order, not input map order.
        for sid,scene in scenes.items():
            n=scene["end_frame_exclusive"]-scene["start_frame"]
            if sid not in animation_bindings:
                previous={};previous_frames=n;continue
            rows=animation_bindings[sid]
            if not isinstance(rows,dict) or not rows or not set(rows)<=set(scene["character_ids"]) or not set(rows)<=set(requests):
                raise ValueError("Invalid animation character mapping")
            resolved={}
            for cid,row in rows.items():
                if (not isinstance(row,dict) or set(row)-{"asset_key","animation_offset_frames","continue_previous","clip_frames"} or
                    not isinstance(row.get("asset_key"),str) or len(row["asset_key"])!=64 or any(c not in "0123456789abcdef" for c in row["asset_key"])):
                    raise ValueError("Invalid animation asset binding")
                carry=row.get("continue_previous",False)
                if type(carry) is not bool or (carry and "animation_offset_frames" in row):
                    raise ValueError("Invalid animation continuation")
                length=row.get("clip_frames")
                if "clip_frames" in row and (type(length) is not int or not 1<=length<=100001):
                    raise ValueError("Invalid animation clip length")
                if animation_asset_timing is not None:
                    key=row["asset_key"]
                    if key not in verified_lengths:raise ValueError("Missing verified animation asset timing")
                    if require_animation_fingerprint and key not in verified_digests:raise ValueError("Missing verified animation asset fingerprint")
                    if required_animation_paths is not None and key in required_animation_paths and not set(required_animation_paths[key])<=verified_paths.get(key,set()):
                        raise ValueError("Missing required animation paths")
                    scene_paths=(required_scene_animation_paths or {}).get(sid,{}).get(cid,())
                    if not set(scene_paths)<=verified_paths.get(key,set()):raise ValueError("Missing required scene animation paths")
                    joint_policy=(required_scene_joint_channels or {}).get(sid,{}).get(cid)
                    if joint_policy is not None:
                        if key not in verified_digests:raise ValueError("Joint policy requires verified asset fingerprint")
                        available=verified_joints.get(key,{})
                        if any(not set(ids)<=available.get(p,set()) for p,ids in joint_policy.items()):raise ValueError("Missing required scene joint channels")
                    skin_policy=(required_scene_skin_joint_channels or {}).get(sid,{}).get(cid)
                    if skin_policy is not None:
                        if key not in verified_digests:raise ValueError("Skin joint policy requires verified asset fingerprint")
                        available=verified_skin_joints.get(key,{})
                        if any(any(not set(ids)<=available.get(r["skin_index"],{}).get(p,set()) for p,ids in r["channels"].items()) for r in skin_policy):raise ValueError("Missing required scene skin joint channels")
                        meshes=verified_skin_meshes.get(key,{})
                        if any("mesh_node_ids" in r and not set(r["mesh_node_ids"])<=meshes.get(r["skin_index"],set()) for r in skin_policy):raise ValueError("Missing required scene skin mesh nodes")
                    verified=verified_lengths[key]
                    if length is not None and length!=verified:raise ValueError("Authored clip length differs from verified timing")
                    length=verified
                if carry:
                    prior=previous.get(cid)
                    if prior is None or prior["asset_key"]!=row["asset_key"]:raise ValueError("Animation continuation requires adjacent matching asset")
                    offset=prior["animation_offset_frames"]+previous_frames
                    prior_length=prior.get("clip_frames")
                    if length is not None and prior_length is not None and length!=prior_length:raise ValueError("Conflicting animation clip length")
                    if length is None:length=prior_length
                else:offset=row.get("animation_offset_frames")
                if type(offset) is not int or not 0<=offset<=100000-n+1:raise ValueError("Invalid animation asset binding")
                if length is not None and offset+n>length:raise ValueError("Animation scene exceeds clip length")
                resolved[cid]={"asset_key":row["asset_key"],"animation_offset_frames":offset}
                if length is not None:resolved[cid]["clip_frames"]=length
            bindings[sid]=resolved;previous=resolved;previous_frames=n
    if required_animation_paths is not None:
        used={row["asset_key"] for rows in bindings.values() for row in rows.values()}
        if not set(required_animation_paths)<=used:raise ValueError("Unused required animation asset")
    compiled={};samples=0
    for sid,by_character in expressions.items():
        scene=scenes[sid];n=scene["end_frame_exclusive"]-scene["start_frame"]
        if not isinstance(by_character,dict) or not by_character or not set(by_character)<=set(scene["character_ids"]) or not set(by_character)<=set(requests):
            raise ValueError("Invalid expression character mapping")
        tracks={}
        for cid,keys in sorted(by_character.items()):
            if not isinstance(keys,dict) or not 1<=len(keys)<=32 or samples+n*len(keys)>max_track_samples:
                raise ValueError("Expression track sample budget exceeded")
            tracks[cid]=_compile_character_expression_tracks(requests[cid],keys,fps=fps,frames=n,max_frames=768)
            samples+=n*len(keys)
        compiled[sid]=tracks
    mapped={};animation_jobs={};cursor=0;seen=set()
    for job in jobs:
        if not isinstance(job,dict) or not isinstance(job.get("scene_id"),str) or job["scene_id"] not in scenes:raise ValueError("Invalid expression render job")
        sid=job["scene_id"];scene=scenes[sid]
        a,b,n,rate,local_a,local_b=(job.get(k) for k in ("start_frame","end_frame_exclusive","frames","fps","scene_start_frame","scene_end_frame_exclusive"))
        jid=job.get("id")
        if (any(type(v) is not int for v in (a,b,n,rate,local_a,local_b)) or not isinstance(jid,str) or jid in seen or
            a!=cursor or b-a!=n or not 1<=n<=240 or rate!=fps or not scene["start_frame"]<=a<b<=scene["end_frame_exclusive"] or
            local_a!=a-scene["start_frame"] or local_b!=b-scene["start_frame"] or job.get("character_ids")!=scene["character_ids"]):
            raise ValueError("Invalid expression render job bounds")
        seen.add(jid);cursor=b
        if sid in bindings:
            if not 2<=n<=24:raise ValueError("Animation render job outside preview frame limit")
            animation_jobs[jid]={cid:{"asset_key":row["asset_key"],"animation_offset_frames":row["animation_offset_frames"]+local_a} for cid,row in bindings[sid].items()}
            for row in animation_jobs[jid].values():
                if row["asset_key"] in verified_digests:row["expected_sha256"]=verified_digests[row["asset_key"]]
        if sid in compiled:
            if n>24:raise ValueError("Expression render job exceeds preview frame limit")
            mapped[jid]={"scene_id":sid,"start_frame":a,"end_frame_exclusive":b,"characters":{
                cid:{"schema_version":1,"fps":fps,"frames":n,"tracks":{name:values[local_a:local_b] for name,values in tracks.items()}}
                for cid,tracks in compiled[sid].items()}}
    if cursor!=contract["frame_count"]:raise ValueError("Incomplete expression render timeline")
    result={"schema_version":1,"fps":fps,"frames":cursor,"track_samples":samples,"jobs":mapped}
    if animation_bindings is not None:result["animation_jobs"]=animation_jobs
    return result

_SCALAR_TYPES=(str,int,float,bool,type(None))
def summarize_scene_job_timeline(jobs,*,max_jobs=32,max_total_frames=768,max_job_frames=24):
    """Validate an ordered render timeline and identify continuation vs scene cuts."""
    from itertools import islice
    if type(max_jobs) is not int or not 1<=max_jobs<=32 or type(max_total_frames) is not int or not 2<=max_total_frames<=100000 or type(max_job_frames) is not int or not 2<=max_job_frames<=96:raise ValueError("Invalid timeline budget")
    rows=list(islice(jobs,max_jobs+1))
    if not 1<=len(rows)<=max_jobs:raise ValueError("Invalid timeline job count")
    fps=None;cursor=0;previous=None;lengths=[];boundaries=[];continuations=[];cuts=[]
    for job in rows:
        if not isinstance(job,dict):raise ValueError("Invalid timeline job")
        a,b,n,rate=(job.get(k) for k in ("start_frame","end_frame_exclusive","frames","fps"))
        scene=job.get("scene_id")
        if any(type(v) is not int for v in (a,b,n,rate)) or a!=cursor or b-a!=n or not 2<=n<=max_job_frames or not 24<=rate<=60 or not isinstance(scene,str) or not scene:raise ValueError("Invalid timeline job bounds")
        if fps is None:fps=rate
        if rate!=fps:raise ValueError("Timeline FPS mismatch")
        if b>max_total_frames:raise ValueError("Timeline frame budget exceeded")
        if a:
            boundaries.append(a)
            (continuations if scene==previous else cuts).append(a)
        previous=scene;cursor=b;lengths.append(n)
    return {"fps":fps,"frames":cursor,"jobs":len(rows),"job_frames":lengths,"boundaries":boundaries,"continuation_boundaries":continuations,"scene_cut_boundaries":cuts}


def _copy_job_fields(row,excluded):
    """Reuse immutable JSON scalars, isolate every mutable field."""
    from copy import deepcopy
    return {k:v if type(v) in _SCALAR_TYPES else deepcopy(v) for k,v in row.items() if k not in excluded}

def pack_scene_render_plan(jobs,*,indexed=False):
    """Factor common scene metadata and FPS out of job list for transport."""
    from copy import deepcopy
    if not isinstance(jobs,list) or not jobs or len(jobs)>100000:raise ValueError("Invalid jobs")
    fps=jobs[0]["fps"];scenes={};rows=[];indices={}
    excluded={"fps","camera","character_ids"}
    if indexed:excluded.add("scene_id")
    for job in jobs:
        if job["fps"]!=fps:raise ValueError("Mixed frame rates")
        sid=job["scene_id"];shared={k:job[k] for k in ("camera","character_ids")}
        if sid in scenes and scenes[sid]!=shared:raise ValueError("Conflicting scene metadata")
        if sid not in scenes:
            if indexed:indices[sid]=len(scenes)
            scenes[sid]=deepcopy(shared)
        row=_copy_job_fields(job,excluded)
        if indexed:row["scene_index"]=indices[sid]
        rows.append(row)
    if indexed:
        return {"schema_version":1,"format":"packed_scene_jobs_v2","fps":fps,
                "scenes":[{"scene_id":sid,**shared} for sid,shared in scenes.items()],"jobs":rows}
    return {"schema_version":1,"format":"packed_scene_jobs_v1","fps":fps,"scenes":scenes,"jobs":rows}

def _indexed_scene_metadata(entry):
    shared={k:v for k,v in entry.items() if k!="scene_id"}
    if set(shared)!={"camera","character_ids"}:raise ValueError("Missing scene metadata")
    # Common JSON metadata is immutable except for the character-ID list.
    camera,chars=shared["camera"],shared["character_ids"]
    fast=(camera,tuple(chars)) if type(camera) is str and type(chars) is list and all(type(c) is str for c in chars) else None
    return entry["scene_id"],shared,fast

def unpack_scene_render_plan(plan,*,max_jobs=100000):
    """Expand v1 or v2 directly, without constructing a second packed plan."""
    from copy import deepcopy
    if type(max_jobs) is not int or not 1<=max_jobs<=100000:raise ValueError("Invalid unpack job limit")
    if not isinstance(plan,dict) or plan.get("schema_version")!=1 or plan.get("format") not in ("packed_scene_jobs_v1","packed_scene_jobs_v2") or not isinstance(plan.get("jobs"),list) or not 1<=len(plan["jobs"])<=max_jobs:
        raise ValueError("Invalid packed plan")
    indexed=plan["format"]=="packed_scene_jobs_v2";scenes=plan.get("scenes")
    if indexed:
        if not isinstance(scenes,list):raise ValueError("Invalid indexed scenes")
        identifiers={s["scene_id"] for s in scenes}
        if len(identifiers)!=len(scenes):raise ValueError("Duplicate scene index")
    elif not isinstance(scenes,dict):raise ValueError("Invalid scene mapping")
    out=[];indexed_metadata={};v1_metadata={}
    for row in plan["jobs"]:
        if any(k in row for k in ("fps","camera","character_ids")):raise ValueError("Ambiguous packed job")
        if indexed:
            i=row.get("scene_index")
            if type(i) is not int or not 0<=i<len(scenes) or "scene_id" in row:raise ValueError("Invalid scene index")
            if i not in indexed_metadata:indexed_metadata[i]=_indexed_scene_metadata(scenes[i])
            sid,shared,fast=indexed_metadata[i]
            expanded=_copy_job_fields(row,("scene_index",))
            expanded["scene_id"]=sid
            if fast is not None:
                expanded.update(camera=fast[0],character_ids=list(fast[1]),fps=plan["fps"])
                out.append(expanded);continue
        else:
            sid=row["scene_id"];expanded=_copy_job_fields(row,())
            if sid not in v1_metadata:
                shared=scenes.get(sid)
                if not isinstance(shared,dict) or set(shared)!={"camera","character_ids"}:raise ValueError("Missing scene metadata")
                _,shared,fast=_indexed_scene_metadata({"scene_id":sid,**shared})
                v1_metadata[sid]=(shared,fast)
            shared,fast=v1_metadata[sid]
            if fast is not None:
                expanded.update(camera=fast[0],character_ids=list(fast[1]),fps=plan["fps"])
                out.append(expanded);continue
        expanded.update(deepcopy(shared),fps=plan["fps"])
        out.append(expanded)
    return out


def _cue_mix_stats(cues,*,scene_window=None):
    """Sweep interval boundaries; no array proportional to audio duration."""
    edges={};input_samples=0
    for cue in cues:
        a,b=cue["start_sample"],cue["end_sample_exclusive"]
        edges[a]=edges.get(a,0)+1;edges[b]=edges.get(b,0)-1
        input_samples+=b-a
    active=peak=covered=overlap=longest=0
    previous=0 if scene_window is None else scene_window[0]
    for position,change in sorted(edges.items()):
        if active:covered+=position-previous
        elif scene_window is not None:longest=max(longest,position-previous)
        if active>1:overlap+=position-previous
        active+=change;peak=max(peak,active);previous=position
    result={"max_overlap":peak,"covered_samples":covered,"overlap_samples":overlap,"input_samples":input_samples}
    if scene_window is not None:
        if not active:longest=max(longest,scene_window[1]-previous)
        result["longest_silent_gap_samples"]=longest
    return result


def plan_scene_audio_cues(jobs,events,*,sample_rate=48000,max_events=1024,max_total_frames=768,max_overlap=None,include_mix_stats=False,scene_gain_milli=None,reject_cross_scene_cues=False,max_job_frames=24):
    """Map bounded global frame intervals to integer sample intervals.

    Half-up rounding at each boundary avoids accumulated rounding drift.
    Overlaps are permitted; this is metadata, not generated audio.
    """
    from itertools import islice
    if type(sample_rate) is not int or not 8000<=sample_rate<=48000 or type(max_events) is not int or not 1<=max_events<=1024:raise ValueError("Invalid audio cue budget")
    if type(include_mix_stats) is not bool or (max_overlap is not None and (type(max_overlap) is not int or not 1<=max_overlap<=1024)):raise ValueError("Invalid overlap limit")
    if type(reject_cross_scene_cues) is not bool:raise ValueError("Invalid cross-scene policy")
    policies=scene_gain_milli is not None or reject_cross_scene_cues
    if policies:jobs=list(islice(jobs,33))
    timeline=summarize_scene_job_timeline(jobs,max_total_frames=max_total_frames,max_job_frames=max_job_frames)
    if scene_gain_milli is not None and (not isinstance(scene_gain_milli,dict) or not set(scene_gain_milli)<={j["scene_id"] for j in jobs} or any(type(v) is not int or not 0<=v<=2000 for v in scene_gain_milli.values())):raise ValueError("Invalid scene gain policy")
    if policies:
        from bisect import bisect_right
        ends=[j["end_frame_exclusive"] for j in jobs]
        cuts=timeline["scene_cut_boundaries"]
    fps=timeline["fps"];frames=timeline["frames"]
    def sample(f):return (f*sample_rate+fps//2)//fps
    rows=list(islice(events,max_events+1));seen=set();cues=[]
    if len(rows)>max_events:raise ValueError("Audio cue count exceeded")
    for row in rows:
        required={"id","start_frame","end_frame_exclusive"}
        optional={"source_id","gain_milli","fade_in_frames","fade_out_frames","source_start_sample","pan_milli"}
        if not isinstance(row,dict) or not required<=set(row) or not set(row)<=required|optional:raise ValueError("Invalid audio cue")
        name,a,b=row["id"],row["start_frame"],row["end_frame_exclusive"]
        if not isinstance(name,str) or not 1<=len(name)<=128 or name in seen or type(a) is not int or type(b) is not int or not 0<=a<b<=frames:raise ValueError("Invalid audio cue bounds")
        seen.add(name);first,last=sample(a),sample(b)
        cue={"id":name,"start_frame":a,"end_frame_exclusive":b,"start_sample":first,"end_sample_exclusive":last,"samples":last-first}
        source=row.get("source_id",name);gain=row.get("gain_milli",1000);fi=row.get("fade_in_frames",0);fo=row.get("fade_out_frames",0)
        if not isinstance(source,str) or not 1<=len(source)<=128 or type(gain) is not int or not 0<=gain<=2000 or any(type(v) is not int or v<0 for v in (fi,fo)) or fi+fo>b-a:raise ValueError("Invalid cue source, gain or fade")
        if "source_id" in row:cue["source_id"]=source
        if policies:
            scene=jobs[bisect_right(ends,a)]["scene_id"]
            if reject_cross_scene_cues and bisect_right(cuts,a)<len(cuts) and cuts[bisect_right(cuts,a)]<b:raise ValueError("Cue crosses scene boundary")
            if scene_gain_milli is not None:
                gain=min(2000,(gain*scene_gain_milli.get(scene,1000)+500)//1000)
                cue["gain_milli"]=gain
        if "gain_milli" in row:cue["gain_milli"]=gain
        if "fade_in_frames" in row:cue["fade_in_samples"]=sample(a+fi)-first
        if "fade_out_frames" in row:cue["fade_out_samples"]=last-sample(b-fo)
        offset=row.get("source_start_sample",0);pan=row.get("pan_milli",0)
        if type(offset) is not int or not 0<=offset<=1536000 or offset+last-first>1536000 or type(pan) is not int or not -1000<=pan<=1000:raise ValueError("Invalid cue source slice or pan")
        if "source_start_sample" in row:cue["source_start_sample"]=offset
        if "pan_milli" in row:cue["pan_milli"]=pan
        cues.append(cue)
    cues.sort(key=lambda c:(c["start_frame"],c["id"]))
    result={"sample_rate":sample_rate,"fps":fps,"frames":frames,"total_samples":sample(frames),"cues":cues}
    if include_mix_stats or max_overlap is not None:
        stats=_cue_mix_stats(cues)
        if max_overlap is not None and stats["max_overlap"]>max_overlap:raise ValueError("Audio overlap limit exceeded")
        if include_mix_stats:result["mix_stats"]=stats
    return result


def scene_audio_windows(jobs,plan,*,max_total_frames=768,include_mix_stats=False,scene_mix_limits=None,include_longest_silence=False,max_job_frames=24):
    """Index cue intersections by contiguous scene for bounded audio review.

    Sample windows are exact; source positions retain their absolute offsets.
    Metadata only: splitting a cue for review must not reapply its fades.
    """
    if type(include_mix_stats) is not bool or type(include_longest_silence) is not bool or not isinstance(plan,dict):raise ValueError("Invalid audio plan")
    rate=plan.get("sample_rate");cues=plan.get("cues")
    if not isinstance(cues,list) or len(cues)>1024:raise ValueError("Invalid audio plan")
    review=scene_review_windows(jobs,max_total_frames=max_total_frames,sample_rate=rate,max_job_frames=max_job_frames)
    if plan.get("fps")!=review["fps"] or plan.get("frames")!=review["frames"]:raise ValueError("Audio plan timeline mismatch")
    total=review["total_samples"]
    if scene_mix_limits is not None:
        ids={w["scene_id"] for w in review["windows"]}
        if not isinstance(scene_mix_limits,dict) or scene_mix_limits.keys()-ids:raise ValueError("Invalid scene mix limit mapping")
        for limit in scene_mix_limits.values():
            if (not isinstance(limit,dict) or limit.keys()-{"max_overlap","max_silent_samples","max_silent_gap_samples"} or
                any(type(v) is not int or v<0 or v>(1024 if k=="max_overlap" else total) for k,v in limit.items())):
                raise ValueError("Invalid scene mix limit")
    if type(plan.get("total_samples")) is not int or plan["total_samples"]!=total:raise ValueError("Audio sample count mismatch")
    seen=set();rows=[]
    for c in cues:
        if not isinstance(c,dict):raise ValueError("Invalid cue")
        name,a,b=c.get("id"),c.get("start_sample"),c.get("end_sample_exclusive")
        offset=c.get("source_start_sample",0)
        if not isinstance(name,str) or not name or name in seen or type(a) is not int or type(b) is not int or not 0<=a<b<=total or type(offset) is not int or not 0<=offset or offset+b-a>1536000 or type(c.get("samples")) is not int or c["samples"]!=b-a:raise ValueError("Invalid cue bounds")
        seen.add(name);rows.append((a,b,name,offset))
    rows.sort()
    cursor=0;active=[];out=[]
    # Each sorted cue is admitted once; expired cues are discarded instead
    # of rechecking the complete prefix for every subsequent scene.
    for window in review["windows"]:
        a,b=window["start_sample"],window["end_sample_exclusive"]
        active=[r for r in active if r[1]>a]
        while cursor<len(rows) and rows[cursor][0]<b:
            active.append(rows[cursor]);cursor+=1
        intersections=[]
        for u,v,name,offset in active:
            left,right=max(a,u),min(b,v)
            if left<right:intersections.append({"id":name,"start_sample":left,"end_sample_exclusive":right,"source_start_sample":offset+left-u,"cue_offset_samples":left-u})
        row={**window,"cues":intersections}
        limit=(scene_mix_limits or {}).get(window["scene_id"])
        track_gap=include_longest_silence or (limit is not None and "max_silent_gap_samples" in limit)
        if include_mix_stats or limit is not None or track_gap:
            stats=_cue_mix_stats(intersections,scene_window=(a,b) if track_gap else None)
            row["mix_stats"]={**stats,"silent_samples":b-a-stats["covered_samples"]}
        if limit is not None:
            checks={"max_overlap":limit.get("max_overlap",1024)>=stats["max_overlap"],
                    "max_silent_samples":limit.get("max_silent_samples",b-a)>=row["mix_stats"]["silent_samples"]}
            if "max_silent_gap_samples" in limit:checks["max_silent_gap_samples"]=stats["longest_silent_gap_samples"]<=limit["max_silent_gap_samples"]
            row["mix_review"]={"passed":all(checks.values()),"checks":checks}
        out.append(row)
    result={"sample_rate":rate,"total_samples":total,"scenes":out}
    if scene_mix_limits is not None:result["passed"]=all(r.get("mix_review",{}).get("passed",True) for r in out)
    return result


def scene_review_windows(jobs,*,max_total_frames=768,sample_rate=48000,max_job_frames=24):
    """Canonical contiguous scene windows for motion and audio verification."""
    from itertools import islice
    if type(sample_rate) is not int or not 8000<=sample_rate<=48000:raise ValueError("Invalid sample rate")
    jobs=list(islice(jobs,33));timeline=summarize_scene_job_timeline(jobs,max_total_frames=max_total_frames,max_job_frames=max_job_frames)
    fps=timeline["fps"];cuts=timeline["scene_cut_boundaries"]
    ids={j["start_frame"]:j["scene_id"] for j in jobs}
    def sample(f):return (f*sample_rate+fps//2)//fps
    windows=[{"scene_id":ids[a],"start_frame":a,"end_frame_exclusive":b,"start_sample":sample(a),"end_sample_exclusive":sample(b)} for a,b in zip([0]+cuts,cuts+[timeline["frames"]])]
    return {"fps":fps,"frames":timeline["frames"],"sample_rate":sample_rate,"total_samples":sample(timeline["frames"]),"windows":windows}



def plan_scene_action_motion_limits(jobs,authored_windows,*,static_thresholds=None,max_total_frames=768,max_job_frames=24):
    """Compile shot-local authored action/hold windows for the decoded quality gate.

    Frame ranges are half-open and local to their scene. Pair limits count
    transitions wholly inside each window, never its preceding seam.
    """
    review=scene_review_windows(jobs,max_total_frames=max_total_frames,max_job_frames=max_job_frames)
    scenes={r["scene_id"]:r for r in review["windows"]}
    if len(scenes)!=len(review["windows"]) or not isinstance(authored_windows,dict) or not authored_windows or not set(authored_windows)<=set(scenes):
        raise ValueError("Invalid authored action scenes")
    if static_thresholds is not None:
        from math import isfinite
        if not isinstance(static_thresholds,dict) or not set(static_thresholds)<=set(scenes) or any(type(v) not in (int,float) or not isfinite(v) or not 0<=v<=1 for v in static_thresholds.values()):raise ValueError("Invalid authored motion thresholds")
    limits={};total=0
    for sid,scene in scenes.items():
        if sid not in authored_windows:continue
        rows=authored_windows[sid]
        if not isinstance(rows,(list,tuple)) or not 1<=len(rows)<=128:raise ValueError("Invalid authored action windows")
        total+=len(rows)
        if total>1024:raise ValueError("Authored action window budget exceeded")
        length=scene["end_frame_exclusive"]-scene["start_frame"];cursor=0;prepared=[]
        for row in rows:
            if not isinstance(row,dict) or not {"start_frame","end_frame_exclusive"}<=set(row) or set(row)-{"start_frame","end_frame_exclusive","min_active_pairs","max_active_pairs","max_static_run"} or not ({"min_active_pairs","max_active_pairs","max_static_run"}&set(row)):raise ValueError("Invalid authored action window")
            a,b=row["start_frame"],row["end_frame_exclusive"]
            if type(a) is not int or type(b) is not int or not cursor<=a<b<=length or b-a<2:raise ValueError("Invalid authored action window range")
            low=row.get("min_active_pairs",0);high=row.get("max_active_pairs",b-a-1)
            if type(low) is not int or type(high) is not int or not 0<=low<=high<=b-a-1:raise ValueError("Invalid authored action pair limit")
            prepared.append({"start_frame":a,"end_frame_exclusive":b,"min_active_pairs":low,"max_active_pairs":high});cursor=b
            if "max_static_run" in row:
                run=row["max_static_run"]
                if type(run) is not int or not 0<=run<=b-a-1:raise ValueError("Invalid authored action static run limit")
                prepared[-1]["max_static_run"]=run
        limits[sid]={"action_windows":prepared}
    for sid,value in (static_thresholds or {}).items():limits.setdefault(sid,{})["static_threshold"]=value
    return {"scene_review":review,"scene_motion_limits":limits}


def plan_scene_action_repair_jobs(jobs,repair_windows,*,context_frames=0,max_total_frames=768,max_job_frames=24):
    """Select original render jobs overlapping failed absolute scene windows.

    Output is a planning contract, not a rerender or a guarantee that cached
    outputs remain valid. Optional context is clipped to the same scene.
    Other delivery failures (audio, resolution, overall quality) are not
    covered by this action-window-only repair plan.
    """
    from itertools import islice
    if type(context_frames) is not int or not 0<=context_frames<=24:raise ValueError("Invalid repair context frames")
    rows=list(islice(jobs,33));review=scene_review_windows(rows,max_total_frames=max_total_frames,max_job_frames=max_job_frames)
    scenes={r["scene_id"]:r for r in review["windows"]}
    if len(scenes)!=len(review["windows"]) or not isinstance(repair_windows,(list,tuple)) or len(repair_windows)>1024:raise ValueError("Invalid action repair windows")
    ids=[r.get("id") for r in rows]
    if any(not isinstance(i,str) or not i or len(i)>128 for i in ids) or len(set(ids))!=len(ids):raise ValueError("Invalid repair job IDs")
    ranges={};seen=set()
    allowed={"incomplete_pairs","insufficient_motion","excess_motion","static_run"}
    for row in repair_windows:
        if not isinstance(row,dict) or set(row)!={"scene_id","start_frame","end_frame_exclusive","causes"}:raise ValueError("Invalid action repair window")
        sid,a,b,causes=(row[k] for k in ("scene_id","start_frame","end_frame_exclusive","causes"))
        if not isinstance(sid,str) or sid not in scenes or type(a) is not int or type(b) is not int or not isinstance(causes,list) or not causes or any(not isinstance(c,str) or c not in allowed for c in causes) or len(set(causes))!=len(causes):raise ValueError("Invalid action repair window")
        scene=scenes[sid];lo,hi=scene["start_frame"],scene["end_frame_exclusive"]
        key=(sid,a,b)
        if not lo<=a<b<=hi or b-a<2 or key in seen:raise ValueError("Invalid action repair window range")
        seen.add(key);ranges.setdefault(sid,[]).append((max(lo,a-context_frames),min(hi,b+context_frames)))
    # Merge overlapping context ranges once per scene, then walk ordered jobs.
    for sid,items in ranges.items():
        merged=[]
        for lo,hi in sorted(items):
            if merged and lo<=merged[-1][1]:merged[-1][1]=max(merged[-1][1],hi)
            else:merged.append([lo,hi])
        ranges[sid]=merged
    selected=[];reused=[];selected_frames=0;cursor={}
    for job in rows:
        sid=job["scene_id"];a,b=job["start_frame"],job["end_frame_exclusive"]
        spans=ranges.get(sid,[]);i=cursor.get(sid,0)
        while i<len(spans) and spans[i][1]<=a:i+=1
        cursor[sid]=i
        if i<len(spans) and spans[i][0]<b:selected.append(job["id"]);selected_frames+=job["frames"]
        else:reused.append(job["id"])
    return {"schema_version":1,"fps":review["fps"],"frames":review["frames"],"repair_windows":len(repair_windows),
            "selected_job_ids":selected,"unselected_job_ids":reused,"selected_frames":selected_frames,"unselected_frames":review["frames"]-selected_frames}


def execute_scene_action_repair_jobs(jobs,repair_windows,artifacts,*,render_job,snapshot_job,context_frames=0,max_total_frames=768,max_job_frames=24):
    """Render selected jobs and prepare verified snapshots for ordered assembly.

    Trusted callbacks: render_job(job) creates a new artifact record; snapshot_job
    (job_id, record) verifies the supplied fingerprint and creates a private copy,
    returning its path. The caller owns the private workspace and final quality
    gate. Preflight all original records and snapshot unchanged jobs before
    rendering; never request replacement of original files.
    """
    from pathlib import Path
    from copy import deepcopy
    from itertools import islice
    if not callable(render_job) or not callable(snapshot_job):raise ValueError("Invalid repair callbacks")
    rows=list(islice(jobs,33))
    plan=plan_scene_action_repair_jobs(rows,repair_windows,context_frames=context_frames,max_total_frames=max_total_frames,max_job_frames=max_job_frames)
    selected=set(plan["selected_job_ids"]);ids={r["id"] for r in rows}
    if not isinstance(artifacts,dict) or set(artifacts)!=ids:raise ValueError("Invalid repair artifact mapping")
    def record(value):
        if not isinstance(value,dict) or set(value)!={"path","fingerprint"} or not isinstance(value["path"],str) or not value["path"]:raise ValueError("Invalid repair artifact record")
        fp=value["fingerprint"]
        if not isinstance(fp,dict) or set(fp)!={"schema_version","bytes","sha256"} or type(fp["schema_version"]) is not int or fp["schema_version"]!=1 or type(fp["bytes"]) is not int or not 0<fp["bytes"]<=512*1024*1024 or not isinstance(fp["sha256"],str) or len(fp["sha256"])!=64 or any(c not in "0123456789abcdef" for c in fp["sha256"]):raise ValueError("Invalid repair artifact fingerprint")
        return Path(value["path"]).resolve()
    original={key:record(value) for key,value in artifacts.items()}
    if len(set(original.values()))!=len(original):raise ValueError("Duplicate repair artifact path")
    occupied=set(original.values());snapshots={}
    def snapshot(jid,value):
        # Enforce independent snapshots, not a direct reference to old outputs.
        path=Path(snapshot_job(jid,deepcopy(value))).resolve(strict=True)
        if not path.is_file() or path in occupied:raise ValueError("Repair snapshot must be independent")
        occupied.add(path);snapshots[jid]=str(path)
    for row in rows:
        jid=row["id"]
        if jid not in selected:snapshot(jid,artifacts[jid])
    for row in rows:
        jid=row["id"]
        if jid not in selected:continue
        result=render_job(deepcopy(row));new=record(result)
        if new in occupied:raise ValueError("Repair render must create an independent artifact")
        occupied.add(new);snapshot(jid,result)
    return {**plan,"rendered_jobs":len(selected),"reused_jobs":len(rows)-len(selected),
            "clips":[{"path":snapshots[r["id"]],"frames":r["frames"]} for r in rows]}


def select_localized_action_repair_windows(delivery):
    """Narrow static or repairable static-plus-deficit windows with complete evidence.

    Missing, truncated, conflicting or malformed hints conservatively fall
    back to the original source windows. Original delivery reasons stay intact.
    The inspection and delivery report are produced by a trusted quality gate.
    """
    original=delivery.get("action_repair_windows",[])
    hints=delivery.get("localized_action_repair_windows")
    inspection=delivery.get("inspection",{})
    rows=inspection.get("scene_motion") if isinstance(inspection,dict) else None
    if not isinstance(hints,list) or not isinstance(rows,list) or not hints or len(hints)>1024 or len(rows)>257:return original
    def identity(sid,a,b):
        if isinstance(sid,str) and type(a) is int and type(b) is int and 0<=a<b:return (sid,a,b)
        return None
    evidence={}
    for row in rows:
        if not isinstance(row,dict):return original
        wins=row.get("action_windows",[])
        if not isinstance(wins,list) or len(wins)>128:return original
        for w in wins:
            if not isinstance(w,dict):return original
            key=identity(row.get("scene_id"),w.get("start_frame"),w.get("end_frame_exclusive"))
            if key is None or key in evidence:return original
            evidence[key]=w
    localized={}
    for h in hints:
        if not isinstance(h,dict):return original
        key=identity(h.get("scene_id"),h.get("source_start_frame"),h.get("source_end_frame_exclusive"))
        if key is None or key in localized:return original
        w=evidence.get(key,{})
        spans=h.get("spans")
        limit=w.get("max_static_run_limit");count=w.get("static_repair_span_count")
        if (not isinstance(spans,list) or not 1<=len(spans)<=32 or type(count) is not int or count!=len(spans) or
            w.get("static_repair_spans_truncated") is not False or w.get("static_repair_spans")!=spans or
            type(limit) is not int or limit<0 or w.get("pairs")!=key[2]-key[1]-1 or
            type(w.get("active_pairs")) is not int or type(w.get("min_active_pairs")) is not int or type(w.get("max_active_pairs")) is not int or
            not 0<=w["active_pairs"]<=w["max_active_pairs"]<=w["pairs"] or not 0<=w["min_active_pairs"]<=w["max_active_pairs"]):continue
        deficit=max(0,w["min_active_pairs"]-w["active_pairs"])
        causes=["insufficient_motion","static_run"] if deficit else ["static_run"]
        cursor=key[1];prepared=[]
        for span in spans:
            if not isinstance(span,list) or len(span)!=2 or any(type(v) is not int for v in span):break
            a,b=span
            if not cursor<=a<b<=key[2] or b-a-1<=limit:break
            prepared.append({"scene_id":key[0],"start_frame":a,"end_frame_exclusive":b,"causes":causes});cursor=b
        if len(prepared)==len(spans) and max(b-a-1 for a,b in spans)==w.get("max_static_run") and sum(b-a-1 for a,b in spans)>=deficit:
            localized[key]=prepared
    selected=[]
    for w in original:
        key=identity(w.get("scene_id"),w.get("start_frame"),w.get("end_frame_exclusive"))
        candidate=localized.get(key)
        selected.extend(candidate if candidate and candidate[0]["causes"]==w.get("causes") else [w])
        if len(selected)>1024:return original
    return selected


def run_bounded_scene_action_repairs(jobs,initial_delivery,artifacts,*,render_job,snapshot_job,assemble_attempt,max_attempts=2,max_rendered_frames=48,context_frames=0,max_total_frames=768,use_localized_static_repairs=False,max_job_frames=24):
    """Retry action-window-only failures within explicit attempt/frame budgets.

    Trusted callbacks receive a 1-based attempt number. Assembly must enforce the
    actual delivery gate and publish only on pass. No retry for non-action
    failures, identical replacements or repeated rejected complete artifact states; original artifacts remain
    independent. Reports describe completed attempts, not predicted quality.
    """
    from copy import deepcopy
    from itertools import islice
    if type(use_localized_static_repairs) is not bool:raise ValueError("Invalid localized repair setting")
    if type(max_attempts) is not int or not 1<=max_attempts<=5 or type(max_rendered_frames) is not int or not 1<=max_rendered_frames<=3840:
        raise ValueError("Invalid repair retry budget")
    if not all(callable(cb) for cb in (render_job,snapshot_job,assemble_attempt)):
        raise ValueError("Invalid repair retry callbacks")
    rows=list(islice(jobs,33))
    current=deepcopy(artifacts);delivery=deepcopy(initial_delivery);history=[];total=0;assembly=None
    rejected_states=set()
    def artifact_state(records):
        return tuple((jid,record["fingerprint"]["bytes"],record["fingerprint"]["sha256"]) for jid,record in sorted(records.items()))
    def verify(report):
        if not isinstance(report,dict) or type(report.get("passed")) is not bool or not isinstance(report.get("reasons"),list) or any(not isinstance(s,str) or not s for s in report["reasons"]):
            raise ValueError("Invalid repair delivery report")
        windows=report.get("action_repair_windows",[])
        plan=plan_scene_action_repair_jobs(rows,windows,context_frames=context_frames,max_total_frames=max_total_frames,max_job_frames=max_job_frames)
        selected_windows=select_localized_action_repair_windows(report) if use_localized_static_repairs else windows
        if selected_windows!=windows:plan=plan_scene_action_repair_jobs(rows,selected_windows,context_frames=context_frames,max_total_frames=max_total_frames,max_job_frames=max_job_frames)
        if report["passed"] and (report["reasons"] or windows):
            raise ValueError("Inconsistent repair delivery report")
        expected={"scene_action_window:"+w["scene_id"]+":"+str(w["start_frame"]) for w in windows}
        return plan, bool(expected) and set(report["reasons"])==expected,selected_windows
    def result(status):
        return {"schema_version":1,"status":status,"passed":delivery["passed"],"published":bool(assembly and assembly["published"]),
                "attempts":history,"rendered_frames":total,"delivery":delivery,"assembly":assembly}
    for attempt in range(1,max_attempts+1):
        plan,eligible,selected_windows=verify(delivery)
        if delivery["passed"]:return result("passed" if history else "already_passed")
        if not eligible:return result("non_action_failure")
        if total+plan["selected_frames"]>max_rendered_frames:return result("frame_budget")
        replacements={}
        def render(row):
            record=render_job(row,attempt);replacements[row["id"]]=deepcopy(record);return record
        repair=execute_scene_action_repair_jobs(rows,selected_windows,current,render_job=render,
            snapshot_job=lambda jid,record:snapshot_job(jid,record,attempt),context_frames=context_frames,max_total_frames=max_total_frames,max_job_frames=max_job_frames)
        total+=repair["selected_frames"]
        entry={"attempt":attempt,"selected_job_ids":repair["selected_job_ids"],"selected_frames":repair["selected_frames"],"reused_jobs":repair["reused_jobs"]}
        history.append(entry)
        if all(value["fingerprint"]==current[jid]["fingerprint"] for jid,value in replacements.items()):
            entry["status"]="no_progress";return result("no_progress")
        # The input mapping and new records have been validated by execute.
        # Repeating a previously rejected *complete* asset state cannot
        # improve a deterministic delivery gate; avoid redundant assembly.
        rejected_states.add(artifact_state(current))
        current.update(replacements)
        if artifact_state(current) in rejected_states:
            entry.update(status="no_progress",reason="repeated_artifact_state")
            return result("no_progress")
        assembly=assemble_attempt(repair["clips"],attempt)
        if not isinstance(assembly,dict) or type(assembly.get("published")) is not bool:
            raise ValueError("Invalid repair assembly report")
        delivery=deepcopy(assembly.get("delivery"));verify(delivery)
        if assembly["published"]!=delivery["passed"]:
            raise ValueError("Inconsistent repair publication")
        entry.update(status="passed" if delivery["passed"] else "rejected",reasons=delivery["reasons"])
        if delivery["passed"]:return result("passed")
    return result("attempt_limit")
