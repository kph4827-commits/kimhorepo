"""Create an MP4 from user-provided images."""
import argparse
from PIL import Image
from video_engine.project import make_movie

def main():
    p=argparse.ArgumentParser()
    p.add_argument("output")
    p.add_argument("images",nargs="+")
    p.add_argument("--width",type=int,default=1280)
    p.add_argument("--height",type=int,default=720)
    p.add_argument("--fps",type=int,default=30)
    args=p.parse_args()
    images=[]
    for path in args.images:
        with Image.open(path) as im:
            images.append(im.convert("RGBA"))
    make_movie(images,args.output,args.width,args.height,args.fps)

if __name__=="__main__":
    main()
