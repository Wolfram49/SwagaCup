"""Read-only introspection: can Python edit UMG Blueprint graphs?"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "Automation" / "DevelopmentCenter"))
from bridge import DEFAULT, remote  # noqa: E402

CODE = r'''import unreal as u, json
out={}
for name in ("EdGraph","EdGraphNode","K2Node","K2Node_CallFunction","K2Node_Event","K2Node_IfThenElse","K2Node_VariableGet","K2Node_VariableSet","K2Node_CustomEvent","Blueprint","WidgetBlueprint"):
    c=getattr(u,name,None)
    out[name]= None if c is None else sorted(n for n in dir(c) if not n.startswith("_"))[:80]
a=u.get_editor_subsystem(u.EditorAssetSubsystem)
bp=a.load_asset("/SwagaCup/ObserverHUD/Widgets/WBP_ObserverScoreboard")
out["bp_type"]=str(type(bp))
props=[]
for p in ("UbergraphPages","FunctionGraphs","MacroGraphs","DelegateSignatureGraphs","WidgetTree","GeneratedClass"):
    try:
        props.append([p, str(bp.get_editor_property(p))[:120]])
    except Exception as e:
        props.append([p, "ERR:"+str(e)[:80]])
out["bp_props"]=props
try:
    pages=bp.get_editor_property("UbergraphPages")
    out["page0"]=str(pages[0])[:120] if pages else None
    if pages:
        out["page0_props"]=[n for n in dir(pages[0]) if not n.startswith("_")][:80]
        nodes=pages[0].get_editor_property("Nodes")
        out["node_count"]=len(nodes)
        out["node0"]=str(type(nodes[0]))
        out["node0_props"]=[n for n in dir(nodes[0]) if not n.startswith("_")][:100]
except Exception as e:
    out["pages_err"]=str(e)[:200]
print("SWG_DC_JSON:"+json.dumps(out))
'''

data = remote(DEFAULT, CODE)
print(json.dumps(data, indent=2, ensure_ascii=False))
