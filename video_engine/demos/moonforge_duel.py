import math as m, numpy as np, random, subprocess as sp, wave, sys
from PIL import Image,ImageDraw,ImageFilter,ImageFont,ImageChops
W,H=720,1280; FPS=30; DUR=9; rng=random.Random(491); pi=m.pi
# use original vector designs, all geometry computed per frame
Y,X=np.mgrid[:H,:W]; tY=Y/H
sky=np.zeros((H,W,3)); sky[:]=[7,11,29]
for k in range(3): sky[:,:,k]+=np.maximum(0,1-abs(tY-.47)*2.2)*[16,30,49][k]
moonx,moony=510,283; r=np.hypot(X-moonx,Y-moony); sky+=np.exp(-r/100)[:,:,None]*[80,85,70]
noise=np.random.default_rng(13).normal(0,1.2,(H,W,1)); sky=np.clip(sky+noise,0,255).astype('uint8'); bg=Image.fromarray(sky); d=ImageDraw.Draw(bg)
d.ellipse((moonx-86,moony-86,moonx+86,moony+86),fill=(217,226,216));
for i in range(60):
 x=moonx+rng.uniform(-76,76);y=moony+rng.uniform(-76,76);rr=rng.uniform(3,20)
 if m.hypot(x-moonx,y-moony)+rr<84: d.ellipse((x-rr,y-rr,x+rr,y+rr),fill=rng.choice([(190,204,204),(208,220,213),(200,211,207)]))
for i in range(180):
 x=rng.randrange(W);y=rng.randrange(40,610);v=rng.randrange(90,190)
 if m.hypot(x-moonx,y-moony)>95:d.point((x,y),fill=(v,v,min(255,v+30)))
# layered clouds and ridge lines
cl=Image.new('RGBA',(W,H));dc=ImageDraw.Draw(cl)
for i in range(30):
 x=rng.randrange(-150,W+150); y=rng.randrange(300,620);r1=rng.randrange(65,220);r2=rng.randrange(9,32);dc.ellipse((x-r1,y-r2,x+r1,y+r2),fill=(73,108,130,rng.randrange(13,40)))
bg=Image.alpha_composite(bg.convert('RGBA'),cl.filter(ImageFilter.GaussianBlur(12))).convert('RGB');d=ImageDraw.Draw(bg)
for level,color in [(610,(30,49,67)),(678,(20,34,54)),(745,(12,24,42))]:
 pts=[(-30,H),(-30,level)] + [(x,level-rng.randrange(35,155)*(0.4+abs(x-W/2)/W)) for x in range(0,W+40,33)]+[(W+40,H)];d.polygon(pts,fill=color)
# roof silhouettes / isolated ruined pillars
for x,y,s in [(75,690,.65),(650,723,1),(580,654,.48),(15,740,1.2)]:
 c=(13,23,38);d.rectangle((x-25*s,y-95*s,x+25*s,y+65*s),fill=c);d.polygon([(x-72*s,y-95*s),(x-16*s,y-122*s),(x,y-155*s),(x+16*s,y-122*s),(x+72*s,y-95*s),(x+30*s,y-89*s),(x-30*s,y-89*s)],fill=c);d.line((x-64*s,y-95*s,x+64*s,y-95*s),fill=(66,75,84),width=2)
# distinct architectural ruins and edge highlights
for xx,yy,ss in [(32,775,1.1),(680,790,1.1),(118,746,.7),(608,746,.7)]:
    d.polygon([(xx-23*ss,yy),(xx-19*ss,yy-135*ss),(xx+14*ss,yy-141*ss),(xx+26*ss,yy)],fill=(16,25,39));d.line((xx-19*ss,yy-135*ss,xx-23*ss,yy),fill=(56,70,80),width=2)
    for j in range(4):d.line((xx-16*ss,yy-j*29*ss,xx+20*ss,yy-j*29*ss),fill=(38,48,60),width=1)
