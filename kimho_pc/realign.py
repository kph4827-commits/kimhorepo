"""Rebind an approved edit to the current project without importing remote code."""
import ast
import re
from pathlib import Path
from kimho_pc import align
from kimho_pc.devtools import git, ALLOWED_FILES, MAX_SOURCE

PATH=re.compile(r"(?:kimho_pc|kimho_android|video_engine|examples|scripts|tests)/(?:[A-Za-z_]\w*/)*[A-Za-z_]\w*\.py",re.ASCII)
FN=(ast.FunctionDef,ast.AsyncFunctionDef)

def files(root):
    return {p for p in git(root,"ls-files","-z","--","*.py",raw=True).split("\0") if PATH.fullmatch(p)}

def read(root,rel):
    path=Path(root)/rel
    if (not PATH.fullmatch(rel) or not path.is_file() or path.is_symlink()
            or path.resolve()!=Path(root).resolve()/rel or path.stat().st_size>MAX_SOURCE):
        raise ValueError(rel+" · 안전하게 읽을 수 없는 경로")
    return path.read_bytes().decode("utf8").replace("\r\n","\n")

def contract(node):
    # Only the function name may differ. Ignore cosmetic formatting.
    import copy
    clone=copy.deepcopy(node)
    clone.name="_";clone.body=[ast.Pass()]
    return ast.dump(clone)

def body(node):
    return [ast.dump(s) for s in node.body]

def relocate(root,rel,old,new,paths,base):
    from kimho_pc.team import changed_function,function_map,Conflict
    live=read(root,rel) if rel in paths else None
    if live==old or live==new:return rel,old,new,live,None
    try:key,original,proposal=changed_function(old,new)
    except (ValueError,SyntaxError):
        if live is None:raise Conflict("원래 파일이 사라져 수정 대상을 찾을 수 없습니다.")
        return rel,old,new,live,None
    if live is not None and key in function_map(live):
        if not function_map(live)[key]:raise Conflict("같은 이름의 함수가 여러 개입니다.")
        return rel,old,new,live,None
    if live and ("__getattr__" in function_map(live) or key in align.imports(ast.parse(live)).values()):raise Conflict("원래 함수가 재노출되었습니다. 가져오기 확인 필요")
    if "." in key or original.decorator_list:raise Conflict("이동한 메서드·데코레이터 확인 필요")
    matches=[]
    old_names=set(function_map(old))
    for path in sorted(paths):
        # A move across modules requires an existing edit target or a Git rename.
        if path.split("/")[:-1]!=rel.split("/")[:-1]:continue
        if path not in ALLOWED_FILES and path not in paths.renames.get(rel,()):continue
        source=read(root,path)
        previous=old_names
        if path!=rel and path not in paths.renames.get(rel,()):
            from kimho_pc.devtools import git_blob
            try:previous=set(function_map(git_blob(root,base,path)))
            except (RuntimeError,SyntaxError):continue
        for name,node in function_map(source).items():
            if not node or "." in name or (name in previous and name!=key) or contract(node)!=contract(original):continue
            if path!=rel and path not in paths.renames.get(rel,()) and name in previous:continue
            if body(node) not in (body(original),body(proposal)):continue
            if name!=key and (len(original.body)==1 and isinstance(original.body[0],ast.Pass)):continue
            matches.append((path,source,node))
    if len(matches)!=1:raise Conflict(f"이동한 함수 {key} 후보 {len(matches)}개 · 원본 보존")
    dest,current,node=matches[0]
    if dest!=rel and node.name!=key and dest not in paths.renames.get(rel,()):
        raise Conflict("파일과 함수가 모두 바뀌어 Git 이동 이력 확인 필요")
    if any(isinstance(n,ast.Name) and n.id==key for n in ast.walk(proposal)) and node.name!=key:
        raise Conflict("재귀 호출 이름 검토 필요")
    mapping=(rel,key,dest,node.name)
    if body(node)==body(proposal):return dest,current,current,current,mapping
    # Preserve the live header, doc comments and surrounding module byte for byte.
    if any(n.lineno==n.body[0].lineno for n in (original,proposal,node)):
        raise Conflict("한 줄 함수 이동은 수동 검토가 필요합니다.")
    tail=current.splitlines(True)[node.end_lineno:]
    # Retain comments above the first statement in the approved body.
    def block(source,n):
        import tokenize,io
        depth=0
        for t in tokenize.generate_tokens(io.StringIO("".join(source.splitlines(True)[n.lineno-1:n.end_lineno])).readline):
            if t.string in ("(","[","{"):depth+=1
            elif t.string in (")","]","}"):depth-=1
            elif t.string==":" and depth==0:
                return source.splitlines(True)[n.lineno-1+t.end[0]:n.end_lineno]
        raise Conflict("함수 선언 확인 필요")
    from kimho_pc.team import combine
    oldblock=block(old,original);newblock=block(new,proposal);active=block(current,node)
    start=node.end_lineno-len(active)
    result="".join(current.splitlines(True)[:start])+combine("".join(active),"".join(oldblock),"".join(newblock))+"".join(tail)
    return dest,current,result,current,mapping

