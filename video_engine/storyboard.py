"""Validated reusable scene descriptions."""
from dataclasses import dataclass
from math import isfinite

_CAMERAS=("wide","medium","close","tracking","low_angle","duel_tracking","high_angle","side_profile","orbit")

@dataclass(frozen=True)
class Shot:
    name:str
    seconds:float
    camera:str="wide"
    transition:str="cut"
    def __post_init__(self):
        if not self.name or not isfinite(self.seconds) or self.seconds<=0:raise ValueError("Invalid shot")
        if self.camera not in _CAMERAS:raise ValueError("Invalid camera")
        if self.transition not in ("cut","fade","wipe"):raise ValueError("Invalid transition")

def shot_at(shots,t):
    if t<0:raise ValueError("Negative time")
    start=0
    for shot in shots:
        if t<start+shot.seconds:return shot,t-start
        start+=shot.seconds
    return None,0


class ShotTimeline:
    """Reusable binary-search shot lookup for repeated frame/time queries."""
    def __init__(self,shots):
        from itertools import islice
        self.shots=tuple(islice(shots,513))
        if not 1<=len(self.shots)<=512 or any(not isinstance(s,Shot) for s in self.shots):raise ValueError("Invalid timeline shots")
        ends=[];total=0.
        for shot in self.shots:
            total+=shot.seconds
            if not isfinite(total) or (ends and total<=ends[-1]):raise ValueError("Invalid cumulative duration")
            ends.append(total)
        self.ends=tuple(ends);self.duration=total
    def at(self,t):
        from bisect import bisect_right
        if type(t) not in (int,float) or not isfinite(t) or t<0:raise ValueError("Invalid timeline time")
        i=bisect_right(self.ends,t)
        if i==len(self.shots):return None,0
        return self.shots[i],t-(self.ends[i-1] if i else 0)

    def iter_at(self,times,*,max_queries=None):
        """Look up nondecreasing timestamps in a single timeline sweep."""
        from bisect import bisect_right
        if max_queries is not None and (type(max_queries) is not int or max_queries<1):raise ValueError("Invalid query budget")
        i=0;previous=None
        for count,t in enumerate(times):
            if max_queries is not None and count>=max_queries:raise ValueError("Timeline query budget exceeded")
            if type(t) not in (int,float) or not isfinite(t) or t<0 or (previous is not None and t<previous):raise ValueError("Invalid ordered timeline time")
            if previous is None:i=bisect_right(self.ends,t)
            else:
                # Dense streams sweep; long jumps seek instead of visiting every boundary.
                if i<len(self.ends) and t>=self.ends[i]:
                    if i+8<len(self.ends) and t>=self.ends[i+8]:i=bisect_right(self.ends,t,i+8)
                    else:
                        i+=1
                        while i<len(self.ends) and t>=self.ends[i]:i+=1
            previous=t
            yield (self.shots[i],t-(self.ends[i-1] if i else 0)) if i<len(self.shots) else (None,0)

    def frame_ranges(self,fps=24):
        """Map cumulative shot boundaries to the scene contract's frame grid."""
        from math import floor
        if type(fps) is not int or not 1<=fps<=120:raise ValueError("Invalid frame rate")
        start=0
        for shot,end_seconds in zip(self.shots,self.ends):
            end=floor(end_seconds*fps+.5)
            if end<=start:raise ValueError("Scene has no frames at requested rate")
            yield shot,start,end
            start=end

    def iter_frames(self,fps=24,*,max_frames=100000):
        """Yield (shot, absolute frame index, local frame index) without a frame list."""
        if type(max_frames) is not int or not 1<=max_frames<=100000:raise ValueError("Invalid frame limit")
        ranges=tuple(self.frame_ranges(fps))
        if ranges[-1][2]>max_frames:raise ValueError("Timeline frame limit exceeded")
        for shot,first,end in ranges:
            for absolute in range(first,end):
                yield shot,absolute,absolute-first

    def frame_index(self,fps=24,*,max_frames=100000):
        """Compile reusable frame-index lookup on the same rounded shot grid."""
        return FrameTimeline(self,fps=fps,max_frames=max_frames)


