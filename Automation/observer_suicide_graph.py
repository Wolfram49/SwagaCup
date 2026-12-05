"""Add explicit suicide rows and the native scoreboard skull to live exports."""
import re

from observer_combat_graph import (
    EXPORTS, MATH, OBJECT, SQUAD_CONTROLLER, ExportedOutput, Lane, build_entry,
    combat_lane, connect_export, on_true, serialized_pin, store,
)
from observer_icon_graph import VISIBILITY
from observer_revive_graph import setter
from observer_transport_graph import Graph, script_class

SKULL = "/Game/UI/Widgets/HUD/Scoreboard/ScoreboardTextures/ScoreboardDeaths.ScoreboardDeaths"
EVENT_TYPE = "EventType_5_20D1EAC94B998D37D3E613A5FEBD6175"
SUICIDE = 3


def live_graph(asset):
    text = (EXPORTS / f"{asset}.EventGraph.txt").read_text(encoding="utf-8-sig")
    return {re.search(r' Name="([^"]+)"', node)[1]: node
            for node in re.findall(r"^Begin Object.*?^End Object", text, re.M | re.S)}


def unlink(nodes, node, pin):
    line = serialized_pin(nodes[node], pin)
    nodes[node] = nodes[node].replace(line, re.sub(r"LinkedTo=\([^)]*\),", "", line))


def coordinates(node):
    return tuple(int(re.search(rf"NodePos{axis}=(-?\d+)", node)[1]) for axis in "XY")


def ruleset():
    asset = "BP_ObserverKillDeathRuleset"
    nodes = live_graph(asset)
    if any('MemberName="PlayerSuicide"' in n for n in nodes.values()):
        raise RuntimeError("The live Ruleset already handles PlayerSuicide")
    g = Graph()
    for member in ("PlayerWounded", "PlayerTeamWounded", "PlayerKilled", "PlayerTeamKilled"):
        event = f"K2Node_Event_Observer{member}"
        killer_guard = f"K2Node_IfThenElse_SWG_{member}HasKiller"
        receipt = f"K2Node_IfThenElse_SWG_{member}HasWeaponReceipt"
        x, y = coordinates(nodes[killer_guard])
        unlink(nodes, killer_guard, "then")
        unlink(nodes, receipt, "execute")

        def output(node, name):
            return ExportedOutput(nodes, node, name)

        same = g.function(member+"SelfInflicted", x+220, y-340, MATH, "EqualEqual_ObjectObject", pure=True)
        output(event, "Killer").connect(same.pin("A", "object", obj=OBJECT))
        output(event, "Victim").connect(same.pin("B", "object", obj=OBJECT))
        self_inflicted = on_true(g, member+"ShowSuicide", x+225, y-180, output(killer_guard, "then"),
                                 same.pin("ReturnValue", "bool", output=True))
        connect_export(nodes, receipt, "execute", self_inflicted["else"])
        state = output(f"K2Node_VariableGet_SWG_{member}VictimState", "PlayerState")
        team = output(f"K2Node_CallFunction_SWG_{member}VictimTeam", "ReturnValue")
        publish = build_entry(g, member+"PublishSelfInflicted", x+490, y-265,
                              output(f"K2Node_CallFunction_SWG_{member}FindFeedManager", "ReturnValue"),
                              state, team, None, state, team, event_type=SUICIDE)
        self_inflicted["then"].connect(publish["execute"])

    positions = [coordinates(value) for value in nodes.values()
                 if "NodePosX=" in value and "NodePosY=" in value]
    x = min(p[0] for p in positions)
    y = max(p[1] for p in positions) + 620
    native = script_class("Squad", "SQKillDeathRuleset")
    parent = script_class("Squad", "SQGameRuleSet")
    event = g.node("Event", "PlayerSuicide", x, y,
                   f'EventReference=(MemberParent="{native}",MemberName="PlayerSuicide")',
                   "bOverrideFunction=True")
    event.pin("OutputDelegate", "delegate", output=True)
    then = event.pin("then", "exec", output=True)
    victim = event.pin("Victim", "object", obj=SQUAD_CONTROLLER, output=True)
    original = g.node("CallParentFunction", "PreservePlayerSuicide", x+300, y,
                      f'FunctionReference=(MemberParent="{parent}",MemberName="PlayerSuicide")')
    original.exec_pair()
    then.connect(original["execute"])
    victim.connect(original.pin("Victim", "object", obj=SQUAD_CONTROLLER))
    combat_lane(Lane(g,"ExplicitSuicide",x-260,y),original["then"],victim,victim,SUICIDE)
    store(asset+".Suicide", nodes, g)


def row():
    asset = "WBP_ObserverFeedRow"
    nodes = live_graph(asset)
    if any(SKULL in n for n in nodes.values()):
        raise RuntimeError("The live widget already uses the scoreboard skull")
    revive = next(name for name in nodes if name.endswith("_SWG_ReviveOrWeapon"))
    combat = next(name for name in nodes if name.endswith("_SWG_CombatLabel"))
    kind = next(name for name in nodes if name.endswith("_SWG_ReviveEventType"))
    label = next(name for name in nodes if 'VariableReference=(MemberName="UnknownWeaponLabel"' in nodes[name])
    image = next(name for name in nodes if 'VariableReference=(MemberName="WeaponImage"' in nodes[name])
    unlink(nodes, revive, "else")
    unlink(nodes, combat, "execute")
    x, y = coordinates(nodes[revive])
    g = Graph()
    is_suicide = g.function("IsSuicide", x+20, y+655, MATH, "EqualEqual_ByteByte", pure=True)
    connect_export(nodes, kind, EVENT_TYPE, is_suicide.pin("A", "byte"))
    is_suicide.pin("B", "byte", default=str(SUICIDE))
    switch = on_true(g, "SkullOrWeapon", x+250, y+490, ExportedOutput(nodes, revive, "else"),
                     is_suicide.pin("ReturnValue", "bool", output=True))
    connect_export(nodes, combat, "execute", switch["else"])

    image_target = ExportedOutput(nodes, image, "WeaponImage")
    text_target = ExportedOutput(nodes, label, "UnknownWeaponLabel")
    widget = script_class("UMG", "Widget")
    brush = setter(g, "SetSuicideSkull", x+470, y+490, script_class("UMG", "Image"),
                   "SetBrushFromTexture", image_target, switch["then"])
    brush.pin("Texture", "object", obj=script_class("Engine", "Texture2D"), default_object=SKULL)
    brush.pin("bMatchSize", "bool", default="true")
    show = setter(g, "ShowSuicideSkull", x+720, y+490, widget, "SetVisibility", image_target, brush["then"])
    show.pin("InVisibility", "byte", obj=VISIBILITY, default="HitTestInvisible")
    hide = setter(g, "HideSuicideFallback", x+970, y+490, widget, "SetVisibility", text_target, show["then"])
    hide.pin("InVisibility", "byte", obj=VISIBILITY, default="Collapsed")
    store(asset+".Suicide", nodes, g)


if __name__ == "__main__":
    ruleset()
    row()
