"""Run from repository root: python -m examples.demo (requires FFmpeg)."""
from video_engine.pipeline import render_frames
from video_engine.encode import encode_mp4

def main():
    width,height = 320,180
    def render(index,t):
        x = int((width-32)*t/3)
        frame = bytearray(bytes((20,30,45,255))*width*height)
        for y in range(74,106):
            start = (y*width+x)*4
            frame[start:start+128] = bytes((70,210,240,255))*32
        return bytes(frame)
    frames = render_frames(render,3,30,width,height,16*1024*1024,cpu_limit=2)
    encode_mp4(frames,"demo.mp4",width,height,30)

if __name__ == "__main__":
    main()
