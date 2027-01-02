"""Compose independent line edits with no filesystem access."""
import difflib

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
                # An insertion at either edge survives a neighboring replacement.
                if max(a,i)<min(b,j) or a==b==i==j or a<i<b or i<a<j:return None
            changes.append(change)
    for a,b,repl in sorted(changes,reverse=True):source[a:b]=repl
    return "".join(source)

def named_options(current,old,new):
    """Reapply a single changed keyword by name across reordered/extended calls."""
    import ast
    def collect(src):
        tree=ast.parse(src)
        result={}
        for n in ast.walk(tree):
            if not isinstance(n,ast.Call) or not n.keywords or n.lineno!=n.end_lineno:continue
            if not isinstance(n.func,(ast.Name,ast.Attribute)):continue
            if any(not a.arg for a in n.keywords):continue
            key=(ast.dump(n.func),tuple(ast.dump(a) for a in n.args))
            result[key]=None if key in result else {a.arg:a.value for a in n.keywords}
        return result
    def substitute(src,node,value):
        data=src.encode().splitlines(True)
        i=node.lineno-1
        data[i]=data[i][:node.col_offset]+value.encode()+data[i][node.end_col_offset:]
        return b"".join(data).decode()
    try:
        before,draft,live=map(collect,(old,new,current))
        for k,args in before.items():
            if not args or not draft.get(k) or not live.get(k):continue
            for name,a in args.items():
                b=draft[k].get(name);c=live[k].get(name)
                if not all(isinstance(n,ast.Constant) for n in (a,b,c)):continue
                if type(a.value)!=type(b.value) or ast.dump(a)==ast.dump(b):continue
                if ast.dump(c) not in (ast.dump(a),ast.dump(b)):continue
                text=ast.get_source_segment(new,b)
                if substitute(old,a,text)!=new:continue
                if ast.dump(b)==ast.dump(c):return current
                result=substitute(current,c,text)
                compile(result,"<merged>","exec")
                return result
    except (SyntaxError,ValueError,RecursionError):pass
    return None
