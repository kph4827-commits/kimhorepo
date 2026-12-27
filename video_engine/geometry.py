import math

def lerp(a,b,t):return a+(b-a)*t

def bezier(a,b,c,d,t):
    t=max(0,min(1,t))
    return tuple((1-t)**3*x+3*(1-t)**2*t*y+3*(1-t)*t*t*z+t**3*w for x,y,z,w in zip(a,b,c,d))

def distance(a,b):return math.dist(a,b)

def angle(a,b):return math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))

def bounds_overlap(a,b):return a[0]<b[2] and b[0]<a[2] and a[1]<b[3] and b[1]<a[3]
