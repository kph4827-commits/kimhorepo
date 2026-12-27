import unittest
from video_engine.choreography import Beat
from video_engine.duel_contact import DuelPattern,DuelPair,RootBeat
from video_engine.planted_feet import stance_motion_report
from video_engine.pose_fighter import fighter_ankles,fighter_leg_points
class StanceDiagnosticsTests(unittest.TestCase):
    def pair(self,plant=True,roots=()):
        p=DuelPattern((Beat(0,25,0,1),Beat(2,25,0,1)))
        return DuelPair(p,p,roots,plant)
    def test_static_root(self):
        r=stance_motion_report(self.pair(),640,360,ik=False,samples_per_second=24)
        self.assertEqual(len(r["feet"]),4)
        for a in r["feet"].values():
            self.assertEqual(a["travel_px"],0);self.assertEqual(a["stance_samples"],24)
    def test_solver_projection(self):
        pts=fighter_leg_points(.5,True,feet={"left":(-32.,0.),"right":(32.,0.)})
        a=fighter_ankles(320,300,.5,1,-1,True,feet={"left":(-32.,0.),"right":(32.,0.)})
        for k,(points,clamped) in pts.items():
            x,y=points[-1];self.assertAlmostEqual(a[k][0],230+179-x);self.assertAlmostEqual(a[k][1],140+y);self.assertEqual(a[k][2],clamped)
    def test_moving_root(self):
        p=self.pair(roots=(RootBeat(0,0,0),RootBeat(.5,40,-40),RootBeat(2,0,0)))
        r=stance_motion_report(p,640,360,samples_per_second=24)
        self.assertGreater(sum(a["clamped_samples"] for a in r["feet"].values()),0)
