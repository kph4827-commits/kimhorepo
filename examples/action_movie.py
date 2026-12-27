"""Command-line entry point for audiovisual action movies."""
import argparse
from video_engine.action_movie import make_action_movie

def main():
    p=argparse.ArgumentParser()
    p.add_argument("output")
    p.add_argument("--seconds",type=float,default=4)
    p.add_argument("--fps",type=int,choices=(24,30,60),default=24)
    p.add_argument("--resolution",choices=("360p","720p","1080p"),default="720p")
    a=p.parse_args()
    w,h={"360p":(640,360),"720p":(1280,720),"1080p":(1920,1080)}[a.resolution]
    print(make_action_movie(a.output,a.seconds,a.fps,w,h))

if __name__=="__main__":main()
