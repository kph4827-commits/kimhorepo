import argparse
from video_engine.cinematic import cinematic_frame
from video_engine.pipeline import render_frames
from video_engine.encode import encode_mp4

def main():
    p=argparse.ArgumentParser()
    p.add_argument("output")
    p.add_argument("--fps",type=int,choices=(24,30,60),default=24)
    p.add_argument("--seconds",type=float,default=2)
    a=p.parse_args()
    if not 0<a.seconds<=60:p.error("Duration must be 0–60 seconds")
    w,h=640,360
    frames=render_frames(lambda i,t:cinematic_frame(t,w,h).tobytes(),a.seconds,a.fps,w,h,128*1024**2,cpu_limit=2)
    print(encode_mp4(frames,a.output,w,h,a.fps))

if __name__=="__main__":main()
