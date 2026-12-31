"""Original, deterministic, CPU-only armored-character GLB backend.

This is a bounded text-guided procedural fallback, not a trained text-to-3D
model.  It builds real geometry, PBR materials, a hierarchical rigid-weight
skin, two expression morphs and a looping gesture.  A separately versioned
preview adapter supplies the multi-view PNGs used by character_asset_cache.
No external assets, downloads, GPU, or paid service are used.
"""
from dataclasses import dataclass
from hashlib import sha256
from math import cos, sin, pi, sqrt, copysign
import json
from pathlib import Path
import re
import struct

MODEL_ID = "kimho-procedural-3d"
GEOMETRY_VERSION = 1
MORPH_NAMES = ("Blink", "Smile")
_PALETTES = ("#267c88", "#385f9e", "#946344", "#69518d", "#487656")


def _linear(rgb):
    return tuple(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in rgb)


def _rgb(color):
    return _linear(tuple(int(color[i:i+2], 16)/255 for i in (1,3,5)))


def _design(prompt, seed, outfit_color):
    if not isinstance(prompt,str) or not 1 <= len(prompt.strip()) <= 2048:
        raise ValueError("Invalid 3D character prompt")
    if type(seed) is not int or not 0 <= seed < 2**32:
        raise ValueError("Invalid 3D character seed")
    if outfit_color is not None and (not isinstance(outfit_color,str) or not re.fullmatch(r"#[0-9a-fA-F]{6}",outfit_color)):
        raise ValueError("Invalid 3D character color")
    text=prompt.casefold()
    key=sha256(f"{seed}:{prompt.strip()}".encode()).digest()
    if any(word in text for word in ("scout","agile","slim","정찰","슬림","경량")):
        style="scout";width=.83
    elif any(word in text for word in ("guardian","heavy","armored","수호","중장갑")):
        style="guardian";width=1.14
    else:
        style="explorer";width=1.
    # Height is held constant; silhouette and authored color vary independently.
    width*=.94+.12*key[1]/255
    color=outfit_color.lower() if outfit_color else _PALETTES[key[0]%len(_PALETTES)]
    gesture="wave" if any(word in text for word in ("wave","greet","인사","손인사")) else "ready"
    return style,width,color,gesture,key[2]%2


class _Buffer:
    def __init__(self):
        self.blob=bytearray();self.views=[];self.accessors=[]

    def add(self, raw, kind, component, count, *, target=None, **extra):
        start=len(self.blob);self.blob.extend(raw);self.blob.extend(bytes(-len(self.blob)%4))
        view={"buffer":0,"byteOffset":start,"byteLength":len(raw)}
        if target is not None:view["target"]=target
        self.views.append(view)
        self.accessors.append({"bufferView":len(self.views)-1,"componentType":component,"count":count,"type":kind,**extra})
        return len(self.accessors)-1

    def floats(self, rows, kind, *, bounds=False, target=None):
        width=len(rows[0])
        extra={}
        if bounds:
            # Derive bounds from the float32 values actually stored.
            values=[struct.unpack("<"+"f"*width,struct.pack("<"+"f"*width,*r)) for r in rows]
            extra={"min":[min(r[k] for r in values) for k in range(width)],"max":[max(r[k] for r in values) for k in range(width)]}
        return self.add(b"".join(struct.pack("<"+"f"*width,*row) for row in rows),kind,5126,len(rows),target=target,**extra)


def _material(name,rgb,metal,rough,emissive=None):
    data={"name":name,"pbrMetallicRoughness":{"baseColorFactor":[*rgb,1],"metallicFactor":metal,"roughnessFactor":rough}}
    if emissive is not None:data["emissiveFactor"]=list(emissive)
    return data


def _pow_signed(value,power):
    return copysign(abs(value)**power,value) if abs(value)>1e-12 else 0.


