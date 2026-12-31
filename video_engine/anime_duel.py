"""Integrated original stylized duel with background and timed impact."""
from .pose_fighter import pose_fighter
from PIL import ImageDraw
from .action import shake_offset
from .anime_background import night_background
from .duel_contact import duel_layout,duel_contacts,duel_pose_states,duel_roots,DuelPair
from .planted_feet import duel_foot_targets
from .contact_camera import contact_camera_motion
from .impact_timing import impact_envelope
from .spotlight import spotlight
from .action import impact
from .composite import supersampled
from .camera import camera_view

def duel_frame(t,width=640,height=360, *, ik=False, contact_vfx=False,style="classic"):
    if style!="classic" and not contact_vfx:raise ValueError("Nonclassic styles require contact VFX")
    def draw(w,h):
        im=night_background(w,h,t)
        phase,s,gap,reach=duel_layout(t,w,h,style=style)
        d=ImageDraw.Draw(im)
        x0,x1=duel_roots(t,w,h,style=style)
        for x in (x0,x1):
            d.ellipse((x-32*s,h*.83-4*s,x+32*s,h*.83+7*s),fill=(12,18,30,255))
        (left,lc),(right,rc)=duel_pose_states(t,style)
        if isinstance(style,DuelPair) and style.plant_feet:
            fa,fb=duel_foot_targets(phase,w,h,style)
            lc=dict(lc,feet=fa);rc=dict(rc,feet=fb)
        im=pose_fighter(im,x0,h*.83,phase,s,1,left,(45,125,210),ik=ik,**lc)
        im=pose_fighter(im,x1,h*.83,phase+.6,s,-1,right,(210,75,55),ik=ik,**rc)
        strength=impact_envelope(phase,.65)
        if contact_vfx:
            contacts=duel_contacts(w,h,ik,style=style)
            strength=contact_camera_motion(phase,contacts,scale=s)[0]
            for event in contacts:
                if event.phase<=phase<=event.phase+.35:
                    im=impact(im,event.x,event.y,(phase-event.phase)/.35,(40+65*event.strength)*s)
        elif .55<=phase<=.9:
            im=impact(im,w/2,h*.63,(phase-.55)/.35,80*s)
        return spotlight(im,(w/2,h*.63),100*s,strength=strength*.5)
    frame=supersampled(draw,width,height,2)
    zoom,px,py=duel_camera_parameters(t,width,height,ik=ik,contact_vfx=contact_vfx,style=style)
    return camera_view(frame,width,height,zoom,px,py)

def duel_camera_parameters(t,width,height,*,ik=False,contact_vfx=False,style="classic"):
    """Shared camera parameters for drawing and contact-region inspection."""
    phase=t%2
    if contact_vfx:
        pulse,dx,dy=contact_camera_motion(phase,duel_contacts(width*2,height*2,ik,style=style),
                                          scale=min(width/640,height/360))
    else:
        pulse=impact_envelope(phase,.65)
        dx,dy=shake_offset(max(0,phase-.65),amplitude=5,decay=12) if .65<=phase<=.9 else (0,0)
    return 1+.08*pulse,.5+dx/width,.5+dy/height


def duel_contact_screen_point(t,event,width=640,height=360,*,style="classic",ik=True):
    """Project a 2x supersampled world contact through the same camera crop."""
    zoom,px,py=duel_camera_parameters(t,width,height,ik=ik,contact_vfx=True,style=style)
    cw,ch=width/zoom,height/zoom
    left=(width-cw)*max(0,min(1,px));top=(height-ch)*max(0,min(1,py))
    return (event.x/2-left)*width/cw,(event.y/2-top)*height/ch
