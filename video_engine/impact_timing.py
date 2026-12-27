"""Reusable impact timing envelope for action choreography."""
import math

def impact_envelope(t,hit,anticipation=.18,recovery=.25):
    if anticipation<=0 or recovery<=0:raise ValueError("Invalid timing")
    d=t-hit
    if d<0:
        return max(0,1+d/anticipation)**2
    return max(0,1-d/recovery)**2

def hit_stop(t,hits,hold=.065):
    if hold<0:raise ValueError("Invalid hold")
    elapsed=max(0,t)
    for hit in sorted(set(hits)):
        if hit<0:raise ValueError("Negative hit")
        elapsed-=min(hold,max(0,elapsed-hit))
    return elapsed