# ground perspective wet stone
for y in range(790,H):
 z=(y-790)/(H-790);d.line((0,y,W,y),fill=(int(14+z*6),int(25+z*7),int(38+z*10)))
for i in range(14):
 y=790+int((i/13)**2.5*490);d.line((0,y,W,y),fill=(37,53,65),width=max(1,int((y-790)/100)))
for x in range(-1800,2400,125):d.line((360,780,x,H),fill=(34,50,63),width=2)
for i in range(550):
 y=rng.randrange(800,H);x=rng.randrange(W);a=rng.randrange(3,19);d.line((x,y,x+a*(y-770)/150,y+rng.choice([-1,0,1])),fill=rng.choice([(27,38,51),(36,48,61),(43,55,65)]))
# atmospheric particles
particles=[(rng.random()*W,rng.random()*H,rng.uniform(12,90),rng.uniform(0,6.28),rng.uniform(.5,2.5)) for _ in range(115)]

def mix(a,b,t):return a+(b-a)*t
def smooth(t):t=max(0,min(1,t));return t*t*(3-2*t)
def interp(keys,t):
 for (ta,a),(tb,b) in zip(keys,keys[1:]):
  if t<=tb:
   u=smooth((t-ta)/(tb-ta));return tuple(mix(x,y,u) for x,y in zip(a,b))
 return keys[-1][1]
def off(p,a,l):return (p[0]+m.cos(a)*l,p[1]+m.sin(a)*l)
def poly(d,pts,c,edge=(8,13,25),width=2):
 d.polygon(pts,fill=c);d.line(pts+[pts[0]],fill=edge,width=width,joint='curve')
def limb(d,p,q,w,col,hi):
 dx=q[0]-p[0];dy=q[1]-p[1];l=max(1,m.hypot(dx,dy));nx=-dy/l;ny=dx/l
 pts=[(p[0]+nx*w*.75,p[1]+ny*w*.75),(q[0]+nx*w*.52,q[1]+ny*w*.52),(q[0]-nx*w*.52,q[1]-ny*w*.52),(p[0]-nx*w*.75,p[1]-ny*w*.75)]
 poly(d,pts,col);poly(d,[pts[0],pts[1],(q[0],q[1]),(p[0],p[1])],hi,hi,1)
 d.line((pts[0],pts[1]),fill=tuple(min(i+45,255) for i in hi),width=2)

