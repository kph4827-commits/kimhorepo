"""Versioned character generation adapter with verified, reusable local assets.

The caller supplies a licensed generator for the requested model. The bundled
CPU preview is a procedural reference-sheet fallback, not a trained AI model.
No network access or model download is performed by this module.
"""
import json
import hashlib
import os
import re
import struct
import tempfile
from copy import deepcopy
from contextlib import contextmanager
from math import isfinite
from pathlib import Path

from .stage_artifact import fingerprint_stage_artifact, stage_cache_key, verify_stage_artifact, snapshot_verified_stage_artifact
from .procedural_character3d import MODEL_ID as _CPU_3D_MODEL, MORPH_NAMES as _CPU_3D_MORPHS, ProceduralCharacter3DGenerator

_VIEWS = ("front", "side", "back")
_CPU_MODEL = "kimho-procedural-preview"
_MAX_ASSET_BYTES = 64 * 1024 * 1024
_ID = re.compile(r"[A-Za-z0-9_-]{1,128}\Z")
_COLOR = re.compile(r"#[0-9a-fA-F]{6}\Z")


def _request(character_id, prompt, seed, *, model_id, model_version, dimension,
             views, outfit_color, reference_fingerprint):
    if not isinstance(character_id, str) or not _ID.fullmatch(character_id):
        raise ValueError("Invalid character ID")
    if not isinstance(prompt, str) or not 1 <= len(prompt.strip()) <= 2048:
        raise ValueError("Invalid character prompt")
    if type(seed) is not int or not 0 <= seed < 2**32:
        raise ValueError("Invalid character seed")
    if any(not isinstance(x, str) or not 1 <= len(x.strip()) <= 128
           for x in (model_id, model_version)):
        raise ValueError("Invalid generator identity")
    if dimension not in ("2d", "3d"):
        raise ValueError("Invalid character dimension")
    if not isinstance(views, (tuple, list)) or not 1 <= len(views) <= 3 or any(v not in _VIEWS for v in views) or len(set(views)) != len(views):
        raise ValueError("Invalid character views")
    if outfit_color is not None and (not isinstance(outfit_color, str) or not _COLOR.fullmatch(outfit_color)):
        raise ValueError("Invalid outfit color")
    if reference_fingerprint is not None and (
            not isinstance(reference_fingerprint,dict) or set(reference_fingerprint)!={"schema_version","bytes","sha256"} or
            type(reference_fingerprint["schema_version"]) is not int or reference_fingerprint["schema_version"]!=1 or
            type(reference_fingerprint["bytes"]) is not int or not 1<=reference_fingerprint["bytes"]<=16*1024*1024 or
            not isinstance(reference_fingerprint["sha256"],str) or not re.fullmatch(r"[0-9a-f]{64}",reference_fingerprint["sha256"])):
        raise ValueError("Invalid reference fingerprint")
    return {"schema_version": 1, "type": "kimho_character_request",
            "character_id": character_id, "prompt": prompt.strip(), "seed": seed,
            "model_id": model_id, "model_version": model_version,
            "dimension": dimension, "views": [v for v in _VIEWS if v in views],
            "outfit_color": outfit_color.lower() if outfit_color else None,
            "reference": reference_fingerprint}


def _expected(request):
    names = [v + ".png" for v in request["views"]]
    if request["dimension"] == "3d":
        names.append("character.glb")
    return names


def _check_image(path, formats,*,pixel_fingerprint=False,min_opacity_milli=None,outfit_color=None,min_outfit_color_milli=None):
    from PIL import Image,ImageChops
    with Image.open(path, formats=formats) as image:
        w, h = image.size
        if not 1 <= w <= 4096 or not 1 <= h <= 4096:
            raise ValueError("Character image dimensions exceed budget")
        image.verify()
    with Image.open(path, formats=formats) as image:
        image.load()
        if pixel_fingerprint or min_opacity_milli is not None or min_outfit_color_milli is not None:
            # Both optional checks share the already decoded image and one
            # bounded stripe pass. Opacity is alpha-weighted area, not merely
            # the count of nonzero pixels (near-transparent noise cannot pass).
            digest=hashlib.sha256(struct.pack("<II",w,h)) if pixel_fingerprint else None
            visible=False;opacity_sum=0;outfit_sum=0
            target=tuple(int(outfit_color[i:i+2],16) for i in (1,3,5)) if min_outfit_color_milli is not None else None
            for y in range(0,h,64):
                stripe=image.crop((0,y,w,min(h,y+64))).convert("RGBA")
                alpha=stripe.getchannel("A");amin,amax=alpha.getextrema()
                visible|=amax>0
                if min_opacity_milli is not None:
                    if amin==amax:opacity_sum+=amin*stripe.width*stripe.height
                    else:opacity_sum+=sum(i*n for i,n in enumerate(alpha.histogram()))
                if target is not None:
                    # Match all RGB channels within 24/255, then weight by
                    # alpha. Hidden or nearly invisible matching pixels do
                    # not satisfy the authored outfit-color gate.
                    diff=ImageChops.difference(stripe.convert("RGB"),Image.new("RGB",stripe.size,target))
                    r,g,b=(c.point(lambda x:255 if x<=24 else 0) for c in diff.split())
                    match=ImageChops.darker(ImageChops.darker(r,g),b)
                    outfit_sum+=sum(i*n for i,n in enumerate(ImageChops.multiply(match,alpha).histogram()))
                if digest is not None:
                    # Keep partial alpha and visible colors exactly.
                    if amin==0:
                        if amax==0:stripe=Image.new("RGBA",stripe.size)
                        else:stripe.paste((0,0,0,0),(0,0,*stripe.size),alpha.point(lambda a:255 if a==0 else 0))
                    digest.update(stripe.tobytes())
            if not visible:raise ValueError("Character view is fully transparent")
            if min_opacity_milli is not None and opacity_sum*1000<min_opacity_milli*w*h*255:
                raise ValueError("Character view opacity coverage below minimum")
            if min_outfit_color_milli is not None and outfit_sum*1000<min_outfit_color_milli*w*h*255:
                raise ValueError("Character view authored outfit color coverage below minimum")
            if digest is not None:return (w,h),digest.hexdigest()
    return (w,h)


def _validate_outfit_coverage(value,color=None,*,require_color=False):
    if value is not None:
        if type(value) is not int or not 1<=value<=1000:raise ValueError("Invalid minimum outfit color coverage")
        if require_color and (not isinstance(color,str) or not _COLOR.fullmatch(color)):
            raise ValueError("Outfit color coverage requires authored outfit color")


def _validate_view_opacity(value):
    if value is not None and (type(value) is not int or not 1<=value<=1000):
        raise ValueError("Invalid minimum character view opacity")
    return value


def _validate_view_size(size):
    if size is not None and (not isinstance(size,(tuple,list)) or len(size)!=2 or any(type(v) is not int or not 1<=v<=4096 for v in size)):
        raise ValueError("Invalid required character view size")
    return tuple(size) if size is not None else None


def _require_view_size(actual,required):
    if required is not None and tuple(actual)!=required:
        raise ValueError("Character view size mismatch")


def _require_distinct_view_fingerprints(fingerprints,required):
    if type(required) is not bool:raise ValueError("Invalid distinct character view policy")
    if required:
        hashes=[data["sha256"] for name,data in fingerprints.items() if name.endswith(".png")]
        if len(hashes)!=len(set(hashes)):raise ValueError("Duplicate character view content")


def _check_format(path,*,verify_skin_weights=False,verify_morph_payload=False,pixel_fingerprint=False,min_opacity_milli=None,outfit_color=None,min_outfit_color_milli=None):
    """Validate PNG decode and GLB container metadata, not artistic quality."""
    if path.suffix == ".png":
        return _check_image(path, ["PNG"],pixel_fingerprint=pixel_fingerprint,min_opacity_milli=min_opacity_milli,outfit_color=outfit_color,min_outfit_color_milli=min_outfit_color_milli)
    else:
        with path.open("rb") as f:
            header = f.read(12)
            if len(header) != 12:
                raise ValueError("Invalid GLB header")
            magic, version, length = struct.unpack("<4sII", header)
            if (magic, version, length) != (b"glTF", 2, path.stat().st_size) or length < 20:
                raise ValueError("Invalid GLB container")
            size, kind = struct.unpack("<I4s", f.read(8))
            if kind != b"JSON" or not 0 < size <= min(length-20, 4*1024*1024) or size % 4:
                raise ValueError("Invalid GLB JSON chunk")
            data = json.loads(f.read(size))
            if (not isinstance(data, dict) or not isinstance(data.get("asset"), dict) or
                    data["asset"].get("version") != "2.0" or not isinstance(data.get("meshes"), list) or not data["meshes"]):
                raise ValueError("GLB character mesh metadata missing")
            buffers=data.get("buffers",[])
            images=data.get("images",[])
            if (not isinstance(buffers,list) or len(buffers)!=1 or
                    not isinstance(buffers[0],dict) or "uri" in buffers[0] or
                    type(buffers[0].get("byteLength")) is not int or buffers[0]["byteLength"]<1 or
                    not isinstance(images,list) or any(not isinstance(image,dict) or "uri" in image for image in images)):
                raise ValueError("GLB must contain self-contained character resources")
            binary_length=None;binary_start=None
            while f.tell() < length:
                chunk = f.read(8)
                if len(chunk) != 8:
                    raise ValueError("Truncated GLB chunk")
                size, kind = struct.unpack("<I4s", chunk)
                if size % 4 or size > length-f.tell():
                    raise ValueError("Invalid GLB chunk length")
                if kind==b"BIN\0":
                    if binary_length is not None:raise ValueError("Duplicate GLB binary chunk")
                    binary_length=size;binary_start=f.tell()
                f.seek(size, os.SEEK_CUR)
            if binary_length is None or not buffers[0]["byteLength"]<=binary_length<=buffers[0]["byteLength"]+3:
                raise ValueError("GLB binary buffer length mismatch")
            return _glb_capabilities(data,skin_reader=(f,binary_start) if verify_skin_weights else None,morph_reader=(f,binary_start) if verify_morph_payload else None)


