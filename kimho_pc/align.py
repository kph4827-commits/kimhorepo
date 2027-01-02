"""Helpers for reconciling approved patches against a complete source tree."""
import ast
import hashlib
import re

from kimho_pc.merge_text import disjoint

def recover_base(new,diff):
    """Reverse a legacy unified diff. Caller must regenerate and verify it byte for byte."""
    lines=new.splitlines(True);result=[];cursor=0;seen=False
    patch=diff.splitlines(True)
    i=2
    while i<len(patch):
        m=re.fullmatch(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@\n?",patch[i])
        if not m:raise ValueError("잘못된 패치 헤더")
        a,n,b,k=(int(v or 1) for v in m.groups())
        start=b-int(k!=0)
        if not cursor<=start<=len(lines):raise ValueError("패치 위치 오류")
        result+=lines[cursor:start];cursor=start;i+=1;seen=True
        if len(result)!=a-int(n!=0):raise ValueError("이전 소스 범위 불일치")
        removed=0
        while i<len(patch) and not patch[i].startswith("@@ "):
            tag,body=patch[i][0],patch[i][1:];i+=1
            if tag not in " +-":raise ValueError("패치 형식 불일치")
            if tag!="+":
                result.append(body);removed+=1
            if tag!="-":
                if cursor>=len(lines) or lines[cursor]!=body:raise ValueError("패치 내용 불일치")
                cursor+=1
        if cursor-start!=k or removed!=n:raise ValueError("패치 길이 오류")
    if not seen:raise ValueError("패치 정보 없음")
    return "".join(result+lines[cursor:])

def original(folder,row,new,lookup):
    try:
        base=lookup()
        # A second local change can share a Git revision but start from an
        # earlier pending edit. Only accept its exact recorded preimage.
        expected=row.get("original_sha256")
        if not expected or hashlib.sha256(base.encode()).hexdigest()==expected:return base
        raise RuntimeError("기준 커밋과 로컬 원본이 다릅니다.")
    except RuntimeError:
        saved=folder/"original.txt"
        if saved.is_file() and not saved.is_symlink() and saved.stat().st_size<=120000:
            data=saved.read_bytes()
            if hashlib.sha256(data).hexdigest()!=row.get("original_sha256"):
                raise ValueError("기준 소스 손상")
            return data.decode("utf-8")
        base=recover_base(new,row["diff"])
        if row.get("original_sha256") and hashlib.sha256(base.encode()).hexdigest()!=row["original_sha256"]:
            raise ValueError("복구한 원본이 저장 시점과 다릅니다.")
        return base

def relative_module(path,node):
    if not node.level:return node.module
    parts=path.split("/")[:-node.level]
    return ".".join(parts+([node.module] if node.module else []))

def imports(tree):
    names={}
    for stmt in tree.body:
        if isinstance(stmt,ast.ImportFrom) or isinstance(stmt,ast.Import):
            for item in stmt.names:
                if item.name=="*":continue
                if isinstance(stmt,ast.Import):
                    if "." in item.name and not item.asname:continue
                    key=("import",item.name)
                else:key=(stmt.level,stmt.module,item.name)
                names[key]=item.asname or item.name
    return names

def aliases(old,current,new):
    """Adapt new function references to imported names that changed upstream."""
    before,now=imports(ast.parse(old)),imports(ast.parse(current))
    mapping={name:now[key] for key,name in before.items() if key in now and name!=now[key] and name not in now.values()}
    if not mapping:return old,new
    def rewrite(text):
        tree=ast.parse(text)
        bound={n.id for n in ast.walk(tree) if isinstance(n,ast.Name) and not isinstance(n.ctx,ast.Load)}
        bound.update(n.arg for n in ast.walk(tree) if isinstance(n,ast.arg))
        lines=text.encode().splitlines(True)
        edits=[]
        for node in ast.walk(tree):
            if not isinstance(node,ast.Name) or node.id not in mapping:continue
            name=mapping[node.id]
            if name in bound or node.id in bound:continue
            edits.append((node.lineno-1,node.col_offset,node.end_col_offset,name.encode()))
        for line,start,end,value in sorted(edits,reverse=True):
            lines[line]=lines[line][:start]+value+lines[line][end:]
        return b"".join(lines).decode()
    return rewrite(old),rewrite(new)

def merge_expressions(current,old,new):
    """Compose independent literal changes in the same expression, preserving live formatting."""
    trees=[ast.parse(src) for src in (old,current,new)]
    edits=[]
    def same(x,y):
        return isinstance(x,ast.AST) and isinstance(y,ast.AST) and ast.dump(x)==ast.dump(y)
    def walk(base,live,draft):
        if same(base,draft) or same(live,draft):return
        if type(base)!=type(live) or type(base)!=type(draft):raise ValueError
        if isinstance(base,ast.JoinedStr):raise ValueError
        if isinstance(base,ast.Dict):
            # Resolve stable string keys even after upstream extension or reordering.
            def keyed(node):
                result={}
                for k,v in zip(node.keys,node.values):
                    if not isinstance(k,ast.Constant) or type(k.value)!=str or k.value in result:raise ValueError
                    result[k.value]=v
                return result
            start,remote,local=map(keyed,(base,live,draft))
            if list(start)!=list(local):raise ValueError
            for k,v in start.items():
                if same(v,local[k]):continue
                if k not in remote:raise ValueError
                walk(v,remote[k],local[k])
            return
        if isinstance(base,ast.Constant):
            if not same(base,live) or type(base.value)!=type(draft.value):raise ValueError
            if live.lineno!=live.end_lineno or draft.lineno!=draft.end_lineno:raise ValueError
            edits.append((live.lineno-1,live.col_offset,live.end_col_offset,ast.get_source_segment(new,draft).encode()))
        elif isinstance(base,ast.AST):
            for field in base._fields:walk(getattr(base,field),getattr(live,field),getattr(draft,field))
        elif isinstance(base,list):
            if len(base)!=len(live) or len(base)!=len(draft):raise ValueError
            for members in zip(base,live,draft):walk(*members)
        elif base!=draft or base!=live:raise ValueError
    try:walk(*trees)
    except ValueError:return None
    if not edits:return None
    # Do not discard a simultaneous local comment or formatting change.
    import io,tokenize
    def comments(text):
        return [(t.start[0],t.string) for t in tokenize.generate_tokens(io.StringIO(text).readline) if t.type==tokenize.COMMENT]
    if comments(old)!=comments(new):return None
    lines=current.encode().splitlines(True)
    for n,a,b,value in sorted(edits,reverse=True):
        lines[n]=lines[n][:a]+value+lines[n][b:]
    result=b"".join(lines).decode()
    compile(result,"<merged>","exec")
    return result
