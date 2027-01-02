"""Export stylized duel with synchronized original impact audio."""
from pathlib import Path
from tempfile import TemporaryDirectory
from .anime_duel import duel_frame
from .render_profile import profile
from .motion_blur import motion_blur
from .pipeline import render_frames
from .encode import encode_mp4
from .sound_design import write_impacts
from .audio import mux_audio

def validate_captions(data,seconds):
    if not isinstance(data,dict) or data.get("style") not in ("white","yellow","title"):
        raise ValueError("자막 스타일을 선택하세요.")
    cues=data.get("cues")
    if not isinstance(cues,list) or not 1<=len(cues)<=24:raise ValueError("자막은 1~24개까지 지원합니다.")
    last=0
    for cue in cues:
        if not isinstance(cue,dict):raise ValueError("잘못된 자막입니다.")
        start,end,text=(cue.get(k) for k in ("start","end","text"))
        if type(start)!=int or type(end)!=int or not last<=start<end<=seconds*1000:
            raise ValueError("자막 시간과 영상 길이, 구간 겹침을 확인하세요.")
        if not isinstance(text,str) or not text.strip() or len(text)>32 or not text.isprintable():
            raise ValueError("한 구간에 한 줄 1~32자로 입력하세요.")
        last=end
    return data

def caption_layers(data,p):
    import os
    from PIL import Image,ImageDraw,ImageFont
    fonts=[Path(os.environ.get("WINDIR","C:/Windows"))/"Fonts"/"malgunbd.ttf",
           Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"),
           Path("/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc")]
    path=next((x for x in fonts if x.is_file()),None)
    if not path:raise ValueError("한글 글꼴을 찾을 수 없습니다.")
    for cue in data["cues"]:
        text=cue["text"]
        for size in range(p.height//13,9,-1):
            font=ImageFont.truetype(str(path),size)
            left,top,right,bottom=font.getbbox(text)
            if right-left<=p.width*.9:break
        layer=Image.new("RGBA",(right-left+24,bottom-top+16))
        draw=ImageDraw.Draw(layer)
        draw.rounded_rectangle((0,0,layer.width-1,layer.height-1),radius=8,fill=(6,12,24,195))
        draw.text((12-left,8-top),text,font=font,fill="#ffdf4a" if data["style"]=="yellow" else "white")
        y=p.height//10 if data["style"]=="title" else p.height-layer.height-p.height//10
        yield cue["start"],cue["end"],layer,((p.width-layer.width)//2,y)

def make_duel(destination,seconds=4,preset="preview",blur_samples=1,captions=None,cancel=None):
    if not 0<seconds<=60 or not 1<=blur_samples<=8:raise ValueError("Invalid settings")
    p=profile(preset)
    layers=list(caption_layers(validate_captions(captions,seconds),p)) if captions else []
    def scene(t):return duel_frame(t,p.width,p.height)
    def render(i,t):
        if cancel and cancel.is_set():raise InterruptedError("영상 작업 중지")
        image=scene(t) if blur_samples==1 else motion_blur(scene,t,p.fps,blur_samples)
        for start,end,layer,pos in layers:
            if start*p.fps<=i*1000<end*p.fps:
                image=image.convert("RGBA")
                image.alpha_composite(layer,pos)
                break
        return image.tobytes()
    hits=[i*2+.65 for i in range(int(seconds/2)+1) if i*2+.65<seconds]
    with TemporaryDirectory() as d:
        v=Path(d)/"video.mp4";a=Path(d)/"audio.wav"
        n=encode_mp4(render_frames(render,seconds,p.fps,p.width,p.height,128*1024**2,cpu_limit=p.workers),v,p.width,p.height,p.fps)
        write_impacts(a,hits,seconds)
        mux_audio(v,a,destination,duration=n/p.fps)
    return n
