"""Set the stock revive texture in the live row Blueprint export."""
import re

from observer_combat_graph import EXPORTS, ExportedOutput, retain
from observer_icon_graph import VISIBILITY
from observer_transport_graph import Graph, script_class

REVIVE_ICON = "/Game/UI/Widgets/HUD/Scoreboard/ScoreboardTextures/ScoreboardRevive.ScoreboardRevive"


def setter(graph, label, x, y, owner, member, target, source):
    n = graph.function(label,x,y,owner,member)
    n["self"].hidden=False
    target.connect(n["self"])
    source.connect(n["execute"])
    return n


def render():
    base = EXPORTS / "WBP_ObserverFeedRow.EventGraph.txt"
    source = base.read_text(encoding="utf-8-sig")
    nodes = {re.search(r' Name="([^"]+)"', node)[1]: node
             for node in re.findall(r'^Begin Object.*?^End Object', source, re.M | re.S)}
    old_branch = {"ReviveToText", "ReviveLabel", "HideReviveImage", "ShowReviveLabel",
                  "SetReviveBrush", "ShowReviveImage", "HideReviveFallback"}
    nodes = retain(nodes, [name for name in nodes if name.partition("_SWG_")[2] not in old_branch])
    branch = next(name for name in nodes if name.endswith("_SWG_ReviveOrWeapon"))
    label = next(name for name in nodes if 'VariableReference=(MemberName="UnknownWeaponLabel"' in nodes[name])
    image = next(name for name in nodes if 'VariableReference=(MemberName="WeaponImage"' in nodes[name])
    graph = Graph()
    text_target = ExportedOutput(nodes, label, "UnknownWeaponLabel")
    image_target = ExportedOutput(nodes, image, "WeaponImage")
    widget = script_class("UMG", "Widget")
    brush = setter(graph, "SetReviveBrush", 730, 1570, script_class("UMG", "Image"),
                   "SetBrushFromTexture", image_target, ExportedOutput(nodes, branch, "then"))
    brush.pin("Texture", "object", obj=script_class("Engine", "Texture2D"), default_object=REVIVE_ICON)
    brush.pin("bMatchSize", "bool", default="true")
    show = setter(graph, "ShowReviveImage", 990, 1570, widget, "SetVisibility", image_target, brush["then"])
    show.pin("InVisibility", "byte", obj=VISIBILITY, default="HitTestInvisible")
    hide = setter(graph, "HideReviveFallback", 1230, 1570, widget, "SetVisibility", text_target, show["then"])
    hide.pin("InVisibility", "byte", obj=VISIBILITY, default="Collapsed")
    path = EXPORTS / "WBP_ObserverFeedRow.Revive.import.txt"
    path.write_text("\n".join(nodes.values()) + "\n" + graph.render(), encoding="utf-8")
    print(path)


if __name__=="__main__":
    render()
