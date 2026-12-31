"""Camera impulse driven by the same scripted swept-contact events as VFX."""
from math import isfinite
from .action import shake_offset

def contact_camera_motion(phase,contacts,*,scale=1.,recovery=.25,max_pixels=5.):
    """Return normalized zoom pulse and bounded pixel offset.

    No pulse before an actual detected entry; each event decays independently.
    Multiple impacts add but are clipped to prevent excessive jitter.
    """
    if not all(isfinite(x) for x in (phase,scale,recovery,max_pixels)) or phase<0 or scale<=0 or recovery<=0 or max_pixels<0:
        raise ValueError("Invalid camera impulse parameters")
    pulse=dx=dy=0.
    limit=max_pixels*scale
    for event in contacts:
        strength=event.strength
        if not isfinite(event.phase) or event.phase<0 or not isfinite(strength) or not 0<=strength<=1:
            raise ValueError("Invalid contact impulse")
        elapsed=phase-event.phase
        if not 0<=elapsed<recovery:continue
        weight=.25+.75*strength
        fade=(1-elapsed/recovery)**2
        pulse+=weight*fade
        ox,oy=shake_offset(elapsed,amplitude=limit*weight,decay=12)
        dx+=ox*fade;dy+=oy*fade
    return min(1.,pulse),max(-limit,min(limit,dx)),max(-limit,min(limit,dy))
