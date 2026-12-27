"""Bounded screen-space planted/swing foot targets for looped choreography."""
from math import floor,isfinite,sin,pi

def planted_feet(t,root_at,*,scale=1.,direction=1,phase_offset=0.,max_offset=32.,lift=10.):
    """Alternating one-second stance and swing on a two-second periodic root path.

    During stance, target x is fixed to the root at touchdown plus the foot's
    rest offset. During swing, interpolate anchors and lift the target. Offsets
    are limited for leg reach; IK and raster rounding may alter final contacts.
    """
    if not callable(root_at) or not all(isfinite(v) for v in (t,scale,phase_offset,max_offset,lift)) or scale<=0 or direction not in (-1,1) or not 0<=max_offset<=40 or not 0<=lift<=30:
        raise ValueError("Invalid foot target controls")
    root=root_at(t)
    def sample(offset):
        u=t+phase_offset+offset
        cycle=floor(u/2)*2;phase=u-cycle
        start=cycle-phase_offset-offset
        a=root_at(start);b=root_at(start+2)
        if not all(isfinite(x) for x in (a,b,root)):raise ValueError("Invalid root path")
        if phase<1:anchor=a;y=0.
        else:
            x=phase-1;blend=x*x*(3-2*x);anchor=a+(b-a)*blend;y=-lift*sin(pi*x)
        dx=(anchor-root)/scale*direction
        return (max(-max_offset,min(max_offset,dx)),y)
    return {"left":sample(0.),"right":sample(1.)}
