"""Read-only introspection of Squad admin camera APIs (development evidence helper)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "Automation" / "DevelopmentCenter"))
from bridge import DEFAULT, remote  # noqa: E402

CODE = r'''import unreal as u, json
out={}
for name in ("SQCheatManager","SQCheatManagerBase","SquadCheatManager"):
    c=getattr(u,name,None)
    if c is None:
        out[name]="missing"; continue
    names=sorted(n for n in dir(c) if not n.startswith("_"))
    out[name]=[n for n in names if any(k in n.lower() for k in ("admin","cam","observer","permission","auth","spectat"))]
out["is_admin_doc"]=getattr(u.SQPlayerController.is_admin,"__doc__",None)
out["ps_is_admin_doc"]=getattr(u.SQPlayerState.is_admin,"__doc__",None)
print("SWG_DC_JSON:"+json.dumps(out))
'''

data = remote(DEFAULT, CODE)
print(json.dumps(data, indent=2, ensure_ascii=False))