def _rounded_part(bucket,center,radius,joint,*,exponent=.65,u=20,v=12,expression=None):
    """Closed superellipsoid: shared rings and single poles, no zero-area cap triangles."""
    start=len(bucket["p"]);cx,cy,cz=center;rx,ry,rz=radius
    def vertex(q):
        shaped=tuple(_pow_signed(x,exponent) for x in q)
        p=tuple(c+r*x for c,r,x in zip(center,radius,shaped))
        gradient=tuple(_pow_signed(x,2-exponent)/r for x,r in zip(q,radius))
        norm=sqrt(sum(x*x for x in gradient))
        bucket["p"].append(p);bucket["n"].append(tuple(x/norm for x in gradient));bucket["j"].append(joint)
        bucket["blink"].append((0.,-.90*(p[1]-cy),0.) if expression=="blink" else (0.,0.,0.))
        bucket["smile"].append((0.,.035*((p[0]-cx)/rx)**2,0.) if expression=="smile" else (0.,0.,0.))
    vertex((0.,-1.,0.))
    for i in range(1,v):
        lat=-pi/2+pi*i/v
        for k in range(u):
            lon=2*pi*k/u
            vertex((cos(lat)*cos(lon),sin(lat),cos(lat)*sin(lon)))
    top=len(bucket["p"]);vertex((0.,1.,0.))
    ix=bucket["i"]
    for k in range(u):
        n=(k+1)%u
        ix.extend((start,start+1+k,start+1+n))
        for i in range(v-2):
            a=start+1+i*u+k;b=start+1+i*u+n;c=a+u;d=b+u
            ix.extend((a,c,b,b,c,d))
        a=start+1+(v-2)*u+k;b=start+1+(v-2)*u+n
        ix.extend((a,top,b))


def _quat(axis,angle):
    s=sin(angle/2);q=[0.,0.,0.,cos(angle/2)];q[axis]=s
    return tuple(q)


