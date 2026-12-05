"""Generate presentation events for the two roster Widget Blueprints."""
from observer_combat_graph import custom_event, on_true, read_member, store, valid
from observer_hud_scoreboard_graph import int_to_text
from observer_icon_graph import TEXTURE, VISIBILITY
from observer_transport_graph import Graph, script_class

TEXT = script_class("UMG", "TextBlock")
WIDGET = script_class("UMG", "Widget")
IMAGE = script_class("UMG", "Image")
BORDER = script_class("UMG", "Border")
LINEAR_COLOR = "/Script/CoreUObject.ScriptStruct'/Script/CoreUObject.LinearColor'"


def widget(graph, name, x, y, cls):
    return read_member(graph, "Read" + name, x, y, name, cls)[name]


def set_text(graph, label, x, start, value):
    target = widget(graph, label, x, 300, TEXT)
    node = graph.function("Set" + label, x, 0, TEXT, "SetText")
    node["self"].hidden = False
    target.connect(node["self"])
    value.connect(node.pin("InText", "text"))
    start.connect(node["execute"])
    return node["then"]


def image_visibility(graph, label, y, target, start, visibility):
    node = graph.function(label, 2270, y, WIDGET, "SetVisibility")
    node["self"].hidden = False
    target.connect(node["self"])
    node.pin("InVisibility", "byte", obj=VISIBILITY, default=visibility)
    start.connect(node["execute"])


def player_row():
    graph = Graph()
    columns = (("Index", "int"), ("Name", "text"), ("Status", "text"),
               ("Kills", "int"), ("Deaths", "int"), ("Revives", "text"))
    event = custom_event(graph, "SetRosterPlayer", -440, 0,
                         [(name, kind, None) for name, kind in columns]
                         + [("Icon", "object", TEXTURE)])
    start = event["then"]
    for index, (name, kind) in enumerate(columns):
        x = index * 240
        value = event[name]
        if kind == "int":
            value = int_to_text(graph, name + "AsText", x, 455, value)
        start = set_text(graph, name + "Label", x, start, value)
    icon = widget(graph, "RoleIcon", 1500, 290, IMAGE)
    branch = on_true(graph, "RoleTextureAvailable", 1540, 0, start,
                     valid(graph, "HasRoleTexture", 1500, 460, event["Icon"]))
    brush = graph.function("ApplyRoleBrush", 1930, 0, IMAGE, "SetBrushFromTexture")
    brush["self"].hidden = False
    icon.connect(brush["self"])
    event["Icon"].connect(brush.pin("Texture", "object", obj=TEXTURE))
    brush.pin("bMatchSize", "bool", default="false")
    branch["then"].connect(brush["execute"])
    image_visibility(graph, "ShowRoleIcon", 0, icon, brush["then"], "HitTestInvisible")
    image_visibility(graph, "HideRoleIcon", 240, icon, branch["else"], "Collapsed")
    return graph


def team_roster():
    graph = Graph()
    fields = ("TeamLabel", "HeaderCounts", "RosterTotals")
    event = custom_event(graph, "SetRosterHeader", -440, 0,
                         [(name, "text", None) for name in fields]
                         + [("Accent", "struct", LINEAR_COLOR)])
    start = event["then"]
    for index, name in enumerate(fields):
        start = set_text(graph, name, index * 240, start, event[name])
    tint = graph.function("SetTeamAccent", 780, 0, BORDER, "SetBrushColor")
    tint["self"].hidden = False
    widget(graph, "TeamAccent", 780, 300, BORDER).connect(tint["self"])
    event["Accent"].connect(tint.pin("InBrushColor", "struct", obj=LINEAR_COLOR))
    start.connect(tint["execute"])
    return graph


if __name__ == "__main__":
    store("WBP_ObserverPlayerRow.Presentation", {}, player_row())
    store("WBP_ObserverTeamRoster.Presentation", {}, team_roster())