def _glb_capabilities(data,*,skin_reader=None,morph_reader=None):
    """Conservative metadata contract: linked skin, joints, dense binary ranges.
    Optional bounded payload checks validate supported dense skin weights; hierarchy and motion not certified.
    """
    nodes=data.get("nodes",[]);skins=data.get("skins",[]);meshes=data["meshes"]
    def index(value,rows):
        return type(value) is int and 0<=value<len(rows)
    views=data.get("bufferViews",[]);buffer_bytes=data["buffers"][0]["byteLength"]
    def fits(accessor):
        # Dense supported accessor layout only; reject sparse/invalid bounds.
        if "sparse" in accessor or not isinstance(views,list) or not index(accessor.get("bufferView"),views):return False
        view=views[accessor["bufferView"]]
        if not isinstance(view,dict) or type(view.get("buffer")) is not int or view["buffer"]!=0:return False
        if type(accessor.get("componentType")) is not int or not isinstance(accessor.get("type"),str):return False
        component={5121:1,5123:2,5126:4}.get(accessor.get("componentType"))
        width={"SCALAR":1,"VEC3":3,"VEC4":4,"MAT4":16}.get(accessor.get("type"))
        if component is None or width is None:return False
        elem=component*width;start=view.get("byteOffset",0);length=view.get("byteLength")
        offset=accessor.get("byteOffset",0);stride=view.get("byteStride",elem)
        if any(type(v) is not int for v in (start,length,offset,stride)) or min(start,offset)<0 or length<1:return False
        if start+length>buffer_bytes or (start+offset)%component or stride<elem or stride%component:return False
        if "byteStride" in view and (stride%4 or not 4<=stride<=252):return False
        return offset+(accessor["count"]-1)*stride+elem<=length
    # glTF node hierarchy must be acyclic, with at most one parent per node.
    parent={};hierarchy_valid=isinstance(nodes,list) and len(nodes)<=100000
    if hierarchy_valid:
        for i,node in enumerate(nodes):
            children=node.get("children",[]) if isinstance(node,dict) else None
            if not isinstance(children,list) or any(not index(child,nodes) or child==i or child in parent for child in children) or len(set(children))!=len(children):
                hierarchy_valid=False;break
            parent.update((child,i) for child in children)
    if hierarchy_valid:
        done=set()
        for i in range(len(nodes)):
            chain=set();j=i
            while j is not None and j not in done:
                if j in chain:hierarchy_valid=False;break
                chain.add(j);j=parent.get(j)
            if not hierarchy_valid:break
            done.update(chain)
    # One traversal labels every subtree; ancestry is O(1) per joint, rather
    # than retaining a descendant set for every distinct skin skeleton.
    enter={};leave={}
    if hierarchy_valid:
        clock=0
        for root in range(len(nodes)):
            if root in parent:continue
            stack=[(root,False)]
            while stack:
                j,exit_node=stack.pop()
                if exit_node:leave[j]=clock;continue
                enter[j]=clock;clock+=1
                stack.append((j,True))
                stack.extend((child,False) for child in reversed(nodes[j].get("children",[])))
    def invertible(matrix):
        if not all(isfinite(v) for v in matrix):return False
        # glTF matrices are column-major. Affine transform last row is
        # (0,0,0,1). Normalize each spatial row before testing determinant
        # so valid small-unit rigs are not rejected just by their scale.
        if any(abs(matrix[i])>1e-6 for i in (3,7,11)) or abs(matrix[15]-1)>1e-6:return False
        rows=[(matrix[i],matrix[i+4],matrix[i+8]) for i in range(3)]
        scales=[max(map(abs,row)) for row in rows]
        if not all(scales):return False
        (a,b,c),(d,e,f),(g,h,i)=[tuple(x/k for x in row) for row,k in zip(rows,scales)]
        return abs(a*(e*i-f*h)-b*(d*i-f*g)+c*(d*h-e*g))>1e-8
    matrix_checks={};checked_matrices=0
    def check_matrices(i,a):
        nonlocal checked_matrices
        if i in matrix_checks:return matrix_checks[i]
        if checked_matrices+a["count"]>100000:return False
        checked_matrices+=a["count"]
        stream,base=skin_reader;view=views[a["bufferView"]]
        start=base+view.get("byteOffset",0)+a.get("byteOffset",0)
        stride=view.get("byteStride",64);valid=True
        for offset in range(0,a["count"],1024):
            n=min(1024,a["count"]-offset)
            stream.seek(start+offset*stride);raw=stream.read((n-1)*stride+64)
            if len(raw)!=(n-1)*stride+64 or any(not invertible(struct.unpack_from("<16f",raw,k*stride)) for k in range(n)):
                valid=False;break
        matrix_checks[i]=valid
        return valid
    def skin_hierarchy(skin,joints,accessors):
        if not hierarchy_valid:return False
        if "skeleton" in skin:
            root=skin["skeleton"]
            if not index(root,nodes):return False
            if any(not enter[root]<=enter[j]<leave[root] for j in joints):return False
        if "inverseBindMatrices" in skin:
            i=skin["inverseBindMatrices"]
            if not index(i,accessors):return False
            a=accessors[i]
            if (not isinstance(a,dict) or type(a.get("count")) is not int or a["count"]!=len(joints) or
                a.get("type")!="MAT4" or a.get("componentType")!=5126 or not fits(a)):return False
            if skin_reader is not None and not check_matrices(i,a):return False
        return True
    checked_vertices=0;weight_checks={};weight_payload_checks={};all_weights=True
    def check_primitive_weights(primitive,accessors,joints):
        nonlocal checked_vertices
        attrs=primitive["attributes"];joint=accessors[attrs["JOINTS_0"]];weight=accessors[attrs["WEIGHTS_0"]]
        count=joint["count"]
        if checked_vertices+count>250000:return False
        checked_vertices+=count
        stream,base=skin_reader
        def layout(accessor):
            view=views[accessor["bufferView"]]
            fmt=struct.Struct("<4"+{5121:"B",5123:"H",5126:"f"}[accessor["componentType"]])
            return base+view.get("byteOffset",0)+accessor.get("byteOffset",0),view.get("byteStride",fmt.size),fmt
        jo,js,jf=layout(joint);wo,ws,wf=layout(weight)
        scale={5121:255.,5123:65535.,5126:1.}[weight["componentType"]]
        tolerance=max(.001,2/scale) if scale!=1 else .001
        for start in range(0,count,1024):
            n=min(1024,count-start)
            stream.seek(jo+start*js);jr=stream.read((n-1)*js+jf.size)
            stream.seek(wo+start*ws);wr=stream.read((n-1)*ws+wf.size)
            if len(jr)!=(n-1)*js+jf.size or len(wr)!=(n-1)*ws+wf.size:return False
            for i in range(n):
                indices=jf.unpack_from(jr,i*js);weights=tuple(v/scale for v in wf.unpack_from(wr,i*ws))
                if any(j>=len(joints) for j in indices) or any(not isfinite(v) or not 0<=v<=1 for v in weights) or abs(sum(weights)-1)>tolerance:return False
        return True
    def verify_primitive_weight_payload(primitive,accessors,joints):
        # The dense payload depends on the two accessor IDs and joint-count
        # bound, not on the identity of the mesh node or skeleton.
        attrs=primitive["attributes"];key=(attrs["JOINTS_0"],attrs["WEIGHTS_0"],len(joints))
        if key not in weight_payload_checks:
            weight_payload_checks[key]=check_primitive_weights(primitive,accessors,joints)
        return weight_payload_checks[key]
    linked=set();joint_nodes=set();skin_mesh_nodes={};declared_skin_nodes=set();verified_skin_nodes=set()
    if isinstance(nodes,list) and isinstance(skins,list):
        for node_index,node in enumerate(nodes):
            if skin_reader is not None and isinstance(node,dict) and "skin" in node:declared_skin_nodes.add(node_index)
            if not isinstance(node,dict) or not index(node.get("mesh"),meshes) or not index(node.get("skin"),skins):continue
            mesh=meshes[node["mesh"]];skin=skins[node["skin"]]
            if not isinstance(mesh,dict) or not isinstance(skin,dict):continue
            joints=skin.get("joints")
            if not isinstance(joints,list) or not joints or any(not index(j,nodes) or not isinstance(nodes[j],dict) for j in joints) or len(set(joints))!=len(joints):continue
            primitives=mesh.get("primitives")
            if not isinstance(primitives,list) or not primitives:continue
            accessors=data.get("accessors",[])
            if not isinstance(accessors,list) or not skin_hierarchy(skin,joints,accessors):continue
            def skinned_primitive(primitive):
                if not isinstance(primitive,dict) or not isinstance(primitive.get("attributes"),dict):return False
                attrs=primitive["attributes"]
                if not all(index(attrs.get(k),accessors) for k in ("POSITION","JOINTS_0","WEIGHTS_0")):return False
                position,joint,weight=(accessors[attrs[k]] for k in ("POSITION","JOINTS_0","WEIGHTS_0"))
                if not all(isinstance(a,dict) and type(a.get("count")) is int and a["count"]>0 for a in (position,joint,weight)):return False
                return (all(fits(a) for a in (position,joint,weight)) and position["count"]==joint["count"]==weight["count"] and
                    position.get("type")=="VEC3" and position.get("componentType")==5126 and
                    joint.get("type")=="VEC4" and joint.get("componentType") in (5121,5123) and
                    weight.get("type")=="VEC4" and (weight.get("componentType")==5126 or
                    (weight.get("componentType") in (5121,5123) and weight.get("normalized") is True)))
            if not all(skinned_primitive(p) for p in primitives):continue
            linked.add(node["skin"]);joint_nodes.update(joints)
            if skin_reader is not None:skin_mesh_nodes.setdefault(node["skin"],[]).append(node_index)
            if skin_reader is not None:
                key=(node["mesh"],node["skin"])
                if key not in weight_checks:weight_checks[key]=all(verify_primitive_weight_payload(p,accessors,joints) for p in primitives)
                all_weights &= weight_checks[key]
                if weight_checks[key]:verified_skin_nodes.add(node_index)
    # Named shape targets use the conventional glTF extras.targetNames.
    # Only expose names when every primitive has compatible dense POSITION
    # morph accessor metadata. No semantic facial-expression claim.
    morph_names=set();morph_meshes=0
    checked_morphs=set();nonunit_vectors=set();checked_morph_vertices=0;target_payloads=set();base_payloads=set();base_shading_payloads=set()
    checked_shading_pairs=set();checked_shading_vertices=0;payload_bytes_read=0
    def payload_layout(a,width):
        stream,base=morph_reader;v=views[a["bufferView"]]
        return base+v.get("byteOffset",0)+a.get("byteOffset",0),v.get("byteStride",width)
    def payload_chunk(layout,width,offset,n):
        nonlocal payload_bytes_read
        stream,_=morph_reader;start,stride=layout;size=(n-1)*stride+width
        stream.seek(start+offset*stride);raw=stream.read(size);payload_bytes_read+=len(raw)
        if len(raw)!=size:raise ValueError("Truncated character morph payload")
        return raw
    def check_vector(i,row):
        if not all(map(isfinite,row)):raise ValueError("Non-finite character morph payload")
        if len(row)==4 and abs(abs(row[3])-1)>1e-6:raise ValueError("Invalid character tangent handedness")
        if i not in nonunit_vectors and abs(row[0]*row[0]+row[1]*row[1]+row[2]*row[2]-1)>1e-3:
            nonunit_vectors.add(i)
    def check_shading_pair(ni,ti):
        nonlocal checked_shading_vertices,checked_morph_vertices
        if (ni,ti) in checked_shading_pairs:return
        na,ta=accessors[ni],accessors[ti];count=na["count"]
        if checked_shading_vertices+count>2000000:raise ValueError("Character shading pair budget exceeded")
        fresh={ni,ti}-checked_morphs
        if checked_morph_vertices+len(fresh)*count>2000000:raise ValueError("Character morph payload budget exceeded")
        nl=payload_layout(na,12);tl=payload_layout(ta,16)
        nf=struct.Struct("<3f");tf=struct.Struct("<4f")
        if ni in nonunit_vectors or ti in nonunit_vectors:raise ValueError("Non-unit character base shading vector")
        for offset in range(0,count,1024):
            n=min(1024,count-offset)
            nr=payload_chunk(nl,12,offset,n);tr=payload_chunk(tl,16,offset,n)
            for j in range(n):
                normal=nf.unpack_from(nr,j*nl[1]);tangent=tf.unpack_from(tr,j*tl[1])
                if ni in fresh:check_vector(ni,normal)
                if ti in fresh:check_vector(ti,tangent)
                if ni in nonunit_vectors or ti in nonunit_vectors:raise ValueError("Non-unit character base shading vector")
                if abs(sum(a*b for a,b in zip(normal,tangent)))>1e-3:raise ValueError("Non-orthogonal character shading vectors")
        checked_morphs.update(fresh);checked_morph_vertices+=len(fresh)*count
        checked_shading_pairs.add((ni,ti));checked_shading_vertices+=count
    def check_morph_payload(i,a):
        nonlocal checked_morph_vertices
        if i in checked_morphs:return
        count=a["count"]
        if checked_morph_vertices+count>2000000:raise ValueError("Character morph payload budget exceeded")
        fmt=struct.Struct("<4f" if a["type"]=="VEC4" else "<3f");width=fmt.size
        layout=payload_layout(a,width);stride=layout[1]
        for offset in range(0,count,1024):
            n=min(1024,count-offset);raw=payload_chunk(layout,width,offset,n)
            rows=fmt.iter_unpack(raw) if stride==width else (fmt.unpack_from(raw,k*stride) for k in range(n))
            for row in rows:check_vector(i,row)
        checked_morphs.add(i);checked_morph_vertices+=count
    accessors=data.get("accessors",[])
    if isinstance(accessors,list) and isinstance(nodes,list):
        # Ignore unreferenced mesh library entries: a named target must be
        # attached to a node, not merely declared in the unused mesh table.
        linked_mesh_indices={n["mesh"] for n in nodes if isinstance(n,dict) and index(n.get("mesh"),meshes)}
        for mesh_index in sorted(linked_mesh_indices):
            mesh=meshes[mesh_index]
            if not isinstance(mesh,dict):continue
            extra=mesh.get("extras",{});names=extra.get("targetNames") if isinstance(extra,dict) else None
            primitives=mesh.get("primitives")
            if (not isinstance(names,list) or not 1<=len(names)<=128 or
                any(not isinstance(n,str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,128}",n) for n in names) or len(set(names))!=len(names) or
                not isinstance(primitives,list) or not primitives):continue
            def valid_primitive_morph(primitive):
                if not isinstance(primitive,dict) or not isinstance(primitive.get("attributes"),dict):return False
                pi=primitive["attributes"].get("POSITION");targets=primitive.get("targets")
                if not index(pi,accessors) or not isinstance(targets,list) or len(targets)!=len(names):return False
                position=accessors[pi]
                if not isinstance(position,dict) or type(position.get("count")) is not int or position["count"]<1 or position.get("type")!="VEC3" or position.get("componentType")!=5126 or not fits(position):return False
                for target in targets:
                    if not isinstance(target,dict) or not index(target.get("POSITION"),accessors):return False
                    a=accessors[target["POSITION"]]
                    if not isinstance(a,dict) or a.get("count")!=position["count"] or type(a.get("count")) is not int or a.get("type")!="VEC3" or a.get("componentType")!=5126 or not fits(a):return False
                return True
            if all(valid_primitive_morph(p) for p in primitives):
                if len(morph_names|set(names))>4096:raise ValueError("Character morph target metadata budget exceeded")
                if morph_reader is not None:
                    for primitive in primitives:
                        base_index=primitive["attributes"]["POSITION"]
                        base_payloads.add(base_index);check_morph_payload(base_index,accessors[base_index])
                        count=accessors[base_index]["count"]
                        # Strict mode also verifies optional base shading data.
                        # Base tangent is VEC4 with handedness, morph tangent VEC3.
                        for semantic,kind in (("NORMAL","VEC3"),("TANGENT","VEC4")):
                            if semantic not in primitive["attributes"]:continue
                            i=primitive["attributes"][semantic]
                            if not index(i,accessors):raise ValueError("Invalid character base shading accessor")
                            a=accessors[i]
                            if (not isinstance(a,dict) or type(a.get("count")) is not int or a["count"]!=count or
                                a.get("type")!=kind or a.get("componentType")!=5126 or not fits(a)):
                                raise ValueError("Invalid character base shading accessor")
                            base_shading_payloads.add(i)
                        attrs=primitive["attributes"]
                        if "NORMAL" in attrs and "TANGENT" in attrs:
                            # One bounded paired read validates finite/unit/handedness
                            # and orthogonality, with shared accessors accounted once.
                            check_shading_pair(attrs["NORMAL"],attrs["TANGENT"])
                        else:
                            for semantic in ("NORMAL","TANGENT"):
                                if semantic in attrs:
                                    i=attrs[semantic];check_morph_payload(i,accessors[i])
                                    if i in nonunit_vectors:raise ValueError("Non-unit character base shading vector")
                        for target in primitive["targets"]:
                            # glTF morph POSITION/NORMAL/TANGENT deltas are
                            # dense float VEC3 even when base tangents are VEC4.
                            for semantic in ("POSITION","NORMAL","TANGENT"):
                                if semantic not in target:continue
                                i=target[semantic]
                                if not index(i,accessors):raise ValueError("Invalid character morph payload accessor")
                                a=accessors[i]
                                if (not isinstance(a,dict) or type(a.get("count")) is not int or a["count"]!=count or
                                    a.get("type")!="VEC3" or a.get("componentType")!=5126 or not fits(a)):
                                    raise ValueError("Invalid character morph payload accessor")
                                target_payloads.add(i);check_morph_payload(i,a)
                morph_meshes+=1;morph_names.update(names)
    result={"schema_version":1,"mesh_count":len(meshes),"linked_skin_count":len(linked),"joint_node_count":len(joint_nodes),"rig_metadata_present":bool(linked),"rig_node_hierarchy_valid":hierarchy_valid,"morph_mesh_count":morph_meshes,"morph_target_names":sorted(morph_names)}
    if morph_reader is not None:result.update(morph_payload_valid=bool(morph_meshes),morph_accessors_checked=len(target_payloads),morph_vertices_checked=sum(accessors[i]["count"] for i in target_payloads),base_position_accessors_checked=len(base_payloads),base_position_vertices_checked=sum(accessors[i]["count"] for i in base_payloads),base_shading_accessors_checked=len(base_shading_payloads),base_shading_vertices_checked=sum(accessors[i]["count"] for i in base_shading_payloads),unique_payload_accessors_checked=len(checked_morphs),base_shading_pairs_checked=len(checked_shading_pairs),base_shading_pair_vertices_checked=checked_shading_vertices,morph_payload_bytes_read=payload_bytes_read)
    if skin_reader is not None:
        unverified=declared_skin_nodes-verified_skin_nodes
        if len(declared_skin_nodes)>16384:raise ValueError("Character skin mesh membership budget exceeded")
        # A valid mesh must not conceal an additional malformed skinned node.
        # Strict validation fails closed; permissive metadata remains intact.
        result.update(skin_weights_valid=bool(linked) and all_weights and not unverified,skin_weight_vertices_checked=checked_vertices,skin_weight_payloads_checked=len(weight_payload_checks),bind_matrices_checked=checked_matrices,unverified_skin_mesh_node_ids=sorted(unverified))
    verified_skin_mesh_nodes=[]
    if skin_reader is not None:
        if result["skin_weights_valid"]:
            if len(linked)>4096:raise ValueError("Character linked skin count budget exceeded")
            mesh_links=0
            for skin_index in sorted(linked):
                mesh_ids=skin_mesh_nodes[skin_index];mesh_links+=len(mesh_ids)
                if len(mesh_ids)>4096 or mesh_links>16384:raise ValueError("Character skin mesh membership budget exceeded")
                verified_skin_mesh_nodes.append({"skin_index":skin_index,"mesh_node_ids":mesh_ids})
        result["verified_skin_mesh_nodes"]=verified_skin_mesh_nodes
    reader=morph_reader if morph_reader is not None else skin_reader
    if reader is not None and "animations" in data:
        # Time ranges only, not animation output/pose certification. Reuse
        # each actual dense FLOAT input accessor once across all channels.
        animations=data["animations"];accessors=data.get("accessors",[])
        if not isinstance(animations,list) or not 1<=len(animations)<=128 or not isinstance(accessors,list):
            raise ValueError("Invalid character animation metadata")
        stream,base=reader;time_cache={};output_cache=set();rotation_checks=set();clip_ranges=[];clip_paths=[];clip_channel_counts=[];clip_channel_nodes=[];clip_interpolations=[];clip_joint_channel_nodes=[];clip_skin_joint_channel_nodes=[];checked_keys=0;output_values=0;scan_values=0;quaternions_checked=0;channel_total=0;sampler_total=0
        def time_range(i):
            nonlocal checked_keys
            if i in time_cache:return time_cache[i]
            if not index(i,accessors):raise ValueError("Invalid character animation time accessor")
            a=accessors[i]
            if (not isinstance(a,dict) or a.get("type")!="SCALAR" or a.get("componentType")!=5126 or
                type(a.get("count")) is not int or a["count"]<1 or not fits(a)):
                raise ValueError("Invalid character animation time accessor")
            count=a["count"]
            if checked_keys+count>250000:raise ValueError("Character animation key budget exceeded")
            v=views[a["bufferView"]];start=base+v.get("byteOffset",0)+a.get("byteOffset",0);stride=v.get("byteStride",4)
            first=previous=None;fmt=struct.Struct("<f")
            for offset in range(0,count,1024):
                n=min(1024,count-offset);size=(n-1)*stride+4
                stream.seek(start+offset*stride);raw=stream.read(size)
                if len(raw)!=size:raise ValueError("Truncated character animation time payload")
                for j in range(n):
                    t=fmt.unpack_from(raw,j*stride)[0]
                    if not isfinite(t) or not 0<=t<=1000000 or (previous is not None and t<=previous):
                        raise ValueError("Invalid character animation key times")
                    if first is None:first=t
                    previous=t
            checked_keys+=count;time_cache[i]=(first,previous);return time_cache[i]
        def check_output(channel,sampler):
            nonlocal output_values,scan_values,quaternions_checked
            target=channel.get("target")
            if not isinstance(target,dict) or not isinstance(nodes,list) or not index(target.get("node"),nodes) or not isinstance(nodes[target["node"]],dict):
                raise ValueError("Invalid character animation target")
            path=target.get("path");interp=sampler.get("interpolation","LINEAR")
            if path not in ("translation","rotation","scale","weights") or interp not in ("LINEAR","STEP","CUBICSPLINE"):
                raise ValueError("Unsupported character animation channel")
            count=accessors[sampler["input"]]["count"]*(3 if interp=="CUBICSPLINE" else 1)
            kind="VEC4" if path=="rotation" else "VEC3"
            if path=="weights":
                kind="SCALAR";mi=nodes[target["node"]].get("mesh")
                if not index(mi,meshes) or not isinstance(meshes[mi],dict):raise ValueError("Invalid animated morph mesh")
                primitives=meshes[mi].get("primitives")
                if not isinstance(primitives,list) or not primitives or any(not isinstance(p,dict) or not isinstance(p.get("targets"),list) or not 1<=len(p["targets"])<=128 for p in primitives):
                    raise ValueError("Invalid animated morph targets")
                n=len(primitives[0]["targets"])
                if any(len(p["targets"])!=n for p in primitives):raise ValueError("Inconsistent animated morph count")
                count*=n
            oi=sampler.get("output")
            if not index(oi,accessors):raise ValueError("Invalid animation output accessor")
            a=accessors[oi]
            if (not isinstance(a,dict) or type(a.get("count")) is not int or a["count"]!=count or
                a.get("type")!=kind or a.get("componentType")!=5126 or not fits(a)):
                raise ValueError("Invalid animation output shape")
            fresh=oi not in output_cache;mode=(oi,interp=="CUBICSPLINE")
            rotate=path=="rotation" and mode not in rotation_checks
            if not fresh and not rotate:return
            width={"SCALAR":1,"VEC3":3,"VEC4":4}[kind]
            if scan_values+width*count>2000000:raise ValueError("Animation output value budget exceeded")
            fmt=struct.Struct("<"+"f"*width);v=views[a["bufferView"]];stride=v.get("byteStride",fmt.size)
            start=base+v.get("byteOffset",0)+a.get("byteOffset",0)
            for offset in range(0,count,1024):
                n=min(1024,count-offset);size=(n-1)*stride+fmt.size
                stream.seek(start+offset*stride);raw=stream.read(size)
                if len(raw)!=size:raise ValueError("Truncated animation output payload")
                rows=fmt.iter_unpack(raw) if stride==fmt.size else (fmt.unpack_from(raw,j*stride) for j in range(n))
                for j,row in enumerate(rows):
                    if not all(map(isfinite,row)):raise ValueError("Non-finite animation output value")
                    # Cubic tangents are derivatives, not unit rotations.
                    if rotate and (not mode[1] or (offset+j)%3==1):
                        if abs(sum(v*v for v in row)-1)>1e-3:raise ValueError("Non-unit animation rotation")
                        quaternions_checked+=1
            scan_values+=width*count
            if fresh:output_cache.add(oi);output_values+=width*count
            if rotate:rotation_checks.add(mode)
        joint_skins={};skin_assignments=0
        if verified_skin_mesh_nodes:
            links=0
            for membership in verified_skin_mesh_nodes:
                skin_index=membership["skin_index"]
                joints=skins[skin_index]["joints"];links+=len(joints)
                if links>250000:raise ValueError("Character joint skin membership budget exceeded")
                for node in joints:joint_skins.setdefault(node,[]).append(skin_index)
        for animation in animations:
            if not isinstance(animation,dict):raise ValueError("Invalid character animation metadata")
            samplers=animation.get("samplers");channels=animation.get("channels")
            if not isinstance(samplers,list) or not samplers or not isinstance(channels,list) or not channels:
                raise ValueError("Invalid character animation metadata")
            sampler_total+=len(samplers);channel_total+=len(channels)
            if sampler_total>4096 or channel_total>4096:raise ValueError("Character animation channel budget exceeded")
            used=set();targets=set();paths=set()
            for channel in channels:
                if not isinstance(channel,dict) or not index(channel.get("sampler"),samplers):raise ValueError("Invalid character animation channel")
                target=channel.get("target")
                if (not isinstance(target,dict) or not isinstance(nodes,list) or not index(target.get("node"),nodes) or
                    target.get("path") not in ("translation","rotation","scale","weights")):
                    raise ValueError("Invalid character animation target")
                pair=(target["node"],target["path"])
                if pair in targets:raise ValueError("Duplicate character animation target")
                targets.add(pair);paths.add(pair[1]);used.add(channel["sampler"])
            clip_paths.append(sorted(paths));clip_channel_counts.append(len(targets))
            spans=[]
            for j in sorted(used):
                sampler=samplers[j]
                if not isinstance(sampler,dict) or not index(sampler.get("input"),accessors):raise ValueError("Invalid character animation sampler")
                spans.append(time_range(sampler["input"]))
            for channel in channels:check_output(channel,samplers[channel["sampler"]])
            by_path={path:[] for path in sorted(paths)}
            for node,path in sorted(targets):by_path[path].append(node)
            clip_channel_nodes.append(by_path)
            # A joint-specific claim additionally requires verified skin weights.
            joint_channels={}
            if skin_reader is not None and linked and all_weights:
                for path,indices in by_path.items():
                    if path!="weights":
                        matching=[node for node in indices if node in joint_nodes]
                        if matching:joint_channels[path]=matching
            clip_joint_channel_nodes.append(joint_channels)
            by_skin={}
            for path,indices in joint_channels.items():
                for node in indices:
                    for skin_index in joint_skins.get(node,()):
                        skin_assignments+=1
                        if skin_assignments>16384:raise ValueError("Character skin channel membership budget exceeded")
                        by_skin.setdefault(skin_index,{}).setdefault(path,[]).append(node)
            clip_skin_joint_channel_nodes.append([{"skin_index":i,"channels":by_skin[i]} for i in sorted(by_skin)])
            clip_interpolations.append(sorted({samplers[j].get("interpolation","LINEAR") for j in used}))
            clip_ranges.append({"start_seconds":min(a for a,b in spans),"end_seconds":max(b for a,b in spans)})
        result["animation_timing"]={"schema_version":1,"clips":clip_ranges,"unique_time_accessors":len(time_cache),"time_keys_checked":checked_keys,"unique_output_accessors":len(output_cache),"output_values_checked":output_values,"output_scalar_values_read":scan_values,"rotation_quaternions_checked":quaternions_checked,"clip_channel_paths":clip_paths,"clip_channel_counts":clip_channel_counts,"clip_channel_nodes":clip_channel_nodes,"clip_interpolations":clip_interpolations,"clip_joint_channel_nodes":clip_joint_channel_nodes,"clip_skin_joint_channel_nodes":clip_skin_joint_channel_nodes,"verified_skin_mesh_nodes":verified_skin_mesh_nodes}
    return result



def procedural_character_preview(request, output_dir, reference_path):
    """Create matching front/side/back original raster character previews on CPU."""
    if request["dimension"] != "2d" or reference_path is not None:
        raise ValueError("CPU preview supports text-seeded 2D only")
    from PIL import Image, ImageDraw
    import random
    rng = random.Random(request["seed"] ^ int(stage_cache_key("appearance", "1", request["prompt"])[:8], 16))
    suit = request["outfit_color"] or rng.choice(["#326e99", "#7b416d", "#397d6b", "#b36c37"])
    hair = rng.choice(["#302b36", "#6c4839", "#875840"])
    skin = rng.choice(["#e5b18e", "#ac7655", "#f4d2ad"])
    width = rng.randint(17, 22)
    root = Path(output_dir)
    for view in request["views"]:
        image = Image.new("RGB", (128, 160), "#edf2f5")
        draw = ImageDraw.Draw(image)
        draw.ellipse((31, 139, 97, 150), fill="#cbd5dd")
        side = view == "side"
        radius = width - (5 if side else 0)
        draw.rounded_rectangle((64-radius, 64, 64+radius, 112), 8, fill=suit, outline="#263245", width=2)
        for x in ([64] if side else [54, 74]):
            draw.rounded_rectangle((x-6, 106, x+6, 141), 4, fill="#314051", outline="#263245")
            draw.rounded_rectangle((x-8, 135, x+8, 144), 3, fill="#263245")
        for x in ([64+radius] if side else [64-radius,64+radius]):
            draw.rounded_rectangle((x-5, 68, x+5, 105), 4, fill=suit, outline="#263245")
            draw.ellipse((x-5, 100, x+5, 110), fill=skin)
        draw.ellipse((64-radius, 24, 64+radius, 66), fill=skin, outline="#263245", width=2)
        draw.pieslice((64-radius, 21, 64+radius, 60), 180, 360, fill=hair)
        if view == "back":
            draw.rounded_rectangle((64-radius+2, 33, 64+radius-2, 61), 5, fill=hair)
        else:
            for x in ([70] if side else [57, 71]):
                draw.ellipse((x-2, 46, x+2, 50), fill="#263245")
            draw.line((66 if side else 60, 57, 73 if side else 68, 57), fill="#885b54", width=2)
        image.save(root / (view + ".png"), format="PNG")


def _validate_local_glb_manifest(request,assets):
    if request["model_id"]!="kimho-local-glb":return
    identity=re.fullmatch(r"1:([0-9a-f]{64}):([1-9][0-9]{0,7}):[A-Za-z0-9_-]{1,40}",request["model_version"])
    if not identity or request["dimension"]!="3d" or request["reference"] is not None:
        raise ValueError("Invalid local GLB cache identity")
    digest,byte_count=identity.groups()
    fp={"schema_version":1,"bytes":int(byte_count),"sha256":digest}
    if fp!=assets.get("character.glb"):raise ValueError("Cached local asset fingerprint mismatch")


def _read_character_asset(root, key, max_asset_bytes, *, expected_request=None, hit=True,verify_skin_weights=False,verify_morph_payload=False,required_view_size=None,require_distinct_views=False,require_distinct_view_pixels=False,min_view_opacity_milli=None,min_outfit_color_milli=None):
    """Read a verified artifact bundle by canonical identity."""
    if not isinstance(key,str) or not re.fullmatch(r"[0-9a-f]{64}",key):
        raise ValueError("Invalid character cache key")
    dest=Path(root)/key
    manifest_path=dest/"manifest.json"
    if dest.is_symlink() or not dest.is_dir() or manifest_path.is_symlink() or not manifest_path.is_file() or manifest_path.stat().st_size > 16384:
        raise ValueError("Invalid character cache manifest")
    manifest=json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(manifest,dict) or manifest.get("schema_version")!=1 or manifest.get("cache_key")!=key:
        raise ValueError("Invalid character cache identity")
    request=manifest.get("request")
    if not isinstance(request,dict) or request.get("schema_version")!=1 or request.get("type")!="kimho_character_request":
        raise ValueError("Invalid character request metadata")
    try:
        canonical=_request(request["character_id"],request["prompt"],request["seed"],model_id=request["model_id"],
                           model_version=request["model_version"],dimension=request["dimension"],views=request["views"],
                           outfit_color=request["outfit_color"],reference_fingerprint=request["reference"])
    except (KeyError,TypeError) as e:
        raise ValueError("Invalid character request metadata") from e
    if canonical!=request or stage_cache_key("character_assets","1",request)!=key or (expected_request is not None and request!=expected_request):
        raise ValueError("Invalid character cache identity")
    _validate_outfit_coverage(min_outfit_color_milli,request["outfit_color"],require_color=True)
    names=_expected(request)
    if not isinstance(manifest.get("assets"),dict) or set(manifest["assets"])!=set(names):
        raise ValueError("Invalid character cache asset list")
    _validate_local_glb_manifest(request,manifest["assets"])
    remaining=max_asset_bytes;capabilities=None;pixel_fingerprints={}
    for name in names:
        data=manifest["assets"][name]
        if not verify_stage_artifact(dest/name,data,max_bytes=remaining):
            raise ValueError("Invalid cached character artifact")
        remaining-=data["bytes"]
        # Legacy entries may predate the self-contained GLB policy. Recheck
        # only the bounded GLB metadata; PNGs retain fingerprint-only reuse.
        if name!="character.glb" and (require_distinct_view_pixels or min_view_opacity_milli is not None or min_outfit_color_milli is not None):
            inspected=_check_image(dest/name,["PNG"],pixel_fingerprint=require_distinct_view_pixels,min_opacity_milli=min_view_opacity_milli,outfit_color=request["outfit_color"],min_outfit_color_milli=min_outfit_color_milli)
            if require_distinct_view_pixels:
                size,pixel_digest=inspected;pixel_fingerprints[name]={"sha256":pixel_digest}
            else:size=inspected
            _require_view_size(size,required_view_size)
        elif name!="character.glb" and required_view_size is not None:
            # Previously validated PNG bytes are fingerprint-verified above;
            # only the header is needed for this extra layout policy.
            from PIL import Image
            with Image.open(dest/name,formats=["PNG"]) as image:
                _require_view_size(image.size,required_view_size)
        if name=="character.glb":
            capabilities=_check_format(dest/name,verify_skin_weights=verify_skin_weights,verify_morph_payload=verify_morph_payload)
            if "animation_timing" in capabilities:capabilities["animation_timing"]["asset_sha256"]=data["sha256"]
    _require_distinct_view_fingerprints(manifest["assets"],require_distinct_views)
    _require_distinct_view_fingerprints(pixel_fingerprints,require_distinct_view_pixels)
    result={"cache_key":key,"character_id":request["character_id"],"cache_hit":hit,
            "manifest":manifest,"assets":{name:dest/name for name in names}}
    if capabilities is not None:result["glb_capabilities"]=capabilities
    return result


@contextmanager
def _generation_lease(store,owner,key,ttl):
    """Optional shared-local SQLite lease: collisions fail fast for retry."""
    if store is None:
        yield None
        return
    from .work_lease import LeaseHeartbeat,LeaseLost
    lease=store.acquire("character-assets:"+key,owner,ttl)
    try:
        with LeaseHeartbeat(store,lease,ttl) as heartbeat:
            yield heartbeat
    finally:
        try:store.release(lease)
        except LeaseLost:pass


def _validate_skin_selection(rows,require_skin_weights):
    if rows is None:return
    if not require_skin_weights or not isinstance(rows,list) or not 1<=len(rows)<=4096 or any(not isinstance(r,dict) or set(r)!={"skin_index","mesh_node_ids"} or type(r["skin_index"]) is not int or not 0<=r["skin_index"]<=1000000 or not isinstance(r["mesh_node_ids"],(list,tuple)) or not 1<=len(r["mesh_node_ids"])<=4096 or any(type(i) is not int or not 0<=i<100000 for i in r["mesh_node_ids"]) or len(set(r["mesh_node_ids"]))!=len(r["mesh_node_ids"]) for r in rows) or len({r["skin_index"] for r in rows})!=len(rows):raise ValueError("Invalid required skin mesh selection")
    nodes=[i for r in rows for i in r["mesh_node_ids"]]
    if len(nodes)>16384 or len(set(nodes))!=len(nodes):raise ValueError("Invalid required skin mesh selection")

def _check_skin_selection(capabilities,rows):
    if rows is None:return
    available={r["skin_index"]:set(r["mesh_node_ids"]) for r in (capabilities or {}).get("verified_skin_mesh_nodes",[])}
    if any(not set(r["mesh_node_ids"])<=available.get(r["skin_index"],set()) for r in rows):raise ValueError("Character asset required skin meshes missing")

def materialize_character_assets(cache_root, character_id, prompt, seed, *,
                                 model_id=_CPU_MODEL, model_version="1",
                                 dimension="2d", views=_VIEWS, outfit_color=None,
                                 reference_path=None, expected_reference_fingerprint=None, required_morph_targets=None, generator=None,
                                 cache_only=False, max_asset_bytes=_MAX_ASSET_BYTES,
                                 lease_store=None, lease_owner=None, lease_ttl=60.,require_rig_metadata=False,require_skin_weights=False,required_skin_mesh_nodes=None,required_view_size=None,require_distinct_views=False,require_distinct_view_pixels=False,min_view_opacity_milli=None,min_outfit_color_milli=None):
    """Return verified assets keyed by exact request and model version.

    Generator signature: (request_dict, private_output_dir, local_reference).
    It must write the requested PNG views and optional GLB file. The reference
    fingerprint contributes to the key; source changes during generation abort
    publication. For cache_only resume, an exact expected reference fingerprint
    can be provided without the original reference file; generation still
    requires the source. The trusted cache root is shared by PC/mobile jobs.
    When workers share the same local LeaseStore and cache root, lease_store
    and lease_owner prevent duplicate active generation. LeaseBusy is retryable;
    cache hits do not acquire a lease. Not a distributed PC/mobile lock.
    """
    required_view_size=_validate_view_size(required_view_size)
    _validate_view_opacity(min_view_opacity_milli)
    _validate_outfit_coverage(min_outfit_color_milli)
    _require_distinct_view_fingerprints({},require_distinct_views)
    _require_distinct_view_fingerprints({},require_distinct_view_pixels)
    _validate_skin_selection(required_skin_mesh_nodes,require_skin_weights)
    if required_morph_targets is not None and (dimension!="3d" or not isinstance(required_morph_targets,(tuple,list)) or not 1<=len(required_morph_targets)<=32 or any(not isinstance(n,str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,128}",n) for n in required_morph_targets) or len(set(required_morph_targets))!=len(required_morph_targets)):
        raise ValueError("Invalid required morph target policy")
    if type(cache_only) is not bool or type(max_asset_bytes) is not int or not 1 <= max_asset_bytes <= _MAX_ASSET_BYTES:
        raise ValueError("Invalid character cache budget")
    if type(require_skin_weights) is not bool or (require_skin_weights and not require_rig_metadata):raise ValueError("Skin weights require rig metadata policy")
    if type(require_rig_metadata) is not bool or (require_rig_metadata and dimension!="3d"):
        raise ValueError("Invalid required character rig policy")
    if lease_store is not None:
        from .work_lease import LeaseStore
        if (not isinstance(lease_store,LeaseStore) or not isinstance(lease_owner,str) or
                not 1<=len(lease_owner.strip())<=128 or type(lease_ttl) not in (int,float) or
                not isfinite(lease_ttl) or not 1<=lease_ttl<=3600):
            raise ValueError("Invalid character generation lease")
    elif lease_owner is not None or lease_ttl!=60.:
        raise ValueError("Character lease settings require a store")
    if model_id==_CPU_3D_MODEL:
        if (dimension!="3d" or generator is not None or reference_path is not None or expected_reference_fingerprint is not None):
            raise ValueError("CPU 3D procedural backend is text-only and uses its built-in generator")
        if required_morph_targets is not None and not set(required_morph_targets)<=set(_CPU_3D_MORPHS):
            raise ValueError("CPU 3D procedural backend has unsupported morph target")
        generator=ProceduralCharacter3DGenerator.from_model_version(model_version)
        _require_view_size(generator.resolution,required_view_size)
        model_version=generator.model_version
    reference = Path(reference_path) if reference_path is not None else None
    fp = fingerprint_stage_artifact(reference, max_bytes=16*1024*1024) if reference is not None else None
    if expected_reference_fingerprint is not None:
        if reference is None and cache_only:
            # Offline resume: the supplied identity selects an immutable cache
            # entry; _request validates it and read() verifies all cached assets.
            fp=expected_reference_fingerprint
        elif (not isinstance(expected_reference_fingerprint,dict) or fp is None or expected_reference_fingerprint!=fp or
            type(expected_reference_fingerprint.get("schema_version")) is not int or type(expected_reference_fingerprint.get("bytes")) is not int):
            raise ValueError("Character reference fingerprint mismatch")
    request = _request(character_id, prompt, seed, model_id=model_id, model_version=model_version,
                       dimension=dimension, views=views, outfit_color=outfit_color,
                       reference_fingerprint=fp)
    _validate_outfit_coverage(min_outfit_color_milli,request["outfit_color"],require_color=True)
    if model_id == _CPU_MODEL and (model_version != "1" or dimension != "2d" or fp is not None or generator is not None):
        raise ValueError("CPU preview supports text-seeded 2D only")
    names = _expected(request)
    key = stage_cache_key("character_assets", "1", request)
    root = Path(cache_root)
    dest = root / key

    def check_rig(capabilities):
        if require_rig_metadata and not (capabilities or {}).get("rig_metadata_present"):
            raise ValueError("Character asset rig metadata missing")
        if require_skin_weights and not (capabilities or {}).get("skin_weights_valid"):raise ValueError("Character skin weights invalid")
        _check_skin_selection(capabilities,required_skin_mesh_nodes)
        if required_morph_targets is not None and not set(required_morph_targets)<=set((capabilities or {}).get("morph_target_names",[])):
            raise ValueError("Character asset required morph targets missing")

    def read(hit):
        result=_read_character_asset(root,key,max_asset_bytes,expected_request=request,hit=hit,verify_skin_weights=require_skin_weights,verify_morph_payload=required_morph_targets is not None,required_view_size=required_view_size,require_distinct_views=require_distinct_views,require_distinct_view_pixels=require_distinct_view_pixels,min_view_opacity_milli=min_view_opacity_milli,min_outfit_color_milli=min_outfit_color_milli)
        check_rig(result.get("glb_capabilities"))
        return result

    if dest.exists() or dest.is_symlink():
        return read(True)
    if cache_only:
        raise FileNotFoundError("Verified character cache entry not found")
    with _generation_lease(lease_store,lease_owner,key,lease_ttl) as heartbeat:
        # Another worker may have published between initial lookup and claim.
        if dest.exists() or dest.is_symlink():
            return read(True)
        if generator is None:
            if model_id != _CPU_MODEL:
                raise ValueError("Requested character generation backend unavailable")
            generator = procedural_character_preview
        if not callable(generator):
            raise ValueError("Invalid character generation backend")
        if reference is not None:
            _check_image(reference, ["PNG", "JPEG", "WEBP"])
            if fingerprint_stage_artifact(reference, max_bytes=16*1024*1024) != fp:
                raise ValueError("Character reference changed before generation")
        root.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            staged = Path(tmp) / "entry"
            staged.mkdir()
            generator(deepcopy(request), staged, reference)
            if reference is not None and fingerprint_stage_artifact(reference, max_bytes=16*1024*1024) != fp:
                raise ValueError("Character reference changed during generation")
            if set(p.name for p in staged.iterdir()) != set(names):
                raise ValueError("Character generator returned unexpected asset set")
            fingerprints = {};capabilities=None;pixel_fingerprints={}
            remaining = max_asset_bytes
            for name in names:
                path = staged / name
                data = fingerprint_stage_artifact(path, max_bytes=remaining)
                inspected=_check_format(path,verify_skin_weights=require_skin_weights,verify_morph_payload=required_morph_targets is not None,pixel_fingerprint=require_distinct_view_pixels,min_opacity_milli=min_view_opacity_milli,outfit_color=request["outfit_color"],min_outfit_color_milli=min_outfit_color_milli)
                if name=="character.glb":capabilities=inspected
                elif require_distinct_view_pixels:
                    size,pixel_digest=inspected
                    _require_view_size(size,required_view_size)
                    pixel_fingerprints[name]={"sha256":pixel_digest}
                else:_require_view_size(inspected,required_view_size)
                if not verify_stage_artifact(path, data, max_bytes=remaining):
                    raise ValueError("Character asset changed during validation")
                if name=="character.glb" and "animation_timing" in capabilities:capabilities["animation_timing"]["asset_sha256"]=data["sha256"]
                fingerprints[name] = data
                remaining -= data["bytes"]
            _require_distinct_view_fingerprints(fingerprints,require_distinct_views)
            _require_distinct_view_fingerprints(pixel_fingerprints,require_distinct_view_pixels)
            check_rig(capabilities)
            _validate_local_glb_manifest(request,fingerprints)
            manifest = {"schema_version": 1, "cache_key": key, "request": request, "assets": fingerprints}
            (staged / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
            if heartbeat is not None:
                heartbeat.check()
                # Reconfirm active lease immediately before the immutable publish.
                # The directory rename remains the no-overwrite publication guard.
                lease_store.renew(heartbeat.lease,lease_ttl)
            try:
                os.rename(staged, dest)
            except OSError:
                if dest.exists() or dest.is_symlink():
                    return read(True)
                raise
        result={"cache_key": key, "character_id": character_id, "cache_hit": False,
                "manifest": manifest, "assets": {name: dest/name for name in names}}
        if capabilities is not None:result["glb_capabilities"]=capabilities
        return result


def materialize_local_glb_character(cache_root,character_id,prompt,seed,*,asset_path=None,expected_asset_fingerprint=None,view_profile="v1",render_view=None,views=_VIEWS,cache_only=False,max_asset_bytes=_MAX_ASSET_BYTES,**validation):
    """Adapt an owned/authorized local GLB into the existing character cache.

    render_view(asset, view, png, sha256) is a trusted versioned render adapter.
    The source digest and view_profile bind immutable identity; change the
    profile when render settings change. Cache-only resume needs no renderer
    or source file, but requires the exact previously recorded fingerprint.
    A disappeared source path may be retained on explicit cache-only resume.
    This is asset integration, not text-to-mesh inference.
    """
    if type(cache_only) is not bool or type(max_asset_bytes) is not int or not 1<=max_asset_bytes<=_MAX_ASSET_BYTES:raise ValueError("Invalid local asset budget")
    if not isinstance(view_profile,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,40}",view_profile):raise ValueError("Invalid view profile")
    if set(validation)-{"outfit_color","lease_store","lease_owner","lease_ttl","require_rig_metadata","require_skin_weights","required_skin_mesh_nodes","required_morph_targets","required_view_size","require_distinct_views","require_distinct_view_pixels","min_view_opacity_milli","min_outfit_color_milli"}:raise ValueError("Invalid local asset policy")
    source=Path(asset_path) if asset_path is not None else None
    fp=expected_asset_fingerprint
    if source is not None:
        if source.suffix.lower()!=".glb":raise ValueError("Local character must be GLB")
        try:actual=fingerprint_stage_artifact(source,max_bytes=max_asset_bytes)
        except FileNotFoundError:
            # A stale device-local path is harmless only on explicit cache-only
            # resume with an exact saved identity. Never suppress a mismatched,
            # malformed or unreadable existing source.
            if not cache_only or fp is None:raise
            source=None
        else:
            if fp is not None and fp!=actual:raise ValueError("Local asset fingerprint mismatch")
            if fp is None:fp=actual
    elif not cache_only:raise ValueError("Local asset required for generation")
    if (not isinstance(fp,dict) or set(fp)!={"schema_version","bytes","sha256"} or type(fp["schema_version"]) is not int or fp["schema_version"]!=1 or type(fp["bytes"]) is not int or not 1<=fp["bytes"]<=max_asset_bytes or not isinstance(fp["sha256"],str) or not re.fullmatch(r"[0-9a-f]{64}",fp["sha256"])):raise ValueError("Invalid local asset fingerprint")
    fp=dict(fp)
    def generate(request,root,reference):
        if not callable(render_view):raise ValueError("Local character render adapter unavailable")
        staged=root/"character.glb"
        snapshot_verified_stage_artifact(source,fp,staged,max_bytes=max_asset_bytes)
        _check_format(staged)
        for view in request["views"]:
            render_view(staged,view,root/(view+".png"),fp["sha256"])
        if not verify_stage_artifact(staged,fp,max_bytes=max_asset_bytes):raise ValueError("Local character snapshot changed during rendering")
    result=materialize_character_assets(cache_root,character_id,prompt,seed,model_id="kimho-local-glb",model_version="1:"+fp["sha256"]+":"+str(fp["bytes"])+":"+view_profile,dimension="3d",views=views,generator=generate,cache_only=cache_only,max_asset_bytes=max_asset_bytes,**validation)
    if result["manifest"]["assets"]["character.glb"]!=fp:raise ValueError("Cached local asset fingerprint mismatch")
    return result


def _validate_scene_asset_policy(max_total_asset_bytes,required_dimension,require_rig_metadata,require_skin_weights=False):
    if type(require_skin_weights) is not bool or (require_skin_weights and not require_rig_metadata):raise ValueError("Skin weights require rig metadata policy")
    if type(max_total_asset_bytes) is not int or not 1<=max_total_asset_bytes<=_MAX_ASSET_BYTES:
        raise ValueError("Invalid character scene byte budget")
    if type(require_rig_metadata) is not bool or (require_rig_metadata and required_dimension=="2d"):
        raise ValueError("Invalid required character rig policy")
    if required_dimension not in (None,"2d","3d"):
        raise ValueError("Invalid required character dimension")


def _scene_character_rows(scene_contract,bindings):
    if (not isinstance(scene_contract,dict) or scene_contract.get("schema_version")!=1 or
            scene_contract.get("type")!="kimho_scene_contract" or not isinstance(bindings,dict)):
        raise ValueError("Invalid character scene contract")
    chars=scene_contract.get("characters");scenes=scene_contract.get("scenes")
    if not isinstance(chars,list) or len(chars)>128 or not isinstance(scenes,list) or not 1<=len(scenes)<=512:
        raise ValueError("Invalid character scene contract bounds")
    declared=set()
    for char in chars:
        cid=char.get("id") if isinstance(char,dict) else None
        if not isinstance(cid,str) or not _ID.fullmatch(cid) or cid in declared:
            raise ValueError("Invalid or duplicate declared character")
        declared.add(cid)
    used=set();scene_ids=set();rows=[]
    for scene in scenes:
        sid=scene.get("id") if isinstance(scene,dict) else None
        cast=scene.get("character_ids") if isinstance(scene,dict) else None
        if (not isinstance(sid,str) or not _ID.fullmatch(sid) or sid in scene_ids or
                not isinstance(cast,list) or len(cast)>len(declared) or
                any(not isinstance(cid,str) or cid not in declared for cid in cast) or len(set(cast))!=len(cast)):
            raise ValueError("Invalid scene cast or identity")
        scene_ids.add(sid);used.update(cast);rows.append({"scene_id":sid,"character_ids":list(cast)})
    if set(bindings)!=used:
        raise ValueError("Missing or unexpected character binding")
    return used,rows


def _validate_scene_skin_selections(used,policy,require_skin_weights):
    if policy is None:return {}
    if not isinstance(policy,dict) or not policy or not set(policy)<=used or any(rows is None for rows in policy.values()):raise ValueError("Invalid scene skin mesh selections")
    for rows in policy.values():_validate_skin_selection(rows,require_skin_weights)
    return policy

def _build_scene_character_plan(used,rows,load_bundle,*,max_total_asset_bytes,required_dimension,require_rig_metadata,require_skin_weights=False,skin_selections=None):
    assets={};remaining=max_total_asset_bytes;cache_hits=0
    for cid in sorted(used):
        bundle=load_bundle(cid,remaining)
        cache_hits+=bool(bundle["cache_hit"])
        if bundle["character_id"]!=cid:
            raise ValueError("Character asset ID mismatch")
        manifest=bundle["manifest"]
        if required_dimension is not None and manifest["request"]["dimension"]!=required_dimension:
            raise ValueError("Character asset dimension mismatch")
        capability=bundle.get("glb_capabilities",{})
        if require_rig_metadata and not capability.get("rig_metadata_present"):
            raise ValueError("Character asset rig metadata missing")
        if require_skin_weights and not capability.get("skin_weights_valid"):raise ValueError("Character skin weights invalid")
        selection=(skin_selections or {}).get(cid);_check_skin_selection(capability,selection)
        files=manifest["assets"]
        remaining-=sum(data["bytes"] for data in files.values())
        assets[cid]={"cache_key":bundle["cache_key"],"dimension":manifest["request"]["dimension"],"assets":files}
        if require_rig_metadata or capability.get("morph_target_names"):assets[cid]["glb_capabilities"]=capability
        if selection is not None:assets[cid]["selected_skin_mesh_nodes"]=[{"skin_index":r["skin_index"],"mesh_node_ids":list(r["mesh_node_ids"])} for r in selection]
    result={"schema_version":1,"type":"kimho_scene_character_assets","characters":assets,
            "scenes":rows,"verified_characters":len(assets),"asset_bytes":max_total_asset_bytes-remaining}
    if required_dimension is not None:result["required_dimension"]=required_dimension
    if require_rig_metadata:result["require_rig_metadata"]=True
    if require_skin_weights:result["require_skin_weights"]=True
    return result,cache_hits



def bind_scene_character_assets(cache_root,scene_contract,bindings,*,max_total_asset_bytes=_MAX_ASSET_BYTES,required_dimension=None,require_rig_metadata=False,require_skin_weights=False,required_skin_mesh_nodes=None,required_view_size=None,require_distinct_views=False,require_distinct_view_pixels=False,min_view_opacity_milli=None,min_outfit_color_milli=None):
    """Resolve a storyboard's cast into a JSON-ready, verified asset plan."""
    required_view_size=_validate_view_size(required_view_size)
    _validate_view_opacity(min_view_opacity_milli)
    _validate_outfit_coverage(min_outfit_color_milli)
    _require_distinct_view_fingerprints({},require_distinct_views)
    _require_distinct_view_fingerprints({},require_distinct_view_pixels)
    _validate_scene_asset_policy(max_total_asset_bytes,required_dimension,require_rig_metadata,require_skin_weights)
    used,rows=_scene_character_rows(scene_contract,bindings)
    selections=_validate_scene_skin_selections(used,required_skin_mesh_nodes,require_skin_weights)
    result,_=_build_scene_character_plan(used,rows,lambda cid,budget:_read_character_asset(cache_root,bindings[cid],budget,verify_skin_weights=require_skin_weights,required_view_size=required_view_size,require_distinct_views=require_distinct_views,require_distinct_view_pixels=require_distinct_view_pixels,min_view_opacity_milli=min_view_opacity_milli,min_outfit_color_milli=min_outfit_color_milli),
        max_total_asset_bytes=max_total_asset_bytes,required_dimension=required_dimension,require_rig_metadata=require_rig_metadata,require_skin_weights=require_skin_weights,skin_selections=selections)
    if required_view_size is not None:result["required_view_size"]=list(required_view_size)
    if require_distinct_views:result["require_distinct_views"]=True
    if require_distinct_view_pixels:result["require_distinct_view_pixels"]=True
    if min_view_opacity_milli is not None:result["min_view_opacity_milli"]=min_view_opacity_milli
    if min_outfit_color_milli is not None:result["min_outfit_color_milli"]=min_outfit_color_milli
    return result


def materialize_scene_character_assets(cache_root,scene_contract,requests,*,generators=None,cache_only=False,local_render_view=None,
        max_total_asset_bytes=_MAX_ASSET_BYTES,required_dimension=None,require_rig_metadata=False,require_skin_weights=False,
        lease_store=None,lease_owner=None,required_skin_mesh_nodes=None,required_view_size=None,require_distinct_views=False,require_distinct_view_pixels=False,min_view_opacity_milli=None,min_outfit_color_milli=None):
    """Generate or reuse one bundle per unique used character and return a portable scene plan.

    requests maps declared IDs to prompt/seed and optional model settings.
    generators maps model IDs to caller-supplied local, licensed adapters.
    Explicit kimho-procedural-3d requests use the built-in CPU text-only
    backend; logical version 1 canonicalizes to its exact preview profile.
    Local GLBs use model kimho-local-glb with a version-1 local_glb request
    (fingerprint, view_profile, optional asset_path) and local_render_view.
    Cache-only requests can omit the source path; the original identity stays.
    Already verified bundles are consumed once, not re-read by the binder.
    Valid immutable entries survive a later character failure for safe retry.
    Optional required_view_size enforces identical authored PNG view dimensions
    without modifying the cache key or generating missing views. Optional
    require_distinct_views checks exact PNG files; require_distinct_view_pixels
    checks canonical decoded RGBA pixels (additional decode on strict cache hits).
    Optional min_view_opacity_milli bounds alpha-weighted canvas coverage;
    it validates rather than changes the generator/cache identity. Optional
    min_outfit_color_milli checks alpha-weighted image area matching the
    authored RGB outfit color (per-channel tolerance 24); it is not semantic
    clothing segmentation or a perceptual multi-view identity guarantee.
    """
    required_view_size=_validate_view_size(required_view_size)
    _validate_view_opacity(min_view_opacity_milli)
    _validate_outfit_coverage(min_outfit_color_milli)
    _require_distinct_view_fingerprints({},require_distinct_views)
    _require_distinct_view_fingerprints({},require_distinct_view_pixels)
    _validate_scene_asset_policy(max_total_asset_bytes,required_dimension,require_rig_metadata,require_skin_weights)
    used,rows=_scene_character_rows(scene_contract,requests)
    selections=_validate_scene_skin_selections(used,required_skin_mesh_nodes,require_skin_weights)
    if type(cache_only) is not bool or (generators is not None and (not isinstance(generators,dict) or
            any(not isinstance(k,str) or not callable(v) for k,v in generators.items()))):
        raise ValueError("Invalid scene generation settings")
    generators=generators or {}
    if local_render_view is not None and not callable(local_render_view):raise ValueError("Invalid local render adapter")
    optional={"model_id","model_version","dimension","views","outfit_color","reference_path","expected_reference_fingerprint","required_morph_targets","local_glb"}
    for cid in used:
        r=requests[cid]
        if not isinstance(r,dict) or not {"prompt","seed"}<=r.keys() or r.keys()-({"prompt","seed"}|optional):
            raise ValueError("Invalid scene character request")
        _validate_outfit_coverage(min_outfit_color_milli,r.get("outfit_color"),require_color=True)
        model=r.get("model_id",_CPU_MODEL);dimension=r.get("dimension","2d")
        _request(cid,r["prompt"],r["seed"],model_id=model,model_version=r.get("model_version","1"),
                 dimension=dimension,views=r.get("views",_VIEWS),outfit_color=r.get("outfit_color"),reference_fingerprint=r.get("expected_reference_fingerprint"))
        if r.get("expected_reference_fingerprint") is not None and r.get("reference_path") is None and not cache_only:raise ValueError("Reference fingerprint requires local path unless cache-only")
        local=r.get("local_glb")
        if model=="kimho-local-glb":
            if (dimension!="3d" or r.get("model_version","1")!="1" or model in generators or r.get("reference_path") is not None or r.get("expected_reference_fingerprint") is not None or not isinstance(local,dict) or not {"fingerprint","view_profile"}<=local.keys() or local.keys()-{"fingerprint","view_profile","asset_path"}):raise ValueError("Invalid local GLB scene request")
            fp=local["fingerprint"];profile=local["view_profile"];path=local.get("asset_path")
            if (not isinstance(fp,dict) or set(fp)!={"schema_version","bytes","sha256"} or type(fp["schema_version"]) is not int or fp["schema_version"]!=1 or type(fp["bytes"]) is not int or not 1<=fp["bytes"]<=max_total_asset_bytes or not isinstance(fp["sha256"],str) or not re.fullmatch(r"[0-9a-f]{64}",fp["sha256"]) or not isinstance(profile,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,40}",profile)):raise ValueError("Invalid local GLB scene identity")
            if (path is None and not cache_only) or (path is not None and (not isinstance(path,str) or not 1<=len(path)<=4096 or "\0" in path or Path(path).suffix.lower()!=".glb")):raise ValueError("Invalid local GLB scene path")
        elif "local_glb" in r:raise ValueError("Local GLB scene request requires local backend")
        targets=r.get("required_morph_targets")
        if targets is not None and (dimension!="3d" or not isinstance(targets,(tuple,list)) or not 1<=len(targets)<=32 or any(not isinstance(n,str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,128}",n) for n in targets) or len(set(targets))!=len(targets)):
            raise ValueError("Invalid required morph target policy")
        if (required_dimension is not None and dimension!=required_dimension) or (require_rig_metadata and dimension!="3d"):
            raise ValueError("Character asset dimension mismatch")
        if model==_CPU_MODEL and (dimension!="2d" or r.get("reference_path") is not None or r.get("expected_reference_fingerprint") is not None or
                                  r.get("model_version","1")!="1" or model in generators):
            raise ValueError("CPU preview supports text-seeded 2D only")
        if model==_CPU_3D_MODEL:
            if dimension!="3d" or model in generators or r.get("reference_path") is not None or r.get("expected_reference_fingerprint") is not None:
                raise ValueError("CPU 3D procedural backend is text-only and uses its built-in generator")
            profile=ProceduralCharacter3DGenerator.from_model_version(r.get("model_version","1"))
            _require_view_size(profile.resolution,required_view_size)
            if targets is not None and not set(targets)<=set(_CPU_3D_MORPHS):raise ValueError("CPU 3D procedural backend has unsupported morph target")
    def load(cid,budget):
        r=requests[cid];model=r.get("model_id",_CPU_MODEL)
        policy=dict(cache_only=cache_only,max_asset_bytes=budget,lease_store=lease_store,lease_owner=lease_owner,require_rig_metadata=require_rig_metadata,require_skin_weights=require_skin_weights,required_skin_mesh_nodes=selections.get(cid),required_view_size=required_view_size,require_distinct_views=require_distinct_views,require_distinct_view_pixels=require_distinct_view_pixels,min_view_opacity_milli=min_view_opacity_milli,min_outfit_color_milli=min_outfit_color_milli)
        if model=="kimho-local-glb":
            local=r["local_glb"]
            return materialize_local_glb_character(cache_root,cid,r["prompt"],r["seed"],asset_path=local.get("asset_path"),expected_asset_fingerprint=local["fingerprint"],view_profile=local["view_profile"],render_view=local_render_view,views=r.get("views",_VIEWS),outfit_color=r.get("outfit_color"),required_morph_targets=r.get("required_morph_targets"),**policy)
        return materialize_character_assets(cache_root,cid,**r,generator=generators.get(model),**policy)
    plan,hits=_build_scene_character_plan(used,rows,load,max_total_asset_bytes=max_total_asset_bytes,
        required_dimension=required_dimension,require_rig_metadata=require_rig_metadata,require_skin_weights=require_skin_weights,skin_selections=selections)
    if required_view_size is not None:plan["required_view_size"]=list(required_view_size)
    if require_distinct_views:plan["require_distinct_views"]=True
    if require_distinct_view_pixels:plan["require_distinct_view_pixels"]=True
    if min_view_opacity_milli is not None:plan["min_view_opacity_milli"]=min_view_opacity_milli
    if min_outfit_color_milli is not None:plan["min_outfit_color_milli"]=min_outfit_color_milli
    plan.update(generated_characters=len(used)-hits,cache_hits=hits)
    return plan
