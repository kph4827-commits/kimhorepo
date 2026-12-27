"""Reusable animation easing curves."""
import math

def ease(t,mode="smooth"):
    t=max(0.,min(1.,float(t)))
    curves={"linear":lambda:t,"smooth":lambda:t*t*(3-2*t),"in_quad":lambda:t*t,"out_quad":lambda:1-(1-t)**2,"in_out_sine":lambda:(1-math.cos(math.pi*t))/2,"smoother":lambda:t**3*(t*(6*t-15)+10)}
    if mode not in curves:raise ValueError("Unknown easing")
    return curves[mode]()
