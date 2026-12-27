"""Deterministic secondary motion for hair and cloth control points."""
import math

def follow_chain(points,target,dt,stiffness=12,damping=5):
    if dt<0 or stiffness<0 or damping<0:raise ValueError("Invalid dynamics")
    result=[]
    anchor=target
    for x,y,vx,vy in points:
        decay=math.exp(-damping*dt)
        vx=(vx+(anchor[0]-x)*stiffness*dt)*decay
        vy=(vy+(anchor[1]-y)*stiffness*dt)*decay
        x+=vx*dt;y+=vy*dt
        result.append((x,y,vx,vy))
        anchor=(x,y)
    return result
