"""Generate bounded row construction and cleanup events for the roster panel."""
from observer_combat_graph import EXPORTS, MATH, custom_event, on_true
from observer_hud_scoreboard_graph import PC, USER_WIDGET
from observer_roster_presentation_graph import widget
from observer_transport_graph import Graph, script_class

PANEL = script_class("UMG", "PanelWidget")
BOX = script_class("UMG", "VerticalBox")
SLOT = script_class("UMG", "VerticalBoxSlot")
WIDGET = script_class("UMG", "Widget")
ROW_PATH = "/SwagaCup/ObserverHUD/Widgets/WBP_ObserverPlayerRow.WBP_ObserverPlayerRow_C"
ROW = f"/Script/UMG.WidgetBlueprintGeneratedClass'{ROW_PATH}'"
FIELDS = (("Index", "int", None), ("Name", "text", None), ("Status", "text", None),
          ("Kills", "int", None), ("Deaths", "int", None), ("Revives", "text", None))


def bound_call(graph, label, x, y, owner, member, target, start, pure=False):
    call = graph.function(label, x, y, owner, member, pure=pure)
    call["self"].hidden = False
    target.connect(call["self"])
    if start:
        start.connect(call["execute"])
    return call


def build():
    graph = Graph()
    rows = widget(graph, "RosterRows", 140, 1750, BOX)
    reset = custom_event(graph, "ClearRosterPlayers", -550, 2070, [])
    bound_call(graph, "ClearRosterRows", -160, 2070, PANEL, "ClearChildren", rows, reset["then"])
    append = custom_event(graph, "AddRosterPlayer", -550, 1320, [*FIELDS, ("RoleKey", "name", None)])
    count = bound_call(graph, "CountRosterRows", 390, 1690, PANEL, "GetChildrenCount", rows, None, pure=True)
    less = graph.function("RosterHasRoom", 640, 1700, MATH, "Less_IntInt", pure=True)
    count.pin("ReturnValue", "int", output=True).connect(less.pin("A", "int"))
    less.pin("B", "int", default="6")
    gate = on_true(graph, "LimitRosterToSix", 870, 1320, append["then"], less.pin("ReturnValue", "bool", output=True))
    owner = graph.function("RosterOwningPlayer", 830, 1700, USER_WIDGET, "GetOwningPlayer", pure=True)
    create = graph.node("CreateWidget", "BuildRosterRow", 1100, 1320)
    render = create.render
    create.render = lambda: render().replace("/Script/BlueprintGraph.K2Node_CreateWidget",
                                             "/Script/UMGEditor.K2Node_CreateWidget", 1)
    create.exec_pair()
    create.pin("Class", "class", obj=USER_WIDGET, default_object=ROW_PATH)
    owner.pin("ReturnValue", "object", obj=PC, output=True).connect(create.pin("OwningPlayer", "object", obj=PC))
    gate["then"].connect(create["execute"])
    result = create.pin("ReturnValue", "object", obj=ROW, output=True)
    populate = bound_call(graph, "PopulateRosterRow", 1390, 1320, ROW, "SetRosterPlayer", result, create["then"])
    for name, kind, obj in FIELDS:
        append[name].connect(populate.pin(name, kind, obj=obj))
    populate.pin("Icon", "object", obj=script_class("Engine", "Texture2D"))
    icon = bound_call(graph, "ResolveRosterRowRole", 1640, 1320, ROW, "SetRosterRoleIcon", result, populate["then"])
    append["RoleKey"].connect(icon.pin("RoleKey", "name"))
    add = bound_call(graph, "AddRosterRowWidget", 1900, 1320, BOX, "AddChildToVerticalBox", rows, icon["then"])
    result.connect(add.pin("Content", "object", obj=WIDGET))
    add.pin("ReturnValue", "object", obj=SLOT, output=True)
    (EXPORTS / "WBP_ObserverTeamRoster.Rows.import.txt").write_text(graph.render(), encoding="utf-8")


if __name__ == "__main__":
    build()
