"""Integrated original stylized duel with background and timed impact."""
from .pose_fighter import pose_fighter
from PIL import ImageDraw
from .action import shake_offset
from .anime_background import night_background
from .duel_contact import duel_layout,duel_contacts,duel_pose_controls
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
        for x in (w/2-gap,w/2+gap):
            d.ellipse((x-32*s,h*.83-4*s,x+32*s,h*.83+7*s),fill=(12,18,30,255))
        controls=duel_pose_controls(t,style)
        im=pose_fighter(im,w/2-gap,h*.83,phase,s,1,reach,(45,125,210),ik=ik,**controls)
        im=pose_fighter(im,w/2+gap,h*.83,phase+.6,s,-1,reach,(210,75,55),ik=ik,**controls)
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
    phase=t%2
    if contact_vfx:
        pulse,dx,dy=contact_camera_motion(phase,duel_contacts(width*2,height*2,ik,style=style),
                                          scale=min(width/640,height/360))
    else:
        pulse=impact_envelope(phase,.65)
        dx,dy=shake_offset(max(0,phase-.65),amplitude=5,decay=12) if .65<=phase<=.9 else (0,0)
    return camera_view(frame,width,height,1+.08*pulse,.5+dx/width,.5+dy/height)
