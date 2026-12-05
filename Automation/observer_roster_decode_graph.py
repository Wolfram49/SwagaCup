"""Decode a bounded replication snapshot into an individual team panel."""
from observer_combat_graph import EXPORTS, LOOP_REF, MATH, custom_event, on_true
from observer_hud_scoreboard_graph import STRING_LIBRARY, string_to_text
from observer_roster_presentation_graph import widget
from observer_roster_rows_graph import BOX, PANEL
from observer_roster_transport_graph import ARRAY_LIB
from observer_transport_graph import Graph

NAME = "WBP_ObserverTeamRoster"
PANEL_CLASS = f"/Script/UMG.WidgetBlueprintGeneratedClass'/SwagaCup/ObserverHUD/Widgets/{NAME}.{NAME}_C'"


def integer(g, label, x, y, member, src, literal, result="int"):
    node = g.function(label, x, y, MATH, member, pure=True)
    src.connect(node.pin("A", "int"))
    node.pin("B", "int", default=str(literal))
    return node.pin("ReturnValue", result, output=True)


def field(g, fields, base, offset):
    y = 3680 + offset * 150
    idx = base if offset == 0 else integer(g, f"RosterFieldIndex{offset}", 810, y, "Add_IntInt", base, offset)
    node = g.function(f"RosterField{offset}", 1040, y, ARRAY_LIB, "Array_Get", pure=True, kind="CallArrayFunction")
    fields.connect(node.pin("TargetArray", "string", container="Array", reference=True))
    idx.connect(node.pin("Index", "int"))
    return node.pin("Item", "string", output=True)


def convert(g, label, offset, member, value, kind):
    node = g.function(label, 1360, 3700+offset*150, STRING_LIBRARY, member, pure=True)
    value.connect(node.pin("InString", "string"))
    return node.pin("ReturnValue", kind, output=True)


def build():
    g = Graph()
    event = custom_event(g, "ApplyRosterFields", -460, 3350, [("Fields", "string", None), ("Team", "string", None)])
    event.properties = tuple(prop.replace('PinName="Fields",PinType=(PinCategory="string")',
                                           'PinName="Fields",PinType=(PinCategory="string",ContainerType=Array)')
                             for prop in event.properties)
    fields = event["Fields"]
    fields.container = "Array"
    rows = widget(g, "RosterRows", -430, 3650, BOX)
    rows.node.name = "K2Node_VariableGet_SWG_RosterRowsForSnapshot"
    clear = g.function("RefreshRosterRows", -150, 3350, PANEL, "ClearChildren")
    clear["self"].hidden = False
    rows.connect(clear["self"])
    event["then"].connect(clear["execute"])

    slots = g.node("MakeArray", "RosterSnapshotSlots", -170, 3540, "NumInputs=12")
    slots.pin("Array", "int", output=True, container="Array")
    for i in range(12):
        slots.pin(f"[{i}]", "int", default=str(i))
    loop = g.node("MacroInstance", "IterateRosterSnapshot", 85, 3350, LOOP_REF)
    clear["then"].connect(loop.pin("Exec", "exec"))
    slots["Array"].connect(loop.pin("Array", "int", container="Array"))
    loop.pin("LoopBody", "exec", output=True)
    loop.pin("Array Index", "int", output=True)
    loop.pin("Completed", "exec", output=True)
    base = integer(g, "RosterRowOffset", 320, 3550, "Multiply_IntInt", loop.pin("Array Element", "int", output=True), 7)
    last = integer(g, "RosterRecordLastField", 545, 3550, "Add_IntInt", base, 6)
    exists = g.function("RosterRecordPresent", 780, 3520, ARRAY_LIB, "Array_IsValidIndex", pure=True, kind="CallArrayFunction")
    fields.connect(exists.pin("TargetArray", "string", container="Array", reference=True))
    last.connect(exists.pin("IndexToTest", "int"))
    complete = on_true(g, "CompleteRosterRecord", 1020, 3350, loop["LoopBody"], exists.pin("ReturnValue", "bool", output=True))
    parts = [field(g, fields, base, i) for i in range(7)]
    match = g.function("RosterRecordTeam", 1280, 3500, STRING_LIBRARY, "EqualEqual_StrStr", pure=True)
    event["Team"].connect(match.pin("A", "string"))
    parts[0].connect(match.pin("B", "string"))
    accepted = on_true(g, "OnlyRequestedRosterTeam", 1510, 3350, complete["then"], match.pin("ReturnValue", "bool", output=True))
    count = g.function("CurrentRosterRows", 1520, 3690, PANEL, "GetChildrenCount", pure=True)
    count["self"].hidden = False
    rows.connect(count["self"])
    index = integer(g, "RosterRowNumber", 1750, 3690, "Add_IntInt", count.pin("ReturnValue", "int", output=True), 1)
    add = g.function("AppendDecodedRosterPlayer", 2010, 3350, PANEL_CLASS, "AddRosterPlayer")
    accepted["then"].connect(add["execute"])
    index.connect(add.pin("Index", "int"))
    for pos, key in ((1, "Name"), (2, "Status"), (5, "Revives")):
        string_to_text(g, "Roster" + key + "Text", 1660, 3730+pos*150, value=parts[pos]).connect(add.pin(key, "text"))
    for pos, key in ((3, "Kills"), (4, "Deaths")):
        convert(g, "Roster" + key + "Value", pos, "Conv_StringToInt", parts[pos], "int").connect(add.pin(key, "int"))
    convert(g, "RosterRoleKeyValue", 6, "Conv_StringToName", parts[6], "name").connect(add.pin("RoleKey", "name"))
    (EXPORTS / (NAME + ".DecodeFields.import.txt")).write_text(g.render(), encoding="utf-8")


if __name__ == "__main__":
    build()
