"""Import the original icons of SwagaCup's configured roster roles."""
import json

import unreal as u

FOLDER = "/SwagaCup/ObserverHUD/Data"
TABLE = "DT_ObserverRoleIcons"
ROLE_PATH = "/SwagaCup/Settings/Roles"
ROW_STRUCT = "/SwagaCup/Killfeed/ST_ObserverWeaponIconRow"


def build():
    assert not u.get_editor_subsystem(u.LevelEditorSubsystem).is_in_play_in_editor()
    assets = u.get_editor_subsystem(u.EditorAssetSubsystem)
    api = u.DataTableFunctionLibrary
    registry = u.AssetRegistryHelpers.get_asset_registry()
    source_rows = {}
    rows = []
    for asset in sorted(registry.get_assets_by_path(ROLE_PATH, True), key=lambda entry: str(entry.package_name)):
        role = asset.get_asset()
        if not isinstance(role, u.SQRoleSettings):
            continue
        handle = role.get_editor_property("data")
        source = handle.get_editor_property("data_table")
        if not source:
            raise RuntimeError(f"No role data table for {role.get_path_name()}")
        key = source.get_path_name()
        if key not in source_rows:
            source_rows[key] = {row["Name"]: row for row in json.loads(api.export_data_table_to_json_string(source))}
        role_row = source_rows[key][str(handle.get_editor_property("row_name"))]
        icon = role_row["UI_Icon"]
        assert isinstance(u.load_asset(icon), u.Texture2D), icon
        rows.append({"Name": role.get_path_name(), "Texture": icon})
    assert rows and len({row["Name"] for row in rows}) == len(rows)
    row_struct = assets.load_asset(ROW_STRUCT)
    assert isinstance(row_struct, u.UserDefinedStruct)
    path = f"{FOLDER}/{TABLE}"
    if assets.does_asset_exist(path):
        table = assets.load_asset(path)
    else:
        factory = u.DataTableFactory()
        factory.set_editor_property("struct", row_struct)
        table = u.AssetToolsHelpers.get_asset_tools().create_asset(TABLE, FOLDER, u.DataTable, factory)
        assert table and api.fill_data_table_from_json_string(table, json.dumps(rows), row_struct)
    assert api.get_data_table_row_struct(table) == row_struct
    exported = json.loads(api.export_data_table_to_json_string(table))
    actual = {row["Name"]: row["Texture"].strip("'").split("'")[-1] for row in exported}
    expected = {row["Name"]: row["Texture"] for row in rows}
    if actual != expected:
        raise RuntimeError("Existing role icon table differs. Back it up before replacing rows.")
    assert assets.save_loaded_asset(table, False)
    print(f"{path}: {len(rows)} original Squad role icons verified and saved")


if __name__ == "__main__":
    build()
