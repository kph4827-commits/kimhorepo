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
                if max(a,i)<min(b,j) or a==i or a<i<b or i<a<j:return None
            changes.append(change)
    for a,b,repl in sorted(changes,reverse=True):source[a:b]=repl
    return "".join(source)
