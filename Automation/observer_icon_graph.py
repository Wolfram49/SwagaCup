"""Generate the icon lookup fragment in the Observer feed row Blueprint."""
from observer_transport_graph import ENTRY, HERE, Graph, script_class

WEAPON_CLASS = "WeaponClass_28_F5809F21438DADD569B9678DD4A1AB24"
EQUIPABLE = script_class("Squad", "SQEquipableItem")
ICON_ROW = "/Script/CoreUObject.UserDefinedStruct'/SwagaCup/Killfeed/ST_ObserverWeaponIconRow.ST_ObserverWeaponIconRow'"
TEXTURE_FIELD = "Texture_2_3F999CD9417CB785C67A6991CAB39E56"
TEXTURE = script_class("Engine", "Texture2D")
VISIBILITY = "/Script/CoreUObject.Enum'/Script/UMG.ESlateVisibility'"
TABLE = "/SwagaCup/Killfeed/DT_ObserverWeaponIcons.DT_ObserverWeaponIcons"


def image_graph():
    graph = Graph()
    sample = (HERE / "SWG_ObserverFeedRowNames.txt").read_text(encoding="utf-8")
    fields = []
    for line in sample.splitlines():
        if "ShowPinForProperties(" in line:
            flag = "True" if f'PropertyName="{WEAPON_CLASS}"' in line else "False"
            fields.append(line.strip().replace("bShowPin=True", "bShowPin=False")
                          .replace("bShowPin=False", "bShowPin=" + flag))
            if len(fields) == 9:
                break
    split = graph.node("BreakStruct", "WeaponClass", 0, 195,
                       f'StructType="{ENTRY}"', "bMadeAfterOverridePinRemoval=True", *fields)
    split.pin("ST_ObserverFeedEntry", "struct", obj=ENTRY)
    weapon = split.pin(WEAPON_CLASS, "softclass", output=True, obj=EQUIPABLE)
    path = graph.function("WeaponPath", 220, 195, script_class("Engine", "KismetSystemLibrary"),
                          "Conv_SoftClassReferenceToString", pure=True)
    weapon.connect(path.pin("SoftClassReference", "softclass", obj=script_class("CoreUObject", "Object")))
    key = graph.function("WeaponKey", 460, 195, script_class("Engine", "KismetStringLibrary"),
                         "Conv_StringToName", pure=True)
    path.pin("ReturnValue", "string", output=True).connect(key.pin("InString", "string"))
    row = graph.node("GetDataTableRow", "WeaponIcon", 690, 0)
    row.exec_pair()
    row.pin("RowNotFound", "exec", output=True)
    row.pin("DataTable", "object", obj=script_class("Engine", "DataTable"), default_object=TABLE)
    key.pin("ReturnValue", "name", output=True).connect(row.pin("RowName", "name"))
    row_data = graph.node("BreakStruct", "IconBrush", 930, 198,
                          f'StructType="{ICON_ROW}"', "bMadeAfterOverridePinRemoval=True",
                          f'ShowPinForProperties(0)=(PropertyName="{TEXTURE_FIELD}",PropertyFriendlyName="Texture",bShowPin=True,bCanToggleVisibility=True)')
    row.pin("Out Row", "struct", output=True, obj=ICON_ROW).connect(row_data.pin("ST_ObserverWeaponIconRow", "struct", obj=ICON_ROW))
    image = graph.node("VariableGet", "Image", 930, 355, 'VariableReference=(MemberName="WeaponImage",bSelfContext=True)')
    image_target = image.pin("WeaponImage", "object", obj=script_class("UMG", "Image"), output=True)
    label = graph.node("VariableGet", "Unknown", 930, 410, 'VariableReference=(MemberName="UnknownWeaponLabel",bSelfContext=True)')
    label_target = label.pin("UnknownWeaponLabel", "object", obj=script_class("UMG", "TextBlock"), output=True)
    apply = graph.function("ApplyBrush", 1130, 0, script_class("UMG", "Image"), "SetBrushFromTexture")
    apply["self"].hidden = False
    image_target.connect(apply["self"])
    row_data.pin(TEXTURE_FIELD, "object", output=True, obj=TEXTURE).connect(apply.pin("Texture", "object", obj=TEXTURE))
    apply.pin("bMatchSize", "bool", default="true")
    row["then"].connect(apply["execute"])
    for y, label_name, start, image_value, label_value in [
        (0, "Found", apply["then"], "HitTestInvisible", "Collapsed"),
        (175, "Unknown", row["RowNotFound"], "Collapsed", "HitTestInvisible"),
    ]:
        for n, target, value in [("Image", image_target, image_value), ("Label", label_target, label_value)]:
            node = graph.function(label_name + n, 1360 if n == "Image" else 1590, y,
                                  script_class("UMG", "Widget"), "SetVisibility")
            node["self"].hidden = False
            target.connect(node["self"])
            node.pin("InVisibility", "byte", obj=VISIBILITY, default=value)
            start.connect(node["execute"])
            start = node["then"]
    return graph


if __name__ == "__main__":
    target = HERE / "SWG_ObserverWeaponIcon.txt"
    target.write_text(image_graph().render(), encoding="utf-8")
    print(target)
