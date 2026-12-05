"""Index original Squad item icons for the Observer feed, outside PIE."""
import json
import re
from pathlib import Path

import unreal

TABLE = "/SwagaCup/Killfeed/DT_ObserverWeaponIcons"
ROW_TYPE = "/SwagaCup/Killfeed/ST_ObserverWeaponIconRow"
STOCK_PREFIX = "/Game/"


def ensure_editor_world():
    editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if editor.is_in_play_in_editor():
        raise RuntimeError("End PIE before scanning or rebuilding the weapon icon table")


def class_paths(package_prefix=STOCK_PREFIX):
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    base = unreal.TopLevelAssetPath(package_name="/Script/Squad", asset_name="SQEquipableItem")
    return sorted(
        f"{path.package_name}.{path.asset_name}"
        for path in registry.get_derived_class_names([base], [])
        if str(path.package_name).startswith(package_prefix)
    )


def icon_row(class_path):
    item_class = unreal.load_object(None, class_path)
    if not item_class:
        raise RuntimeError("Class could not be loaded")
    defaults = unreal.get_default_object(item_class)
    if not isinstance(defaults, unreal.SQEquipableItem):
        raise RuntimeError("Class defaults are not SQEquipableItem")
    texture = defaults.get_editor_property("hud_selected_texture")
    if not isinstance(texture, unreal.Texture2D):
        return None
    return {"Name": class_path, "Texture": texture.get_path_name()}


class WeaponIconScan:
    def __init__(self, package_prefix=STOCK_PREFIX):
        ensure_editor_world()
        self.package_prefix = package_prefix
        self.paths = class_paths(package_prefix)
        self.offset = 0
        self.rows = []
        self.failures = []

    def step(self, size=16):
        """Read one batch. Only plain Python paths and dimensions survive a batch."""
        ensure_editor_world()
        if size < 1:
            raise ValueError("Batch size must be positive")
        for path in self.paths[self.offset:self.offset + size]:
            try:
                row = icon_row(path)
                if row:
                    self.rows.append(row)
            except Exception as error:
                self.failures.append((path, str(error)))
                unreal.log_warning(f"Observer icon scan: {path}: {error}")
            self.offset += 1
        return self.offset == len(self.paths)

    def save(self):
        ensure_editor_world()
        if self.package_prefix != STOCK_PREFIX or self.offset != len(self.paths) or not self.rows:
            raise RuntimeError("Only a completed stock scan with icon rows can replace the table")
        save_rows(self.rows)


def save_rows(rows):
    ensure_editor_world()
    assets = unreal.get_editor_subsystem(unreal.EditorAssetSubsystem)
    table = assets.load_asset(TABLE)
    row_struct = assets.load_asset(ROW_TYPE)
    api = unreal.DataTableFunctionLibrary
    if not table or not isinstance(row_struct, unreal.UserDefinedStruct):
        raise RuntimeError("Expected the Observer icon table and row structure")
    old_structure = api.get_data_table_row_struct(table)
    rows = [{"Name": row["Name"], "Texture": texture_path(row)} for row in rows]
    if not rows or any(not row["Texture"] for row in rows):
        raise RuntimeError("Refusing to save a table with missing textures")
    validate_rows(rows, row_struct)
    previous = api.export_data_table_to_json_string(table)
    try:
        write_rows(table, rows, row_struct)
        if not assets.save_loaded_asset(table, False):
            raise RuntimeError("Unable to save Observer icon table")
    except Exception:
        if not api.fill_data_table_from_json_string(table, previous, old_structure):
            unreal.log_error("Observer icon scan: could not restore table from pre-import JSON")
        raise


def texture_path(row):
    if "Texture" in row:
        return row["Texture"].strip("'").split("'")[-1]
    brush = row["Brush"]
    resource = (brush.get("ResourceObject", "") if isinstance(brush, dict)
                else brush.partition('ResourceObject="')[2].partition('"')[0])
    return resource.strip("'").split("'")[-1]


def prune_unshipped_icons(validator_log):
    """Keep the exact existing brushes, omitting packages reported absent by Squad."""
    ensure_editor_world()
    missing = set()
    pattern = re.compile(r"references vanilla asset (\S+) which was not shipped in ")
    with Path(validator_log).open(encoding="utf-8", errors="replace") as log:
        for line in log:
            if "DT_ObserverWeaponIcons.uasset:" in line and "(ModdedAssetValidator)" in line:
                match = pattern.search(line)
                if match:
                    missing.add(match[1].casefold())
    api = unreal.DataTableFunctionLibrary
    table = unreal.load_asset(TABLE)
    rows = json.loads(api.export_data_table_to_json_string(table))
    valid = [row for row in rows if texture_path(row).split(".", 1)[0].casefold() not in missing]
    if len(valid) != len(rows):
        save_rows(valid)
    unreal.log(f"Observer icon validation: kept {len(valid)} of {len(rows)} rows, "
               f"{len(rows) - len(valid)} excluded by the Squad shipping validator")
    return len(valid), len(rows) - len(valid)


def write_rows(table, rows, row_struct):
    api = unreal.DataTableFunctionLibrary
    if not api.fill_data_table_from_json_string(table, json.dumps(rows), row_struct):
        raise RuntimeError("Failed to import icon rows")
    expected = {row["Name"]: texture_path(row) for row in rows}
    exported = json.loads(api.export_data_table_to_json_string(table))
    if {str(name) for name in api.get_data_table_row_names(table)} != expected.keys():
        raise RuntimeError("DataTable did not preserve the exact full class paths")
    for row in exported:
        if texture_path(row) != expected.get(row["Name"]):
            raise RuntimeError(f"DataTable did not preserve the texture for {row['Name']}")


def validate_rows(rows, row_struct=None):
    ensure_editor_world()
    scratch = unreal.new_object(unreal.DataTable)
    write_rows(scratch, rows, row_struct or unreal.load_asset(ROW_TYPE))


def schedule_scan(apply=False, batch_size=16, package_prefix=STOCK_PREFIX):
    """Run one batch per Slate tick; return the scan state and a cancel callback."""
    if batch_size < 1 or (apply and package_prefix != STOCK_PREFIX):
        raise ValueError("Use a positive batch size and scan all stock items when applying")
    scan = WeaponIconScan(package_prefix)
    handle = None

    def cancel():
        nonlocal handle
        if handle is not None:
            unreal.unregister_slate_post_tick_callback(handle)
            handle = None

    def poll(_delta):
        try:
            if scan.step(batch_size):
                cancel()
                if apply:
                    scan.save()
                unreal.log(
                    f"Observer icon scan: {scan.offset} classes, {len(scan.rows)} icons, "
                    f"{len(scan.failures)} load failures, saved={apply}"
                )
        except Exception as error:
            cancel()
            unreal.log_error(f"Observer icon scan: {error}")

    handle = unreal.register_slate_post_tick_callback(poll)
    return scan, cancel