def build_procedural_character_glb(path,prompt,seed,*,outfit_color=None,mesh_lod="standard"):
    """Create a self-contained original GLB; refuse to overwrite any existing file.

    Seeded styles are scout, explorer and guardian. Explicit authored outfit
    color overrides the seeded palette. Motion is a one-second ready or wave
    loop; the two morph names are Blink and Smile (visor and mouth geometry).
    The generated armor is rigidly weighted, not deformable human anatomy.
    """
    if mesh_lod not in ("standard","low"):raise ValueError("Invalid procedural mesh LOD")
    style,w,color,gesture,side=_design(prompt,seed,outfit_color)
    path=Path(path)
    if path.suffix.lower()!=".glb":raise ValueError("Output must be GLB")
    # Global bind positions; local joint offsets and inverse bind matrices are
    # derived from the same table, so scale and material changes cannot detach
    # bones or alter their hierarchy accidentally.
    rig=[]
    def bone(name,parent,p):
        rig.append((name,parent,(p[0]*w,p[1],p[2])));return len(rig)-1
    hips=bone("hips",None,(0,1.04,0))
    torso=bone("torso",hips,(0,1.25,0))
    head=bone("head",torso,(0,1.86,0))
    arms=[];legs=[]
    for sign,label in ((-1,"L"),(1,"R")):
        a=bone("upper_arm."+label,torso,(sign*.38,1.72,0))
        b=bone("forearm."+label,a,(sign*.48,1.34,0))
        c=bone("hand."+label,b,(sign*.53,1.03,0))
        arms.append((a,b,c))
        a=bone("thigh."+label,hips,(sign*.16,1.04,0))
        b=bone("shin."+label,a,(sign*.17,.61,0))
        c=bone("foot."+label,b,(sign*.18,.17,0))
        legs.append((a,b,c))
    base=_rgb(color);accent=_rgb("#ebad59" if side else "#a5d8ce")
    line=_rgb("#c8dce2");dark=_rgb("#273644");visor=_rgb("#101e30");eye=_rgb("#8ef7eb")
    mats=[_material("Seeded ceramic armor",base,.40,.34),
          _material("Edge accents",accent,.48,.31),_material("Flexible joints",dark,.05,.65),
          _material("Brushed alloy",line,.70,.30),_material("Tinted face shield",visor,.30,.21),
          _material("Optical light",eye,.08,.30,(.18,.78,.69)),
          _material("Core light",accent,.12,.34,(.60,.26,.06))]
    buckets=[{k:[] for k in ("p","n","j","i","blink","smile")} for _ in mats]
    parts=0
    def part(joint,mat,center,radius,**opts):
        nonlocal parts
        parts+=1
        if mesh_lod=="low":
            # Fewer meridians/rings, preserving every authored mesh part,
            # joint, material and morph. Keep even U for bilateral symmetry.
            opts["u"]=12 if opts.get("u",20)==20 else 8
            opts["v"]=8 if opts.get("v",12)==12 else 6
        _rounded_part(buckets[mat],(center[0]*w,center[1],center[2]),(radius[0]*w,radius[1],radius[2]),joint,**opts)
    # Layered torso/waist and distinctive chest core.
    part(hips,2,(0,1.06,0),(.24,.16,.17),exponent=.57)
    part(hips,0,(0,1.08,.055),(.24,.115,.155),exponent=.45)
    part(hips,1,(0,1.10,.203),(.092,.055,.027),exponent=.42,u=16,v=8)
    part(torso,2,(0,1.43,0),(.27,.34,.18))
    part(torso,0,(0,1.54,.015),(.32,.27,.21),exponent=.54)
    part(torso,3,(0,1.48,.193),(.20,.17,.045),exponent=.50)
    part(torso,4,(0,1.49,.234),(.104,.103,.031))
    part(torso,6,(0,1.49,.26),(.068,.066,.022),u=16,v=8)
    part(torso,0,(0,1.48,-.206),(.215,.25,.09),exponent=.46)
    for sign in (-1,1):
        part(torso,2,(sign*.145,1.27,.12),(.085,.10,.075),exponent=.48,u=16,v=8)
        part(torso,1,(sign*.26,1.57,.137),(.06,.13,.045),exponent=.48,u=16,v=8)
        part(torso,3,(sign*.14,1.52,-.28),(.075,.20,.05),exponent=.48,u=16,v=8)
    # Rounded helmet, inset face shield, luminous eyes and expressive mouth.
    part(head,2,(0,1.89,0),(.105,.105,.11))
    part(head,0,(0,2.10,0),(.29,.26,.235),exponent=.57)
    part(head,1,(0,2.25,.07),(.22,.055,.15),exponent=.48)
    part(head,4,(0,2.12,.194),(.242,.156,.075),exponent=.48)
    for sign in (-1,1):
        part(head,3,(sign*.274,2.10,0),(.046,.115,.105),exponent=.48,u=16,v=8)
        part(head,5,(sign*.103,2.135,.265),(.077,.031,.018),exponent=.48,expression="blink",u=16,v=8)
        part(head,0,(sign*.205,2.02,.167),(.062,.076,.065),exponent=.48,u=16,v=8)
    part(head,5,(0,2.045,.26),(.084,.018,.018),exponent=.48,expression="smile",u=16,v=8)
    # Asymmetric communications module, unique seeded side.
    sign=1 if side else -1
    part(head,3,(sign*.22,2.31,-.03),(.026,.115,.026),exponent=.48,u=16,v=8)
    part(head,6,(sign*.22,2.41,-.03),(.038,.035,.038),u=16,v=8)
    for i,sign in enumerate((-1,1)):
        upper,fore,hand=arms[i]
        part(upper,2,(sign*.39,1.71,0),(.115,.12,.12))
        part(upper,0,(sign*.425,1.67,.015),(.155 if style=="guardian" else .13,.14,.14),exponent=.47)
        part(upper,3,(sign*.46,1.52,.035),(.094,.145,.09),exponent=.58)
        part(fore,2,(sign*.48,1.34,0),(.083,.083,.087))
        part(fore,0,(sign*.51,1.20,.015),(.12,.16,.105),exponent=.46)
        part(fore,1,(sign*.51,1.22,.115),(.062,.082,.026),exponent=.45,u=16,v=8)
        part(hand,2,(sign*.53,1.03,0),(.07,.065,.065))
        part(hand,0,(sign*.54,.955,.015),(.09,.09,.074),exponent=.48)
        part(hand,3,(sign*.54,.955,.082),(.06,.049,.02),exponent=.48,u=16,v=8)
        thigh,shin,foot=legs[i]
        part(thigh,2,(sign*.16,1.01,0),(.095,.12,.11))
        part(thigh,0,(sign*.17,.84,.01),(.129,.20,.115),exponent=.52)
        part(shin,2,(sign*.17,.61,0),(.095,.085,.09))
        part(shin,1,(sign*.17,.61,.095),(.10,.083,.045),exponent=.47,u=16,v=8)
        part(shin,0,(sign*.18,.39,.01),(.115,.185,.105),exponent=.47)
        part(shin,3,(sign*.18,.39,.103),(.060,.115,.028),exponent=.50,u=16,v=8)
        part(foot,2,(sign*.18,.17,0),(.087,.068,.083))
        part(foot,0,(sign*.18,.105,.075),(.13,.084,.18),exponent=.42)
        part(foot,2,(sign*.18,.039,.07),(.135,.034,.188),exponent=.40,u=16,v=8)
    buffer=_Buffer();primitives=[];vertices=triangles=0;zero_targets={}
    for material,b in enumerate(buckets):
        if not b["p"]:continue
        n=len(b["p"]);vertices+=n;triangles+=len(b["i"])//3
        if n>65535:raise ValueError("Procedural primitive budget exceeded")
        position=buffer.floats(b["p"],"VEC3",bounds=True,target=34962)
        normal=buffer.floats(b["n"],"VEC3",target=34962)
        joints=buffer.add(b"".join(bytes((j,0,0,0)) for j in b["j"]),"VEC4",5121,n,target=34962)
        # Quantized rigid skin weights save 12 bytes per vertex versus float4.
        weights=buffer.add(bytes((255,0,0,0))*n,"VEC4",5121,n,target=34962,normalized=True)
        indices=buffer.add(struct.pack("<"+"H"*len(b["i"]),*b["i"]),"SCALAR",5123,len(b["i"]),target=34963)
        targets=[]
        for kind in ("blink","smile"):
            rows=b[kind]
            if not any(y for _,y,_ in rows):
                if n not in zero_targets:zero_targets[n]=buffer.floats(rows,"VEC3",bounds=True,target=34962)
                index=zero_targets[n]
            else:index=buffer.floats(rows,"VEC3",bounds=True,target=34962)
            targets.append({"POSITION":index})
        primitives.append({"attributes":{"POSITION":position,"NORMAL":normal,"JOINTS_0":joints,"WEIGHTS_0":weights},"indices":indices,"material":material,"targets":targets})
    nodes=[{"name":"Kimho original armored character","mesh":0,"skin":0}];matrices=[]
    for i,(name,parent,p) in enumerate(rig):
        origin=(0,0,0) if parent is None else rig[parent][2]
        node={"name":name,"translation":[a-b for a,b in zip(p,origin)]}
        children=[k+1 for k,(_,q,_) in enumerate(rig) if q==i]
        if children:node["children"]=children
        nodes.append(node)
        matrices.append((1,0,0,0,0,1,0,0,0,0,1,0,-p[0],-p[1],-p[2],1))
    inverse=buffer.floats(matrices,"MAT4")
    # Nine key times sampled from a smooth periodic envelope (no step cuts).
    timestamps=[(i/8,) for i in range(9)]
    time_accessor=buffer.floats(timestamps,"SCALAR",bounds=True)
    wave=[.5-.5*cos(2*pi*t[0]) for t in timestamps]
    pulse=[sin(2*pi*t[0]) for t in timestamps]
    samplers=[];channels=[]
    def channel(joint,path,rows,kind):
        out=buffer.floats(rows,kind)
        samplers.append({"input":time_accessor,"output":out,"interpolation":"LINEAR"})
        channels.append({"sampler":len(samplers)-1,"target":{"node":joint+1,"path":path}})
    origin=rig[hips][2]
    channel(hips,"translation",[(origin[0]+.025*p,origin[1]+.035*a,origin[2]) for a,p in zip(wave,pulse)],"VEC3")
    channel(torso,"rotation",[_quat(1,.12*p) for p in pulse],"VEC4")
    channel(head,"rotation",[_quat(1,-.19*p) for p in pulse],"VEC4")
    for i,sign in enumerate((-1,1)):
        arm,fore,_=arms[i];raise_angle=(1.15 if gesture=="wave" and sign==1 else .30)
        channel(arm,"rotation",[_quat(2,sign*raise_angle*a) for a in wave],"VEC4")
        channel(fore,"rotation",[_quat(0,-(.62 if gesture=="ready" else .38)*a) for a in wave],"VEC4")
        thigh,shin,_=legs[i]
        channel(thigh,"rotation",[_quat(0,.075*sign*p) for p in pulse],"VEC4")
        channel(shin,"rotation",[_quat(0,.08*a) for a in wave],"VEC4")
    morph_weights=[]
    for i,a in enumerate(wave):
        morph_weights.extend(((1. if i==4 else 0.,),(.85*a,)))
    channel(-1,"weights",morph_weights,"SCALAR")
    gltf={"asset":{"version":"2.0","generator":"Kimho procedural character 3D v1"},
          "scene":0,"scenes":[{"nodes":[0,1]}],"nodes":nodes,
          "meshes":[{"name":"Original armor","primitives":primitives,"weights":[0,0],"extras":{"targetNames":list(MORPH_NAMES)}}],
          "skins":[{"name":"Original hierarchical armor rig","skeleton":1,"joints":list(range(1,len(rig)+1)),"inverseBindMatrices":inverse}],
          "materials":mats,"animations":[{"name":gesture,"samplers":samplers,"channels":channels}],
          "buffers":[{"byteLength":len(buffer.blob)}],"bufferViews":buffer.views,"accessors":buffer.accessors}
    raw=json.dumps(gltf,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode();raw+=b" "*(-len(raw)%4)
    body=struct.pack("<I4s",len(raw),b"JSON")+raw+struct.pack("<I4s",len(buffer.blob),b"BIN\0")+buffer.blob
    with path.open("xb") as f:f.write(struct.pack("<4sII",b"glTF",2,len(body)+12));f.write(body)
    return {"schema_version":GEOMETRY_VERSION,"style":style,"gesture":gesture,"outfit_color":color,
            "parts":parts,"vertices":vertices,"triangles":triangles,"joints":len(rig),"materials":len(mats),
            "morph_targets":list(MORPH_NAMES),"animation_seconds":1.,"animation_keyframes":len(timestamps),"bytes":path.stat().st_size}


@dataclass(frozen=True,init=False)
class ProceduralCharacter3DGenerator:
    """Callable for the existing versioned character cache generator registry.

    All render knobs participate in model_version; changing quality does not
    overwrite an old cached bundle. Mesh generation is stdlib-only; previews
    require the versioned local Blender CPU GLB preview module.
    """
    model_id=MODEL_ID
    resolution: tuple
    samples: int
    lighting_preset: str
    denoise: bool
    transparent: bool
    mesh_lod: str

    def __init__(self,*,resolution=(192,192),samples=4,lighting_preset="studio",denoise=True,transparent=False,mesh_lod="standard"):
        if (not isinstance(resolution,(tuple,list)) or len(resolution)!=2 or any(type(n) is not int or not 64<=n<=512 or n%2 for n in resolution)
            or type(samples) is not int or not 1<=samples<=16 or lighting_preset not in ("studio","soft","dramatic") or type(denoise) is not bool or type(transparent) is not bool or mesh_lod not in ("standard","low")):
            raise ValueError("Invalid procedural character preview profile")
        object.__setattr__(self,"resolution",tuple(resolution))
        object.__setattr__(self,"samples",samples)
        object.__setattr__(self,"lighting_preset",lighting_preset)
        object.__setattr__(self,"denoise",denoise)
        object.__setattr__(self,"transparent",transparent)
        object.__setattr__(self,"mesh_lod",mesh_lod)

    @classmethod
    def from_model_version(cls,version):
        # Logical version "1" is an alias for the fixed v1 default profile.
        # Cache requests canonicalize to the detailed profile, so alias and
        # explicit quality settings never generate duplicate bundles.
        if version=="1":return cls(resolution=(192,192),samples=4,lighting_preset="studio",denoise=True)
        match=re.fullmatch(r"1:cpu-preview-v2:([0-9]{2,3})x([0-9]{2,3}):s([0-9]{1,2}):(studio|soft|dramatic):d([01])(:a1)?(:l1)?",version) if isinstance(version,str) else None
        if not match:raise ValueError("Invalid procedural 3D model version")
        w,h,samples,lighting,denoise,alpha,lod=match.groups()
        obj=cls(resolution=(int(w),int(h)),samples=int(samples),lighting_preset=lighting,denoise=denoise=="1",transparent=alpha is not None,mesh_lod="low" if lod else "standard")
        if obj.model_version!=version:raise ValueError("Noncanonical procedural 3D model version")
        return obj

    @property
    def model_version(self):
        w,h=self.resolution
        return f"{GEOMETRY_VERSION}:cpu-preview-v2:{w}x{h}:s{self.samples}:{self.lighting_preset}:d{int(self.denoise)}"+(":a1" if self.transparent else "")+(":l1" if self.mesh_lod=="low" else "")

    def __call__(self,request,out,reference_path):
        if (not isinstance(request,dict) or request.get("model_id")!=self.model_id or request.get("model_version")!=self.model_version
            or request.get("dimension")!="3d" or request.get("reference") is not None or reference_path is not None):
            raise ValueError("Procedural 3D profile mismatch or unsupported image reference")
        views=request.get("views")
        if not isinstance(views,list) or not views or len(views)>3 or any(v not in ("front","side","back") for v in views) or len(set(views))!=len(views):
            raise ValueError("Invalid character preview views")
        try:
            from .glb_preview import GLB_CHARACTER_PREVIEW_CONTRACT_VERSION,render_glb_character_preview
        except ImportError as exc:
            raise RuntimeError("Procedural 3D generation requires GLB preview contract version 2") from exc
        if GLB_CHARACTER_PREVIEW_CONTRACT_VERSION!=2:
            raise RuntimeError("Procedural 3D generation requires GLB preview contract version 2")
        if self.transparent:
            from . import glb_preview
            if getattr(glb_preview,"GLB_CHARACTER_PREVIEW_ALPHA_PNG_VERSION",None)!=1:
                raise RuntimeError("Transparent character generation requires alpha PNG contract version 1")
        from .stage_artifact import fingerprint_stage_artifact
        asset=Path(out)/"character.glb"
        build_procedural_character_glb(asset,request["prompt"],request["seed"],outfit_color=request.get("outfit_color"),mesh_lod=self.mesh_lod)
        digest=fingerprint_stage_artifact(asset)["sha256"]
        for view in views:
            extra={"transparent_background":True} if self.transparent else {}
            render_glb_character_preview(asset,expected_sha256=digest,output_path=Path(out)/(view+".png"),resolution=self.resolution,
                samples=self.samples,lighting_preset=self.lighting_preset,camera_view=view,camera_fit_margin=.12,denoise=self.denoise,**extra)
