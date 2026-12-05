"""Generate DPI-aware default placement for the two roster panels."""
from observer_combat_graph import EXPORTS, custom_event
from observer_hud_scoreboard_graph import USER_WIDGET
from observer_transport_graph import Graph, script_class

ANCHORS = "/Script/CoreUObject.ScriptStruct'/Script/Slate.Anchors'"
VECTOR = "/Script/CoreUObject.ScriptStruct'/Script/CoreUObject.Vector2D'"


def placement(graph, side, x, dx, y):
    event = custom_event(graph, "PlaceRoster" + side, -510, y, [])
    anchor = graph.function(side + "RosterAnchors", -250, y, USER_WIDGET, "SetAnchorsInViewport")
    point = f"(X={x}.000000,Y=1.000000)"
    make = graph.node("MakeStruct", side + "MakeRosterAnchors", -290, y+145, f'StructType="{ANCHORS}"',
                      "bMadeAfterOverridePinRemoval=True",
                      'ShowPinForProperties(0)=(PropertyName="Minimum",PropertyFriendlyName="Minimum",bShowPin=True,bCanToggleVisibility=True)',
                      'ShowPinForProperties(1)=(PropertyName="Maximum",PropertyFriendlyName="Maximum",bShowPin=True,bCanToggleVisibility=True)')
    for field in ("Minimum", "Maximum"):
        make.pin(field, "struct", obj=VECTOR, default=point)
    make.pin("Anchors", "struct", obj=ANCHORS, output=True).connect(anchor.pin("Anchors", "struct", obj=ANCHORS))
    align = graph.function(side + "RosterAlignment", 0, y, USER_WIDGET, "SetAlignmentInViewport")
    align.pin("Alignment", "struct", obj=VECTOR, default=point)
    position_order = align["execute"]
    position = graph.function(side + "RosterPosition", 250, y, USER_WIDGET, "SetPositionInViewport")
    position.pin("Position", "struct", obj=VECTOR, default=f"(X={dx}.000000,Y=-24.000000)")
    dpi = graph.function(side + "UseLogicalOffset", 100, y+160, script_class("Engine", "KismetSystemLibrary"), "MakeLiteralBool", pure=True)
    dpi.pin("Value", "bool", default="false")
    dpi.pin("ReturnValue", "bool", output=True).connect(position.pin("bRemoveDPIScale", "bool"))
    event["then"].connect(position["execute"])
    desired = graph.function(side + "RosterDesiredSize", 500, y, USER_WIDGET, "SetDesiredSizeInViewport")
    desired.pin("Size", "struct", obj=VECTOR, default="(X=494.000000,Y=270.000000)")
    align["then"].connect(desired["execute"])
    position["then"].connect(position_order)
    desired["then"].connect(anchor["execute"])


if __name__ == "__main__":
    graph = Graph()
    placement(graph, "BottomLeft", 0, 24, 2650)
    placement(graph, "BottomRight", 1, -24, 2960)
    (EXPORTS / "WBP_ObserverTeamRoster.Placement.import.txt").write_text(graph.render(), encoding="utf-8")