def fighter(im,x,y,side,scale,pose,color,t,red=False):
 # local coordinates face +x. pose values: lean, crouch, shoulder, elbow, knee, stride
 lean,cr,arm,fore,stride,guard=pose; s=scale
 def P(a,b):return (x+side*a*s,y+b*s)
 def line(a,b,c,w):d.line((P(*a),P(*b)),fill=c,width=max(1,round(w*s)))
 def polygon(pts,c,edge=(5,10,19)):poly(d,[P(*p) for p in pts],c,edge,max(1,round(2*s)))
 def ellipse(cx,cy,rx,ry,c):
  p=P(cx,cy);d.ellipse((p[0]-rx*s,p[1]-ry*s,p[0]+rx*s,p[1]+ry*s),fill=c)
 d=ImageDraw.Draw(im); shadow=Image.new('RGBA',(W,H));ds=ImageDraw.Draw(shadow);ds.ellipse((x-61*s,y+4,x+61*s,y+20),fill=(0,0,0,125));im.paste(shadow,(0,0),shadow)
 hip=(0,-100+cr);chest=(lean,-175+cr);head=(lean+7,-219+cr);dark=(20,29,46) if not red else (43,24,34);mid=(43,63,84) if not red else (83,39,49);hi=(86,116,140) if not red else (139,64,60);edge=color
 # flowing torn cloak, articulated trailing ribbons
 cape=[(chest[0]-22,chest[1]-8),(chest[0]-48,chest[1]+16),(-75-abs(stride)*.23,-118+cr+10*m.sin(t*6)),(-88-abs(stride)*.4,-54+14*m.sin(t*7+1)),(-49,-62+14*m.sin(t*6+2)),(-55,-24+14*m.sin(t*7+2)),(-12,-95+cr)]
 polygon(cape,(19,46,65) if not red else (69,25,42));line(cape[1],cape[-2],hi,2)
 # feet: separate articulated thigh/shin joints and boots
 for back in [True,False]:
  f=(-45-stride*.45 if back else 42+stride*.55);ank=(f,-9 if back else -5);knee=(mix(hip[0],f,.46)+(8 if back else -8),-51+cr*.25)
  limb(d,P(hip[0]+(-9 if back else 10),hip[1]),P(*knee),16*s,dark if back else mid,mid if back else hi)
  ellipse(*knee,12,12,dark);limb(d,P(*knee),P(*ank),14*s,dark if back else mid,mid if back else hi)
  polygon([(ank[0]-12,ank[1]-13),(ank[0]+10,ank[1]-12),(ank[0]+24,ank[1]-1),(ank[0]+22,ank[1]+5),(ank[0]-13,ank[1]+5)],dark);line((ank[0]-10,ank[1]+3),(ank[0]+21,ank[1]+3),color,2)
 # rear arm
 sh=(chest[0]-13,chest[1]+8);el=(sh[0]-23,sh[1]+31);hand=(el[0]+17+guard*.3,el[1]+22)
 limb(d,P(*sh),P(*el),11*s,dark,mid);limb(d,P(*el),P(*hand),10*s,dark,hi)
 # torso armor plates
 polygon([(chest[0]-27,chest[1]-12),(chest[0]+20,chest[1]-13),(chest[0]+34,chest[1]+12),(hip[0]+17,hip[1]-3),(hip[0]-19,hip[1]+1),(chest[0]-26,chest[1]+20)],mid)
 polygon([(chest[0]-23,chest[1]-8),(chest[0]+8,chest[1]-6),(chest[0]+19,chest[1]+12),(chest[0]-2,chest[1]+27),(chest[0]-23,chest[1]+16)],hi)
 for j in range(3):line((hip[0]-10,chest[1]+35+j*10),(hip[0]+17,chest[1]+30+j*10),dark,4)
 polygon([(-22,hip[1]-8),(24,hip[1]-9),(29,hip[1]+8),(-24,hip[1]+9)],dark);line((-20,hip[1]),(22,hip[1]),edge,3)
 # angular helmet, cheek plate, eye visor
 polygon([(head[0]-23,head[1]-17),(head[0]-8,head[1]-29),(head[0]+13,head[1]-25),(head[0]+27,head[1]-9),(head[0]+25,head[1]+12),(head[0]+8,head[1]+29),(head[0]-18,head[1]+15)],dark)
 polygon([(head[0]-22,head[1]-16),(head[0]-7,head[1]-28),(head[0]+14,head[1]-24),(head[0]+24,head[1]-10),(head[0]-2,head[1]-7)],hi)
 polygon([(head[0]+2,head[1]-6),(head[0]+26,head[1]-9),(head[0]+25,head[1]+1),(head[0]+3,head[1]+5)],(1,7,13));line((head[0]+4,head[1]-1),(head[0]+25,head[1]-4),edge,3)
 line((head[0]+9,head[1]+11),(head[0]+22,head[1]+7),hi,2)
 # forward arm and angular shoulder guard
 shoulder=(chest[0]+23,chest[1]+4);elbow=off(shoulder,arm,42);hand=off(elbow,fore,38)
 limb(d,P(*shoulder),P(*elbow),15*s,mid,hi);ellipse(*elbow,10,10,dark);limb(d,P(*elbow),P(*hand),12*s,mid,hi);ellipse(*hand,9,9,dark)
 polygon([(shoulder[0]-15,shoulder[1]-12),(shoulder[0]+12,shoulder[1]-18),(shoulder[0]+23,shoulder[1]+2),(shoulder[0]+8,shoulder[1]+15),(shoulder[0]-13,shoulder[1]+7)],hi);line((shoulder[0]-11,shoulder[1]-9),(shoulder[0]+12,shoulder[1]-14),edge,2)
 # blade extends from hand at angle relative to lower arm, pose guard controls angle
 a=guard;tip=off(hand,a,126);h2=off(hand,a,-22);p,q=P(*hand),P(*tip);hp=P(*h2)
 d.line((hp,p),fill=(12,17,28),width=max(2,round(8*s)));d.line((P(*off(hand,a+pi/2,14)),P(*off(hand,a-pi/2,14))),fill=(135,157,166),width=max(2,round(5*s)))
 return p,q
