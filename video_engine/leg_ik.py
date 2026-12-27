"""Fixed-length 2D leg geometry with a ground-aware stance solver."""
from dataclasses import dataclass
from math import isfinite,hypot
from .arm_ik import solve_arm

@dataclass(frozen=True)
class LegPose:
    hip: tuple[float,float]
    knee: tuple[float,float]
    ankle: tuple[float,float]
    clamped: bool

def solve_leg(hip,target,thigh=28.,shin=28.,bend=1,ground_y=None):
    """Clamp requested foot to the ground plane before two-bone solving.

    Reachability remains authoritative: an unreachable planted target is
    reported clamped rather than distorting limb length.
    """
    if ground_y is not None:
        if not isfinite(ground_y):raise ValueError("Invalid ground")
        target=(target[0],min(target[1],ground_y))
    arm=solve_arm(hip,target,thigh,shin,bend)
    return LegPose(arm.shoulder,arm.elbow,arm.hand,arm.clamped)
