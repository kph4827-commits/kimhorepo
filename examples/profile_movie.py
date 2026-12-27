import argparse
from video_engine.profile_movie import render_profile_movie

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("output")
    p.add_argument("--preset",choices=("preview","balanced","quality"),default="preview")
    p.add_argument("--seconds",type=float,default=2)
    p.add_argument("--blur-samples",type=int,default=1)
    a=p.parse_args()
    print(render_profile_movie(a.output,a.seconds,a.preset,a.blur_samples))