# x, y, scale, lean,crouch,arm,fore,stride, sword direction
A=[(0,(115,930,1.12,5,8,.9,-.6,0,-1.1)),(1.2,(130,930,1.12,4,15,.7,-.7,-5,-1.4)),(1.65,(265,930,1.12,29,8,-.15,.12,46,-.18)),(1.85,(275,930,1.12,12,18,.1,-.3,32,-.65)),(2.35,(130,930,1.12,-8,26,1.05,-.2,24,-.85)),(2.75,(200,930,1.12,18,5,-.9,-.5,35,-1.65)),(3.10,(245,740,1.12,24,0,-.65,-.2,-22,-.45)),(3.55,(310,920,1.12,22,24,.4,.0,45,.75)),(4.05,(170,930,1.12,-5,12,.8,-.7,12,-1.35)),(4.6,(145,930,1.12,0,25,1,-.65,10,-1.5)),(5.2,(122,930,1.12,14,6,.1,-.8,6,-.6)),(5.8,(280,930,1.12,37,12,-.15,.05,55,-.17)),(6.15,(315,930,1.12,24,32,.2,.4,30,.15)),(6.5,(340,930,1.12,6,25,.9,-.7,5,-.65)),(7.0,(300,930,1.12,2,8,.9,.3,0,.65)),(9,(285,930,1.12,2,8,.85,.5,0,.9))]
B=[(0,(605,930,1.12,4,8,.9,-.65,0,-1.25)),(1.2,(580,930,1.12,15,16,.7,-.38,5,-.9)),(1.65,(457,930,1.12,24,12,-.25,-.2,42,-.5)),(1.85,(462,930,1.12,4,20,.1,-.9,16,-1.4)),(2.35,(355,930,1.12,30,10,-.3,.05,45,-.15)),(2.75,(500,930,1.12,-15,27,1,-.2,14,-.9)),(3.10,(480,930,1.12,8,20,.85,-.6,10,-1.7)),(3.55,(425,930,1.12,6,18,-.5,-.8,26,-1.28)),(4.05,(560,930,1.12,-9,25,.9,-.45,14,-.8)),(4.6,(570,930,1.12,0,30,.9,-.7,5,-1.4)),(5.2,(575,930,1.12,12,10,.2,-.8,4,-.5)),(5.8,(465,930,1.12,36,12,-.15,.08,50,-.18)),(6.15,(520,930,1.12,-30,28,.5,.45,42,.6)),(6.5,(610,926,1.12,-18,44,1.4,.65,38,1.0)),(7,(620,930,1.12,-18,56,1.5,.6,12,1.15)),(9,(620,930,1.12,-18,56,1.5,.6,12,1.15))]
impacts=[(1.62,360,730),(2.25,260,750),(3.52,375,716),(5.79,366,741)]
sparks=[]
for ti,x,y in impacts:
 for k in range(125):
  a=rng.uniform(0,2*pi);v=rng.uniform(80,620);life=rng.uniform(.25,.85);sparks.append((ti,x,y,m.cos(a)*v,m.sin(a)*v,life,rng.randrange(1,4)))

