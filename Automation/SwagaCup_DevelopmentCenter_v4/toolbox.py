"""Deterministic inspection tools, no agent tokens or asset edits. Exports may be stale."""
import argparse, json, re
from pathlib import Path
from bridge import DEFAULT
from core import digest

def exports(root, search='', limit=40):
    base=Path(root).resolve()/'Resources/BlueprintExports';rows=[]
    for p in sorted(base.glob('*.txt')):
        if p.is_symlink() or not p.is_file() or search.casefold() not in p.name.casefold():continue
        rows.append({'path':p.relative_to(Path(root).resolve()).as_posix(),'bytes':p.stat().st_size,'sha256':digest(p),'fragment':'.import.' in p.name or '.before.' in p.name or '.working.' in p.name})
        if len(rows)>=limit:break
    return rows

def graph_summary(root,name):
    base=Path(root).resolve()/'Resources/BlueprintExports';p=(base/name).resolve()
    if p.parent!=base.resolve() or p.suffix.lower()!='.txt' or not p.is_file():raise ValueError('Use an existing BlueprintExports filename')
    if p.stat().st_size>20*1024*1024:raise ValueError('Export too large')
    t=p.read_text(encoding='utf-8-sig',errors='replace')
    return {'file':name,'sha256':digest(p),'objects':len(re.findall(r'^\s*Begin Object\b',t,re.M)),'function_members':sorted(set(re.findall(r'MemberName="([^"\r\n]+)"',t)))[:200],'comment_count':len(re.findall(r'Class=[^\r\n]*EdGraphNode_Comment',t)),'linked_pin_fields':len(re.findall(r'LinkedTo=\(',t)),'note':'Text export inspection only; may be stale/partial, not proof of runtime or compilation.'}

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',default=DEFAULT);sub=p.add_subparsers(dest='cmd',required=True);e=sub.add_parser('exports');e.add_argument('--search',default='');g=sub.add_parser('graph');g.add_argument('filename');a=p.parse_args();print(json.dumps(exports(a.root,a.search) if a.cmd=='exports' else graph_summary(a.root,a.filename),ensure_ascii=True,indent=2))
if __name__=='__main__':main()
