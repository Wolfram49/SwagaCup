"""Create the local observer preferences SaveGame Blueprint outside PIE."""
import unreal as u

FOLDER = "/SwagaCup/ObserverHUD/Settings"
NAME = "BP_ObserverHUDPreferences"
FIELDS = (
    ("bShowMatchScoreboard", "bool", True),
    ("bShowCaptureProgress", "bool", True),
    ("bShowKillfeed", "bool", True),
    ("bShowTeamOneRoster", "bool", True),
    ("bShowTeamTwoRoster", "bool", True),
    ("bShowSettingsButton", "bool", True),
    ("bShowRoundNumber", "bool", True),
    ("bAnimateKillfeed", "bool", True),
    ("HudScalePercent", "int", 100),
    ("BackgroundOpacityPercent", "int", 62),
    ("KillfeedRows", "int", 6),
    ("KillfeedSeconds", "int", 8),
    ("RoundNumber", "int", 1),
    ("TeamOneTournamentName", "string", ""),
    ("TeamTwoTournamentName", "string", ""),
)


def build():
    assert not u.get_editor_subsystem(u.LevelEditorSubsystem).is_in_play_in_editor()
    assets = u.get_editor_subsystem(u.EditorAssetSubsystem)
    lib = u.BlueprintEditorLibrary
    path = f"{FOLDER}/{NAME}"
    if assets.does_asset_exist(path):
        raise RuntimeError(f"{path} already exists")
    factory = u.BlueprintFactory()
    factory.set_editor_property("parent_class", u.SaveGame.static_class())
    blueprint = u.AssetToolsHelpers.get_asset_tools().create_asset(NAME, FOLDER, u.Blueprint, factory)
    assert blueprint
    for name, kind, _ in FIELDS:
        assert lib.add_member_variable(blueprint, name, lib.get_basic_type_by_name(kind)), name
    lib.compile_blueprint(blueprint)
    defaults = u.get_default_object(lib.generated_class(blueprint))
    for name, _, value in FIELDS:
        before = defaults.get_editor_property(name)
        assert type(before) is type(value), (name, type(before), type(value))
        defaults.set_editor_property(name, value)
        assert defaults.get_editor_property(name) == value
    blueprint.modify()
    assert assets.save_loaded_asset(blueprint, False)
    print(f"{path}: {len(FIELDS)} preferences saved")


if __name__ == "__main__":
    build()