def blade_at(keys,side,t):
 x,y,s,lean,cr,arm,fore,stride,guard=interp(keys,max(0,t));sh=(lean+23,-171+cr);el=off(sh,arm,42);hand=off(el,fore,38);tip=off(hand,guard,126)
 return (x+side*hand[0]*s,y+hand[1]*s),(x+side*tip[0]*s,y+tip[1]*s)

def glowline(im,p,q,col):
 fx=Image.new('RGB',(W,H)); f=ImageDraw.Draw(fx);f.line((p,q),fill=col,width=18);im=ImageChops.add(im,fx.filter(ImageFilter.GaussianBlur(15)),scale=1.0);f=ImageDraw.Draw(im);f.line((p,q),fill=col,width=9);f.line((p,q),fill=(237,251,255),width=3);return im

def frame(t):
 im=bg.copy();d=ImageDraw.Draw(im)
 # dust streaks drifting across moon and fog
 for x,y,v,phase,r in particles:
  xx=(x+t*v*.65)%W;yy=(y+20*m.sin(phase+t*.7)-t*v*.21)%H;c=int(65+57*(m.sin(phase+t*2)+1)/2);d.ellipse((xx-r,yy-r,xx+r,yy+r),fill=(c,c+20,c+28))
 blades=[]
 for keys,side,col,red in [(A,1,(28,210,255),False),(B,-1,(255,90,49),True)]:
  x,y,s,*p=interp(keys,t);blades.append((fighter(im,x,y,side,s,p,col,t,red),col))
 fx=Image.new('RGB',(W,H));f=ImageDraw.Draw(fx); sharp=Image.new('RGBA',(W,H));sd=ImageDraw.Draw(sharp)
 # tapered blade trails from recent actual computed pose by tracking blade tips in a separate approximation
 for idx,((p,q),col) in enumerate(blades):
  keys,side=(A,1) if idx==0 else (B,-1)
  last=blade_at(keys,side,t-.025)
  speed=m.dist(q,last[1])
  if speed>7:
   for j in range(1,7):
    old=blade_at(keys,side,t-j*.025);new=blade_at(keys,side,t-(j-1)*.025);alpha=int(115*(1-j/7)*min(1,speed/23))
    f.polygon([old[0],old[1],new[1],new[0]],fill=tuple(int(c*alpha/255) for c in col))
    sd.polygon([old[0],old[1],new[1],new[0]],fill=col+(alpha,))
  f.line((p,q),fill=col,width=23);sd.line((p,q),fill=col+(255,),width=9);sd.line((p,q),fill=(240,249,255,255),width=3)
 for ti,x,y in impacts:
  dt=t-ti
  if -.025<=dt<.55:
   dt=max(dt,0);power=m.exp(-dt*9);rr=12+dt*340
   f.ellipse((x-rr,y-rr,x+rr,y+rr),outline=(int(190*power),int(210*power),int(210*power)),width=max(1,int(18*power)))
   if dt<.12:
    f.ellipse((x-55*power,y-55*power,x+55*power,y+55*power),fill=(int(230*power),int(210*power),int(140*power)))
   for k in range(12):
    a=k*pi/6+ti;rr2=rr*(1.2 if k%2 else .65);sd.line((off((x,y),a,rr*.45),off((x,y),a,rr2)),fill=(255,230,167,int(power*255)),width=2)
 for ti,x,y,vx,vy,life,w in sparks:
  a=t-ti
  if 0<=a<life:
   q=(x+vx*a,y+vy*a+280*a*a);p=(q[0]-vx*.028,q[1]-(vy+560*a)*.028);pwr=(1-a/life);f.line((p,q),fill=(int(255*pwr),int(128*pwr),int(26*pwr)),width=w*2);sd.line((p,q),fill=(255,220,148,int(255*pwr)),width=w)
 im=ImageChops.add(im,fx.filter(ImageFilter.GaussianBlur(13)));im=Image.alpha_composite(im.convert('RGBA'),sharp).convert('RGB')
 # cinematic shot scale and slight impact shake; focus center on action
 pulse=sum(m.exp(-(t-ti)*16) for ti,_,_ in impacts if 0<=t-ti<.3);zoom=1.03+.04*m.sin(t*.7)**2+.10*pulse
 if 1.25<t<1.95:zoom+=.25*m.sin(pi*(t-1.25)/.70)**2
 if 5.4<t<6.25:zoom+=.26*m.sin(pi*(t-5.4)/.85)**2
 if t<1.15:zoom+=.08*(1-smooth(t/1.15))
 shake=5*pulse;cx=W/2+shake*m.sin(t*112);cy=H*.5+min(100,(zoom-1)*220)+shake*m.cos(t*95);cw=W/zoom;ch=H/zoom
 cx=max(cw/2,min(W-cw/2,cx));cy=max(ch/2,min(H-ch/2,cy));im=im.crop((cx-cw/2,cy-ch/2,cx+cw/2,cy+ch/2)).resize((W,H),Image.Resampling.BICUBIC)
 # masked vignette and opening/closing fade
 a=min(1,t/.24,(DUR-t)/.5);arr=np.asarray(im).astype(np.float32);arr*=vignette[:,:,None]*a;return Image.fromarray(np.uint8(np.clip(arr,0,255)))