class FrameTimeline:
    def __init__(self,timeline,*,fps=24,max_frames=100000):
        if type(max_frames) is not int or not 1<=max_frames<=100000:raise ValueError("Invalid frame limit")
        self.ranges=tuple(timeline.frame_ranges(fps));self.fps=fps
        self.ends=tuple(end for _,_,end in self.ranges)
        by_name={};by_camera={};by_transition={}
        for i,(shot,_,_) in enumerate(self.ranges):
            by_name.setdefault(shot.name,[]).append(i);by_camera.setdefault(shot.camera,[]).append(i);by_transition.setdefault(shot.transition,[]).append(i)
        self._transition_indices={name:tuple(indices) for name,indices in by_transition.items()}
        self._camera_indices={name:tuple(indices) for name,indices in by_camera.items()}
        self._shot_indices={name:tuple(indices) for name,indices in by_name.items()}
        self._shot_names=frozenset(by_name)
        self.frame_count=self.ends[-1]
        if self.frame_count>max_frames:raise ValueError("Timeline frame limit exceeded")
    def at(self,frame):
        from bisect import bisect_right
        if type(frame) is not int or frame<0:raise ValueError("Invalid frame index")
        index=bisect_right(self.ends,frame)
        if index==len(self.ranges):return None,0
        shot,first,_=self.ranges[index]
        return shot,frame-first

    def iter_shot_spans(self,start,end,*,shot_names=None,camera_names=None,transition_names=None):
        """Yield (shot, clipped start, clipped end, local start) without per-frame expansion."""
        from bisect import bisect_right
        if type(start) is not int or type(end) is not int or not 0<=start<=end<=self.frame_count:raise ValueError("Invalid frame span")
        if shot_names is not None:
            if not isinstance(shot_names,(list,tuple,set,frozenset)) or not 1<=len(shot_names)<=512 or any(not isinstance(name,str) or not name for name in shot_names):raise ValueError("Invalid shot selection")
            shot_names=frozenset(shot_names)
            if not shot_names.issubset(self._shot_names):raise ValueError("Unknown shot selection")
        if camera_names is not None:
            if not isinstance(camera_names,(list,tuple,set,frozenset)) or not 1<=len(camera_names)<=len(_CAMERAS) or any(name not in _CAMERAS for name in camera_names):raise ValueError("Invalid camera selection")
            camera_names=frozenset(camera_names)
        if transition_names is not None:
            if not isinstance(transition_names,(list,tuple,set,frozenset)) or not 1<=len(transition_names)<=3 or any(name not in ("cut","fade","wipe") for name in transition_names):raise ValueError("Invalid transition selection")
            transition_names=frozenset(transition_names)
        if start==end:return
        index=bisect_right(self.ends,start)
        stop=bisect_right(self.ends,end-1)+1
        def selected(names,mapping):
            result=set()
            for name in names:
                candidates=mapping.get(name,())
                result.update(candidates[bisect_right(candidates,index-1):bisect_right(candidates,stop-1)])
            return result
        indices=None
        for names,mapping in ((shot_names,self._shot_indices),(camera_names,self._camera_indices),(transition_names,self._transition_indices)):
            if names is not None:
                subset=selected(names,mapping)
                indices=subset if indices is None else indices&subset
                if not indices:return
        indices=range(index,stop) if indices is None else sorted(indices)
        for i in indices:
            shot,first,last=self.ranges[i]
            if first>=end:break
            clipped=max(start,first)
            yield shot,clipped,min(end,last),clipped-first

    def iter_transition_boundaries(self,start,end,*,transition_names=None,camera_names=None,shot_names=None):
        """Yield authored shot-entry boundaries in the half-open frame interval.

        The initial shot is excluded; clipped spans never invent a transition.
        """
        for shot,first,last,local in self.iter_shot_spans(start,end,shot_names=shot_names,camera_names=camera_names,transition_names=transition_names):
            if first and local==0:
                yield first,shot.transition,shot.name

    def iter_span(self,start,end,*,step=1,shot_names=None,camera_names=None,transition_names=None):
        """Yield frames on a stride anchored at start, without visiting skipped frames."""
        if type(step) is not int or step<1:raise ValueError("Invalid frame step")
        for shot,first,last,local in self.iter_shot_spans(start,end,shot_names=shot_names,camera_names=camera_names,transition_names=transition_names):
            sample=first+(start-first)%step
            for frame in range(sample,last,step):
                yield shot,frame,local+frame-first

    def _batch_plan(self,start,end,*,max_frames=24,min_frames=1,max_batches=None,shot_names=None,max_total_frames=None,camera_names=None,transition_names=None):
        """Return validated shot spans with batch counts, without expanding jobs."""
        if type(max_frames) is not int or type(min_frames) is not int or not 1<=min_frames<=max_frames<=100000:raise ValueError("Invalid batch size")
        if max_batches is not None and (type(max_batches) is not int or max_batches<1):raise ValueError("Invalid batch count limit")
        if max_total_frames is not None and (type(max_total_frames) is not int or max_total_frames<1):raise ValueError("Invalid total frame budget")
        spans=self.iter_shot_spans(start,end,shot_names=shot_names,camera_names=camera_names,transition_names=transition_names)
        def plan():
            total=total_frames=0
            for shot,first,last,local in spans:
                n=last-first;chunks=(n+max_frames-1)//max_frames
                if n<chunks*min_frames:raise ValueError("Shot span cannot satisfy batch bounds")
                total+=chunks;total_frames+=n
                if max_total_frames is not None and total_frames>max_total_frames:raise ValueError("Total frame budget exceeded")
                if max_batches is not None and total>max_batches:raise ValueError("Batch count limit exceeded")
                yield shot,first,last,local,chunks
        return tuple(plan()) if min_frames>1 or max_batches is not None or max_total_frames is not None else plan()

    def iter_batches(self,start,end,*,max_frames=24,min_frames=1,max_batches=None,shot_names=None,max_total_frames=None,camera_names=None,transition_names=None):
        """Yield bounded shot-local ranges; optional minimum avoids undersized tails."""
        for shot,first,last,local,chunks in self._batch_plan(start,end,max_frames=max_frames,min_frames=min_frames,max_batches=max_batches,shot_names=shot_names,max_total_frames=max_total_frames,camera_names=camera_names,transition_names=transition_names):
            batch=first
            for remaining in range(chunks-1,-1,-1):
                stop=batch+min(max_frames,last-batch-remaining*min_frames)
                yield shot,batch,stop,local+batch-first
                batch=stop

    def _validate_render_bounds(self,max_frames,min_frames,max_jobs,camera_override):
        if not 24<=self.fps<=60 or type(max_frames) is not int or type(min_frames) is not int or not 2<=min_frames<=max_frames<=24 or type(max_jobs) is not int or not 1<=max_jobs<=32:raise ValueError("Invalid render job bounds")
        if camera_override is not None and camera_override not in _CAMERAS:raise ValueError("Invalid camera override")
    def iter_render_jobs(self,start,end,*,max_frames=24,min_frames=2,max_jobs=32,shot_names=None,camera_override=None,max_total_frames=None,camera_names=None,transition_names=None,continuous_orbit=False):
        """Yield bounded render-cache compatible jobs directly from shot spans."""
        if type(continuous_orbit) is not bool:raise ValueError("Invalid continuous orbit setting")
        from bisect import bisect_right
        self._validate_render_bounds(max_frames,min_frames,max_jobs,camera_override)
        for shot,first,last,local in self.iter_batches(start,end,max_frames=max_frames,min_frames=min_frames,max_batches=max_jobs,shot_names=shot_names,max_total_frames=max_total_frames,camera_names=camera_names,transition_names=transition_names):
            job={"shot_name":shot.name,"camera":shot.camera if camera_override is None else camera_override,"fps":self.fps,"start_frame":first,
                   "end_frame_exclusive":last,"frames":last-first,"scene_start_frame":local}
            if continuous_orbit and job["camera"]=="orbit":
                shot_index=bisect_right(self.ends,first)
                job.update(orbit_frame_offset=local,orbit_total_frames=self.ends[shot_index]-(first-local))
            yield job

    def summarize_render_jobs(self,start,end,*,include_shots=False,include_transitions=False,max_frames=24,min_frames=2,max_jobs=32,shot_names=None,camera_override=None,max_total_frames=None,camera_names=None,transition_names=None):
        """Count work directly from shot spans; no per-job dictionaries or loops."""
        if type(include_shots) is not bool or type(include_transitions) is not bool:raise ValueError("Invalid shot summary setting")
        self._validate_render_bounds(max_frames,min_frames,max_jobs,camera_override)
        count=frames=0;cameras={};shots={};transitions={}
        for shot,first,last,_,chunks in self._batch_plan(start,end,max_frames=max_frames,min_frames=min_frames,max_batches=max_jobs,shot_names=shot_names,max_total_frames=max_total_frames,camera_names=camera_names,transition_names=transition_names):
            n=last-first;count+=chunks;frames+=n
            camera=shot.camera if camera_override is None else camera_override
            cameras[camera]=cameras.get(camera,0)+n
            if include_shots:shots[shot.name]=shots.get(shot.name,0)+n
            if include_transitions:transitions[shot.transition]=transitions.get(shot.transition,0)+n
        result={"jobs":count,"frames":frames,"camera_frames":cameras,"fps":self.fps}
        if include_shots:result["shot_frames"]=shots
        if include_transitions:result["transition_frames"]=transitions
        return result
