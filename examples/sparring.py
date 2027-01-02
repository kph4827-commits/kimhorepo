"""Generate an original procedural action GIF locally."""
import argparse
from video_engine.action_scene import sparring_frame

def main():
    p=argparse.ArgumentParser()
    p.add_argument("output")
    p.add_argument("--fps",type=int,default=20)
    p.add_argument("--seconds",type=float,default=2)
    a=p.parse_args()
    if not 1<=a.fps<=30 or not 0<a.seconds<=10:
        p.error("Use 1–30 fps and up to 10 seconds")
    count=round(a.seconds*a.fps)
    if count<2:p.error(f"Animation requires at least two frames. Got {count} frames at {a.fps} fps. Use at least {2/a.fps:.3f} seconds.")
    frames=[sparring_frame(i/a.fps).convert("RGB") for i in range(count)]
    frames[0].save(a.output,format="GIF",save_all=True,append_images=frames[1:],duration=round(1000/a.fps),loop=0)

if __name__=="__main__":
    main()