vignette=np.clip(1-.28*((X-W/2)/(W/2))**2-.15*((Y-H/2)/(H/2))**2,.55,1)
# original non-musical sound effects, wind, steel collisions and swooshes

def sound():
 sr=48000;N=sr*DUR;rg=np.random.default_rng(7);t=np.arange(N)/sr;z=rg.normal(0,1,N);from scipy.signal import butter,sosfilt
 wind=sosfilt(butter(2,[90,1200],fs=sr,btype='bandpass',output='sos'),z)*.07;out=wind*(.6+.35*np.sin(2*pi*.4*t))
 for ti,_,_ in impacts:
  n=int(sr*.9);tt=np.arange(n)/sr;noise=rg.normal(0,1,n);ring=sum(np.sin(2*pi*f*tt)*np.exp(-tt*d) for f,d in [(611,17),(1397,10),(2273,11),(3441,12),(4377,15)])/5
  sig=.48*ring+.19*np.exp(-tt*16)*noise+.27*np.sin(2*pi*(76*tt-16*tt**2))*np.exp(-tt*9);i=int(ti*sr);out[i:i+n]+=sig
 for ti in [1.35,2.08,2.85,3.25,5.48,6.08]:
  n=int(sr*.38);tt=np.arange(n)/sr;z=rg.normal(0,1,n);sw=sosfilt(butter(2,[300,4200],fs=sr,btype='bandpass',output='sos'),z)*np.sin(pi*tt/.38)**2*.23;i=int(ti*sr);out[i:i+n]+=sw
 out*=np.minimum(1,t/.12)*np.minimum(1,(DUR-t)/.6);out=np.tanh(out*1.7)*.8
 st=np.stack([out,np.roll(out,11)],axis=-1);w=wave.open('fx.wav','wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(sr);w.writeframes((st*32767).astype('<i2').tobytes());w.close()
if __name__=='__main__':
 if '--preview' in sys.argv:
  for a in [0.9,1.62,3.0,3.52,5.79,7.5]:frame(a).resize((360,640)).save(f'preview_{a}.png')
 else:
  sound();p=sp.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i','fx.wav','-c:v','libx264','-preset','fast','-crf','17','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-movflags','+faststart','-shortest','../Moonforge_Duel.mp4'],stdin=sp.PIPE)
  for i in range(FPS*DUR):
   p.stdin.write(frame(i/FPS).tobytes())
   if i%30==0: print('Rendered',i,'/',FPS*DUR,flush=True)
  p.stdin.close();assert p.wait()==0
