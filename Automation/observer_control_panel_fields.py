"""Add Observer settings controls to the existing menu outside PIE."""
import unreal as u

from observer_designer import ensure
from observer_control_panel_designer import BLUE, SECTION, button
from observer_hud_designer import MUTED, WHITE, border, color, rounded, size, text

LEFT = u.TextJustify.LEFT
CENTER = u.VerticalAlignment.V_ALIGN_CENTER


def line(bp, parent, key, label):
    well = size(bp, parent, key + "LineSize", 530, 35)
    well.get_editor_property("slot").set_padding(u.Margin(18, 4, 0, 0))
    plate = border(bp, well, key + "LineSurface", SECTION, 9)
    rounded(plate, 5)
    row = ensure(bp, u.HorizontalBox, key + "Line", plate)
    label_box = size(bp, row, key + "SettingLabelSize", 266, 35)
    caption = text(bp, label_box, key + "SettingLabel", label, 14, WHITE, justify=LEFT)
    caption.get_editor_property("slot").set_vertical_alignment(CENTER)
    return row


def toggle(bp, page, key, title, checked=True):
    row = line(bp, page, key, title)
    switch = ensure(bp, u.CheckBox, key, row)
    switch.get_editor_property("slot").set_vertical_alignment(CENTER)
    switch.set_is_checked(checked)


def slider(bp, page, key, title, low, high, value, step):
    row = line(bp, page, key, title)
    box = size(bp, row, key + "Width", 200, 28)
    box.get_editor_property("slot").set_vertical_alignment(CENTER)
    item = ensure(bp, u.Slider, key, box)
    item.set_min_value(low)
    item.set_max_value(high)
    item.set_step_size(step)
    item.set_value(value)
    item.set_slider_bar_color(color(MUTED))
    item.set_slider_handle_color(color(BLUE))


def input_text(bp, page, key, title, hint):
    row = line(bp, page, key, title)
    box = size(bp, row, key + "Width", 218, 27)
    box.get_editor_property("slot").set_vertical_alignment(CENTER)
    field = ensure(bp, u.EditableTextBox, key, box)
    field.set_hint_text(hint)


def build():
    assert not u.get_editor_subsystem(u.LevelEditorSubsystem).is_in_play_in_editor()
    assets = u.get_editor_subsystem(u.EditorAssetSubsystem)
    bp = assets.load_asset("/SwagaCup/ObserverHUD/Widgets/WBP_ObserverControlPanel")
    pages = {key: u.EditorUtilityLibrary.find_source_widget_by_name(bp, key + "Page")
             for key in ("General", "Killfeed", "Appearance", "Teams", "Layout")}
    assert all(pages.values())
    for key, title in (
        ("ShowMatchScoreboard", "Match scoreboard"), ("ShowCaptureProgress", "Central objective"),
        ("ShowTeamOneRoster", "Team 1 roster"), ("ShowTeamTwoRoster", "Team 2 roster"),
        ("ShowKillfeed", "Killfeed"), ("ShowSettingsButton", "Settings button"),
        ("ShowRoundNumber", "Round number"),
    ):
        toggle(bp, pages["General"], key, title)
    for key, title in (("ShowTeamkills", "Teamkills"), ("ShowRevives", "Revives"),
                       ("ShowSuicides", "Suicides"), ("AnimateKillfeed", "Row animations")):
        toggle(bp, pages["Killfeed"], key, title)
    slider(bp, pages["Killfeed"], "KillfeedRows", "Maximum rows", 3, 10, 6, 1)
    slider(bp, pages["Killfeed"], "KillfeedSeconds", "Display duration", 3, 20, 8, 1)
    slider(bp, pages["Appearance"], "HudScalePercent", "HUD scale", 50, 150, 100, 1)
    slider(bp, pages["Appearance"], "BackgroundOpacityPercent", "Background opacity", 0, 100, 62, 1)
    input_text(bp, pages["Teams"], "TeamOneTournamentName", "Team 1 name", "Faction name")
    input_text(bp, pages["Teams"], "TeamTwoTournamentName", "Team 2 name", "Faction name")
    input_text(bp, pages["Teams"], "RoundNumber", "Round", "1")
    layout = pages["Layout"]
    for key, title in (("LayoutApply", "APPLY"), ("LayoutCancel", "CANCEL"),
                       ("LayoutReset", "RESET POSITIONS")):
        item = button(bp, layout, key, title, 184, 34, WHITE)
        item.get_parent().get_editor_property("slot").set_padding(u.Margin(18, 6, 0, 0))
    bp.modify()
    u.BlueprintEditorLibrary.compile_blueprint(bp)
    assert u.BlueprintEditorLibrary.generated_class(bp)
    assert assets.save_loaded_asset(bp, False)
    print("Control panel widgets saved")


if __name__ == "__main__":
    build()
