"""Reusable procedural footwork and body weight shifts."""
from math import sin,pi

def footwork(t,cycle=1.2,stride=18):
    if cycle<=0 or stride<0:raise ValueError("Invalid footwork")
    phase=(t/cycle)%1
    a=2*pi*phase
    return {"left":(stride*sin(a),-stride*.35*max(0,sin(a))),"right":(-stride*sin(a),-stride*.35*max(0,-sin(a))),"body":(stride*.12*sin(a),-stride*.08*(1-abs(sin(a))))}
