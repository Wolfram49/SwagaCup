"""Generate the local roster lookup for a replicated role object path."""
from observer_combat_graph import EXPORTS, custom_event, on_true, read_member, valid
from observer_icon_graph import ICON_ROW, TEXTURE, TEXTURE_FIELD
from observer_roster_presentation_graph import IMAGE, image_visibility
from observer_transport_graph import Graph, script_class

TABLE = "/SwagaCup/ObserverHUD/Data/DT_ObserverRoleIcons.DT_ObserverRoleIcons"


def generate():
    graph = Graph()
    event = custom_event(graph, "SetRosterRoleIcon", -440, 1020, [("RoleKey", "name", None)])
    lookup = graph.node("GetDataTableRow", "RosterRoleLookup", -160, 1020)
    lookup.exec_pair()
    lookup.pin("RowNotFound", "exec", output=True)
    lookup.pin("DataTable", "object", obj=script_class("Engine", "DataTable"), default_object=TABLE)
    event["RoleKey"].connect(lookup.pin("RowName", "name"))
    event["then"].connect(lookup["execute"])
    split = graph.node("BreakStruct", "RosterIconFields", 100, 1290, f'StructType="{ICON_ROW}"',
                       "bMadeAfterOverridePinRemoval=True",
                       f'ShowPinForProperties(0)=(PropertyName="{TEXTURE_FIELD}",PropertyFriendlyName="Texture",bShowPin=True,bCanToggleVisibility=True)')
    lookup.pin("ReturnValue", "struct", output=True, obj=ICON_ROW).connect(
        split.pin("ST_ObserverWeaponIconRow", "struct", obj=ICON_ROW))
    texture = split.pin(TEXTURE_FIELD, "object", output=True, obj=TEXTURE)
    icon = read_member(graph, "RoleIconForTable", 380, 1290, "RoleIcon", IMAGE)["RoleIcon"]
    found = on_true(graph, "ValidTableRoleIcon", 450, 1020, lookup["then"],
                    valid(graph, "HasTableRoleTexture", 355, 1470, texture))
    brush = graph.function("ApplyTableRoleIcon", 740, 1020, IMAGE, "SetBrushFromTexture")
    brush["self"].hidden = False
    icon.connect(brush["self"])
    texture.connect(brush.pin("Texture", "object", obj=TEXTURE))
    brush.pin("bMatchSize", "bool", default="false")
    found["then"].connect(brush["execute"])
    for label, y, start, visibility in (
        ("ShowTableRoleIcon", 1020, brush["then"], "HitTestInvisible"),
        ("HideMissingTableRole", 1190, lookup["RowNotFound"], "Collapsed"),
        ("HideEmptyTableRole", 1360, found["else"], "Collapsed"),
    ):
        image_visibility(graph, label, y, icon, start, visibility)
    (EXPORTS / "WBP_ObserverPlayerRow.RoleLookup.import.txt").write_text(graph.render(), encoding="utf-8")


if __name__ == "__main__":
    generate()

