"""Build the compact Observer rosters outside PIE."""
import unreal as u

from observer_designer import ensure
from observer_hud_designer import (
    GOLD, MUTED, PASSIVE, PRIMARY, SECONDARY, border, centered, make_asset,
    rounded, size, text,
)

TEAM_WIDTH = 474
ROW_HEIGHT = 32
COLUMNS = (("Index", "#", 28), ("Role", "ROLE", 44), ("Name", "PLAYER", 168),
           ("Status", "STATUS", 100), ("Kills", "K", 38),
           ("Deaths", "D", 38), ("Revives", "R", 38))


def cell(bp, strip, name, width, height):
    box = size(bp, strip, name, width, height)
    centered(box)
    return box


def player_row(bp):
    surface = border(bp, None, "RowSurface", SECONDARY)
    surface.set_visibility(PASSIVE)
    rounded(surface, 4)
    strip = ensure(bp, u.HorizontalBox, "RowCells", surface)
    for key, _, width in COLUMNS:
        box = cell(bp, strip, key + "Cell", width, ROW_HEIGHT)
        if key == "Role":
            icon_box = size(bp, box, "RoleIconSize", 22, 22)
            centered(icon_box)
            scale = ensure(bp, u.ScaleBox, "RoleIconScale", icon_box)
            scale.set_stretch(u.Stretch.SCALE_TO_FIT)
            ensure(bp, u.Image, "RoleIcon", scale)
        else:
            label = text(bp, box, key + "Label", "", 14, MUTED if key == "Index" else (0.89, 0.91, 0.94, 1),
                         key in ("Name", "Status"),
                         u.TextJustify.LEFT if key == "Name" else u.TextJustify.CENTER)
            if key != "Name":
                centered(label)


def roster(bp):
    plate = border(bp, None, "RosterPlate", PRIMARY, 10)
    plate.set_visibility(PASSIVE)
    rounded(plate, 7)
    panel = size(bp, plate, "RosterWidth", TEAM_WIDTH)
    column = ensure(bp, u.VerticalBox, "RosterLayout", panel)
    header = ensure(bp, u.HorizontalBox, "RosterHeader", column)
    team_box = cell(bp, header, "TeamLabelCell", 310, 30)
    text(bp, team_box, "TeamLabel", "", 18, bold=True, justify=u.TextJustify.LEFT)
    summary_box = cell(bp, header, "HeaderCountsCell", 164, 30)
    centered(text(bp, summary_box, "HeaderCounts", "", 13, MUTED, True))
    accent_box = size(bp, column, "TeamAccentSize", height=2)
    border(bp, accent_box, "TeamAccent", GOLD)
    headers = ensure(bp, u.HorizontalBox, "RosterColumns", column)
    for key, title, width in COLUMNS:
        box = cell(bp, headers, key + "HeaderCell", width, 22)
        label = text(bp, box, key + "Header", title, 11, MUTED, True,
                     u.TextJustify.LEFT if key == "Name" else u.TextJustify.CENTER)
        if key != "Name":
            centered(label)
    ensure(bp, u.VerticalBox, "RosterRows", column)
    footer = size(bp, column, "RosterFooterSize", height=24)
    centered(text(bp, footer, "RosterTotals", "", 12, MUTED, True))


def build():
    assert not u.get_editor_subsystem(u.LevelEditorSubsystem).is_in_play_in_editor()
    lib = u.EditorUtilityLibrary
    for name, designer, required in (
        ("WBP_ObserverPlayerRow", player_row, ("RoleIcon", "NameLabel", "StatusLabel", "KillsLabel", "DeathsLabel", "RevivesLabel")),
        ("WBP_ObserverTeamRoster", roster, ("RosterRows", "TeamLabel", "HeaderCounts", "RosterTotals", "TeamAccent")),
    ):
        assets, blueprint = make_asset(name)
        designer(blueprint)
        assert all(lib.find_source_widget_by_name(blueprint, part) for part in required)
        blueprint.modify()
        u.BlueprintEditorLibrary.compile_blueprint(blueprint)
        assert u.BlueprintEditorLibrary.generated_class(blueprint)
        assert assets.save_loaded_asset(blueprint, False)
        print("Roster widget saved:", blueprint.get_path_name())


if __name__ == "__main__":
    build()

