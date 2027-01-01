"""Helpers for reconciling approved patches against a complete source tree."""
import ast
import difflib
import hashlib
import re

def disjoint(current,old,new):
    """Handle adjacent independent edits that merge-file groups in a single hunk."""
    source=old.splitlines(True)
    changes=[]
    for text in (current,new):
        lines=text.splitlines(True)
        for op,i,j,k,l in difflib.SequenceMatcher(None,source,lines,autojunk=False).get_opcodes():
            if op=="equal":continue
            change=i,j,lines[k:l]
            if change in changes:continue
            for a,b,_ in changes:
                if max(a,i)<min(b,j) or a==i or a<i<b or i<a<j:return None
            changes.append(change)
    for a,b,repl in sorted(changes,reverse=True):source[a:b]=repl
    return "".join(source)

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
    try:return lookup()
    except RuntimeError:
        saved=folder/"original.txt"
        if saved.is_file() and not saved.is_symlink() and saved.stat().st_size<=120000:
            data=saved.read_bytes()
            if hashlib.sha256(data).hexdigest()!=row.get("original_sha256"):
                raise ValueError("기준 소스 손상")
            return data.decode("utf-8")
        return recover_base(new,row["diff"])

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
