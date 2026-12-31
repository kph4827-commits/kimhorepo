"""Bounded diagnostic for isolated, originally synthesized duel impact effects."""
import json,subprocess,math
import numpy as np

def assess_impact_onsets(samples,rate,audio_start,contacts,*,max_audio_offset_ms=25.,max_av_offset_ms=45.,search_ms=80.,threshold=.025,min_energy_ratio=None,effect_tail_seconds=.24,sustain_blocks=2):
    """Detect first sustained RMS crossing in a short window, not acoustic semantics.

    Inputs are a zero-based decoded PCM mono stream plus its presentation
    origin, and contact rows from the preview video timestamp inspection.
    """
    for x in (max_audio_offset_ms,max_av_offset_ms,search_ms,threshold):
        if type(x) not in (int,float) or not math.isfinite(x) or x<=0:raise ValueError("Invalid audio timing policy")
    if not 8000<=rate<=48000 or search_ms>120 or threshold>=1:raise ValueError("Invalid audio analysis settings")
    if min_energy_ratio is not None and (type(min_energy_ratio) not in (int,float) or not math.isfinite(min_energy_ratio) or min_energy_ratio<1):raise ValueError("Invalid energy ratio")
    if type(effect_tail_seconds) not in (int,float) or not math.isfinite(effect_tail_seconds) or not .01<=effect_tail_seconds<=1:raise ValueError("Invalid effect tail")
    samples=np.asarray(samples,dtype=np.float64)
    if samples.ndim!=1 or len(samples)>rate*3 or not np.all(np.isfinite(samples)):raise ValueError("Invalid preview PCM")
    if type(sustain_blocks) is not int or not 2<=sustain_blocks<=16:raise ValueError("Invalid sustain block count")
    from itertools import islice
    contacts=tuple(islice(contacts,17))
    if len(contacts)>16:raise ValueError("Too many contacts")
    origin_ok=type(audio_start) in (int,float) and math.isfinite(audio_start)
    rows=[];block=max(1,round(rate*.002));window=search_ms/1000
    for i,c in enumerate(contacts):
        t=c["event_phase_seconds"];v=c.get("decoded_pts_seconds")
        if type(t) not in (int,float) or not math.isfinite(t) or not 0<=t<=2:raise ValueError("Invalid contact phase")
        if i and t<contacts[i-1]["event_phase_seconds"]:raise ValueError("Unsorted contacts")
        row={"contact_index":c["contact_index"],"event_phase_seconds":t,"video_pts_seconds":v,"audio_onset_seconds":None,"audio_offset_ms":None,"av_offset_ms":None}
        if not origin_ok or type(v) not in (int,float) or not math.isfinite(v) or not len(samples):
            row.update(status="inconclusive",reason="missing_audio_or_video_metadata")
        elif i and t-contacts[i-1]["event_phase_seconds"]<effect_tail_seconds+window:
            row.update(status="inconclusive",reason="overlapping_effect_window")
        else:
            lo=round((t-window-audio_start)*rate);hi=round((t+window-audio_start)*rate)
            if lo<0 or hi>len(samples) or hi-lo<(sustain_blocks+1)*block:
                row.update(status="inconclusive",reason="insufficient_audio_coverage")
            else:
                starts=range(lo,hi-block+1,block)
                blocks=samples[lo:lo+len(starts)*block].reshape(-1,block)
                rms=np.sqrt(np.mean(np.square(blocks),axis=1))
                if rms[0]>=threshold:
                    row.update(status="inconclusive",reason="energy_at_window_start")
                else:
                    hits=np.lib.stride_tricks.sliding_window_view(rms[1:]>=threshold,sustain_blocks).all(axis=1)
                    idx=int(np.argmax(hits))+1 if hits.any() else None
                    if idx is None:
                        row.update(status="fail",reason="no_sustained_impulse")
                    else:
                        # Compare sustained onset energy to the immediately preceding window.
                        # Floor at a small positive value; this is a diagnostic, not a calibrated probability.
                        background=float(np.sqrt(np.mean(np.square(rms[:idx]))))
                        active=float(np.sqrt(np.mean(np.square(rms[idx:idx+sustain_blocks]))))
                        ratio=active/max(background,1e-9)
                        row.update(onset_rms=active,background_rms=background,energy_ratio=ratio)
                        if min_energy_ratio is not None and ratio<min_energy_ratio:
                            row.update(status="inconclusive",reason="low_energy_separation")
                            rows.append(row);continue
                        onset=audio_start+starts[idx]/rate;delta=(onset-t)*1000;av=(onset-v)*1000
                        ok=abs(delta)<=max_audio_offset_ms and abs(av)<=max_av_offset_ms
                        row.update(status="pass" if ok else "fail",reason="within_tolerance" if ok else "offset_exceeded",
                                   audio_onset_seconds=onset,audio_offset_ms=delta,av_offset_ms=av)
        rows.append(row)
    status="fail" if any(x["status"]=="fail" for x in rows) else "pass" if rows and all(x["status"]=="pass" for x in rows) else "inconclusive"
    return {"status":status,"contacts":rows,"sample_rate":rate,"audio_stream_start_seconds":audio_start if origin_ok else None,
            "max_audio_offset_ms":max_audio_offset_ms,"max_av_offset_ms":max_av_offset_ms,"search_ms":search_ms,"rms_threshold":threshold,"min_energy_ratio":min_energy_ratio,"effect_tail_seconds":effect_tail_seconds,"sustain_blocks":sustain_blocks,
            "notes":"Isolated impact-only audio; RMS crossing is approximate, not semantic or perceptual sync."}

def inspect_duel_audio_sync(movie,contacts,**policy):
    """Read bounded audio metadata and 2.25 seconds of decoded mono PCM."""
    probe=subprocess.check_output(["ffprobe","-v","error","-select_streams","a:0","-show_entries","stream=start_time","-of","json",str(movie)],timeout=30)
    streams=json.loads(probe).get("streams",[]);origin=None;pcm=np.array([])
    if streams:
        try:origin=float(streams[0]["start_time"])
        except (ValueError,KeyError,TypeError):pass
        raw=subprocess.check_output(["ffmpeg","-v","error","-i",str(movie),"-map","0:a:0","-t","2.25","-ac","1","-ar","16000","-f","s16le","pipe:1"],timeout=30)
        pcm=np.frombuffer(raw,dtype="<i2").astype(np.float64)/32768.
    return assess_impact_onsets(pcm,16000,origin,contacts,**policy)
