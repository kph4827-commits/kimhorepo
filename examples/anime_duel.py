import argparse
from video_engine.duel_movie import make_duel

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("output")
    p.add_argument("--seconds",type=float,default=4)
    p.add_argument("--preset",choices=("preview","balanced","quality"),default="preview")
    p.add_argument("--blur-samples",type=int,default=1)
    a=p.parse_args()
    print(make_duel(a.output,a.seconds,a.preset,a.blur_samples))