class Sources(set):
    def __init__(self,root):
        super().__init__(files(root))
        self.renames={}
    def track(self,root,rel,base):
        if rel in self or rel in self.renames:return
        try:diff=git(root,"diff","--name-status","-M50%","--diff-filter=R",base,"HEAD","--","*.py")
        except RuntimeError:return
        for line in diff.splitlines():
            fields=line.split("\t")
            if len(fields)==3 and fields[1]==rel and fields[2] in self:
                self.renames.setdefault(rel,set()).add(fields[2])

def module(path):
    return path[:-3].replace("/",".").removesuffix(".__init__")

def fix_imports(root,paths,moves):
    """Retain old local bindings at explicit imports. Reject ambiguous mixed imports."""
    if not moves:return set()
    mapping={(module(p),k):(module(d),n) for p,k,d,n in moves}
    modules={module(p):module(d) for p,k,d,n in moves if p not in paths and p!=d}
    changed=set()
    for rel in sorted(paths):
        source=read(root,rel)
        lines=source.encode().splitlines(True)
        edits=[]
        for n in ast.walk(ast.parse(source)):
            if isinstance(n,ast.Import):
                for alias in n.names:
                    if alias.name not in modules:continue
                    if not alias.asname:raise ValueError(rel+" · 이동한 모듈의 전체 경로 참조를 확인하세요.")
                    if any(a==alias.name and name!=new for (a,name),(_,new) in mapping.items()):
                        raise ValueError(rel+" · 이동한 모듈의 속성 참조를 확인하세요.")
                    edits.append((alias.lineno-1,alias.col_offset,alias.end_col_offset,
                                  (modules[alias.name]+" as "+alias.asname).encode()))
            if not isinstance(n,ast.ImportFrom):continue
            mod=align.relative_module(rel,n)
            if mod in modules:
                if n.lineno!=n.end_lineno or any(a.name=="*" for a in n.names):
                    raise ValueError(rel+" · 이동한 모듈의 복합 참조 확인 필요")
                imports=[]
                for a in n.names:
                    name=mapping.get((mod,a.name),(None,a.name))[1]
                    imports.append(name+(" as "+(a.asname or a.name) if a.asname or name!=a.name else ""))
                replacement="from "+modules[mod]+" import "+", ".join(imports)
                edits.append((n.lineno-1,n.col_offset,n.end_col_offset,replacement.encode()))
                continue
            for alias in n.names:
                target=mapping.get((mod,alias.name))
                if not target:continue
                dest,name=target
                if mod!=dest:
                    if len(n.names)!=1 or n.lineno!=n.end_lineno:
                        raise ValueError(rel+" · 여러 항목을 가져오는 모듈 이동 검토 필요")
                    replacement=f"from {dest} import {name}"
                    item=n
                else:
                    replacement=name
                    item=alias
                if alias.asname or name!=alias.name:replacement+=" as "+(alias.asname or alias.name)
                edits.append((item.lineno-1,item.col_offset,item.end_col_offset,replacement.encode()))
        if not edits:continue
        for i,a,b,value in sorted(edits,reverse=True):lines[i]=lines[i][:a]+value+lines[i][b:]
        data=b"".join(lines)
        compile(data,rel,"exec")
        (Path(root)/rel).write_bytes(data)
        git(root,"add","--",rel)
        changed.add(rel)
    return changed

def adapt_parameters(old,new,live):
    """Rebind a simple positional parameter rename only if the entire old body matches."""
    from kimho_pc.team import changed_function,function_map,bounds
    key,before,after=changed_function(old,new)
    active=function_map(live).get(key)
    if not active or contract(active)==contract(before):return None
    if active.decorator_list or active.body[0].lineno!=active.lineno+1:return None
    def names(n):
        a=n.args
        if n.decorator_list or a.kwonlyargs or a.vararg or a.kwarg or a.defaults or a.posonlyargs:return []
        return [v.arg for v in a.args]
    src=names(before);dst=names(active)
    if not src or len(src)!=len(dst) or type(before)!=type(active):return None
    mapping={a:b for a,b in zip(src,dst) if a!=b}
    if not mapping or set(mapping.values()) & set(src):return None
    def rewrite(source,node):
        if node.body[0].lineno!=node.lineno+1:return None
        lines=source.encode().splitlines(True)
        edits=[]
        for stmt in node.body:
            for n in ast.walk(stmt):
                if isinstance(n,(*FN,ast.Lambda,ast.ClassDef,ast.comprehension,ast.Global,ast.Nonlocal,ast.Import,ast.ImportFrom,ast.ExceptHandler,ast.Match)):return None
                if isinstance(n,ast.Name):
                    if n.id in mapping.values() or n.id in {"locals","eval","exec"}:return None
                    if n.id in mapping:edits.append((n.lineno-1,n.col_offset,n.end_col_offset,mapping[n.id].encode()))
        for i,a,b,v in sorted(edits,reverse=True):lines[i]=lines[i][:a]+v+lines[i][b:]
        current=live.splitlines(True)
        return "".join(current[:active.body[0].lineno-1])+b"".join(lines[node.lineno:node.end_lineno]).decode()+"".join(current[active.end_lineno:])
    base=rewrite(old,before);draft=rewrite(new,after)
    if not base or not draft or base!=live:return None
    return base,draft
