"""Render the original sparring scene through the streaming MP4 pipeline."""
import argparse
from video_engine.action_scene import sparring_frame
from video_engine.pipeline import render_frames
from video_engine.encode import encode_mp4

def main():
    p=argparse.ArgumentParser()
    p.add_argument("output")
    p.add_argument("--seconds",type=float,default=4)
    p.add_argument("--fps",type=int,default=30)
    a=p.parse_args()
    if not 0<a.seconds<=60 or not 1<=a.fps<=60:p.error("Invalid duration or fps")
    w,h=640,360
    frames=render_frames(lambda i,t:sparring_frame(t,w,h).tobytes(),a.seconds,a.fps,w,h,64*1024**2,cpu_limit=2)
    print(encode_mp4(frames,a.output,w,h,a.fps))

if __name__=="__main__":
    main()
