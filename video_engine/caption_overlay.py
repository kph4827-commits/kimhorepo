"""Pillow caption burn-in using an explicitly supplied local font."""
from bisect import bisect_right
from math import floor,isfinite
from PIL import Image,ImageDraw,ImageFont
from .story_captions import story_captions

class CaptionOverlay:
    """Lay out active text within safe margins; cache only the current panel.

    For Korean or other scripts, supply an installed font with those glyphs.
    Font coverage and linguistic shaping depend on Pillow's font support.
    """
    def __init__(self,story,width,height,font_path,*,font_size=24,font_index=0):
        if any(type(x) is not int or x<=0 for x in (width,height,font_size)):
            raise ValueError("Invalid caption dimensions")
        if type(font_index) is not int or font_index<0:raise ValueError("Invalid font index")
        self.width=width;self.height=height
        self.margin=max(2,round(width*.05));self.bottom=max(2,round(height*.06))
        self.padding=max(2,round(font_size*.35));self.spacing=max(1,round(font_size*.2))
        self.font=ImageFont.truetype(str(font_path),font_size,index=font_index)
        self.cues=story_captions(story)
        self.starts=tuple(c.start_ms for c in self.cues)
        self._last_index=None;self._panel=None
        # Fail before video rendering if captions cannot fit at the requested size.
        for cue in self.cues:self._layout(cue.text)
    def _layout(self,text):
        max_width=self.width-2*self.margin-2*self.padding
        if max_width<1:raise ValueError("No caption space")
        draw=ImageDraw.Draw(Image.new("L",(1,1)))
        lines=[];line=""
        def width(s):
            l,_,r,_=draw.textbbox((0,0),s,font=self.font,stroke_width=1)
            return r-l
        for char in text:
            candidate=line+char
            if width(candidate)<=max_width:line=candidate;continue
            if not line:raise ValueError("Caption glyph wider than frame")
            if " " in line:
                head,tail=line.rsplit(" ",1)
                if head:
                    lines.append(head.rstrip());line=(tail+char).lstrip()
                else:lines.append(line.rstrip());line=char.lstrip()
            else:lines.append(line.rstrip());line=char.lstrip()
            if line and width(line)>max_width:
                # A word may be longer than the allowed width. Break at characters.
                tail=line;line=""
                for c in tail:
                    if width(line+c)>max_width:
                        if not line:raise ValueError("Caption glyph wider than frame")
                        lines.append(line);line=c
                    else:line+=c
                if line and width(line)>max_width:raise ValueError("Caption glyph wider than frame")
        if line.strip():lines.append(line.rstrip())
        if not lines:raise ValueError("Empty caption")
        text="\n".join(lines)
        bbox=draw.multiline_textbbox((0,0),text,font=self.font,spacing=self.spacing,align="center",stroke_width=1)
        w,h=bbox[2]-bbox[0]+2*self.padding,bbox[3]-bbox[1]+2*self.padding
        if w>self.width-2*self.margin or h>self.height-self.bottom-self.margin:
            raise ValueError("Caption does not fit; choose a smaller font")
        return text,bbox,w,h
    def apply(self,frame,t):
        if frame.size!=(self.width,self.height) or not isfinite(t) or t<0:
            raise ValueError("Invalid caption frame or timestamp")
        ms=floor(t*1000+1e-7)
        i=bisect_right(self.starts,ms)-1
        if i<0 or ms>=self.cues[i].end_ms:return frame
        if i!=self._last_index:
            text,bbox,w,h=self._layout(self.cues[i].text)
            panel=Image.new("RGBA",(w,h))
            draw=ImageDraw.Draw(panel)
            draw.rounded_rectangle((0,0,w-1,h-1),radius=self.padding,fill=(0,0,0,190))
            draw.multiline_text((self.padding-bbox[0],self.padding-bbox[1]),text,
                                font=self.font,fill="white",stroke_width=1,stroke_fill="black",
                                spacing=self.spacing,align="center")
            self._last_index=i;self._panel=panel
        out=frame.convert("RGBA")
        w,h=self._panel.size
        out.alpha_composite(self._panel,((self.width-w)//2,self.height-self.bottom-h))
        return out
