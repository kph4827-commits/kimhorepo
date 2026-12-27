"""Simple deterministic animation physics."""
from math import exp

def ballistic(origin,velocity,t,gravity=9.81):
    return (origin[0]+velocity[0]*t,origin[1]+velocity[1]*t+.5*gravity*t*t)

def damped(value,target,t,rate=5):
    return target+(value-target)*exp(-max(0,t)*max(0,rate))

def reflect(velocity,normal,restitution=.8):
    from math import hypot
    length=hypot(*normal)
    if not length:raise ValueError("Zero normal")
    n=tuple(v/length for v in normal)
    dot=sum(a*b for a,b in zip(velocity,n))
    return tuple(v-(1+max(0,min(1,restitution)))*dot*k for v,k in zip(velocity,n))
