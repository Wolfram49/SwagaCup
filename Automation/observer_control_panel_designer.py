"""Create the Observer settings menu and separately mountable opener."""
import unreal as u

from observer_designer import ensure
from observer_hud_designer import GOLD, MUTED, WHITE, border, centered, color, make_asset, rounded, size, swatch, text

PRIMARY = swatch("11151D", .96)
SECTION = swatch("1C222C", .88)
BLUE = swatch("2DAAFF")
GREEN = swatch("54D875")
H = u.HorizontalAlignment
V = u.VerticalAlignment


def anchor(child, x, y, dx, dy):
    slot = child.get_editor_property("slot")
    point = u.Vector2D(x, y)
    slot.set_anchors(u.Anchors(minimum=point, maximum=point))
    slot.set_alignment(point)
    slot.set_position(u.Vector2D(dx, dy))
    slot.set_auto_size(True)


def button(bp, parent, key, title, width, height, accent=GOLD):
    box = size(bp, parent, key + "Size", width, height)
    item = ensure(bp, u.Button, key, box)
    style = item.get_editor_property("widget_style")
    for field, fill in (("normal", SECTION), ("hovered", swatch("293B4C")),
                        ("pressed", swatch("172C3E"))):
        brush = style.get_editor_property(field)
        brush.set_editor_property("draw_as", u.SlateBrushDrawType.ROUNDED_BOX)
        brush.set_editor_property("tint_color", u.SlateColor(specified_color=color(fill)))
        style.set_editor_property(field, brush)
    item.set_style(style)
    centered(text(bp, item, key + "Label", title, 13, accent, True))
    return item


def opener(bp):
    canvas = ensure(bp, u.CanvasPanel, "SettingsButtonCanvas")
    canvas.set_visibility(u.SlateVisibility.SELF_HIT_TEST_INVISIBLE)
    mount = ensure(bp, u.VerticalBox, "SettingsButtonMount", canvas)
    anchor(mount, 1, 0, -24, 24)
    button(bp, mount, "OpenSettingsButton", "\u2699  HUD SETTINGS", 142, 36)


def panel(bp):
    canvas = ensure(bp, u.CanvasPanel, "ControlPanelCanvas")
    canvas.set_visibility(u.SlateVisibility.SELF_HIT_TEST_INVISIBLE)
    card = border(bp, canvas, "ControlPanelCard", PRIMARY, 18)
    rounded(card, 10)
    anchor(card, .5, .5, 0, 0)
    card_size = size(bp, card, "ControlPanelSize", 720, 465)
    content = ensure(bp, u.VerticalBox, "ControlPanelContent", card_size)
    header = ensure(bp, u.HorizontalBox, "ControlPanelHeader", content)
    names = size(bp, header, "ControlPanelNamesSize", 430, 64)
    names_box = ensure(bp, u.VerticalBox, "ControlPanelNames", names)
    text(bp, names_box, "ControlTitle", "SWAGA CUP", 24, GOLD, True, u.TextJustify.LEFT)
    text(bp, names_box, "ControlSubtitle", "OBSERVER CONTROL PANEL", 12, MUTED, True, u.TextJustify.LEFT)
    state = size(bp, header, "AdminCameraActiveSize", 154, 38)
    centered(text(bp, state, "AdminCameraActive", "ADMIN CAM ACTIVE", 11, GREEN, True))
    button(bp, header, "CloseSettingsButton", "CLOSE", 112, 36, WHITE)
    line = size(bp, content, "ControlAccentSize", height=2)
    border(bp, line, "ControlAccent", BLUE)
    body = ensure(bp, u.HorizontalBox, "ControlPanelBody", content)
    nav_size = size(bp, body, "ControlNavigationSize", 155, 370)
    nav_plate = border(bp, nav_size, "ControlNavigationPlate", SECTION, 7)
    rounded(nav_plate, 6)
    nav = ensure(bp, u.VerticalBox, "ControlNavigation", nav_plate)
    for key, title in (("General", "GENERAL"), ("Killfeed", "KILLFEED"),
                       ("Appearance", "APPEARANCE"), ("Teams", "TEAMS"), ("Layout", "LAYOUT")):
        item = button(bp, nav, key + "TabButton", title, 140, 39, WHITE)
        item.get_parent().get_editor_property("slot").set_padding(u.Margin(0, 6, 0, 0))
    content_size = size(bp, body, "ControlPageSize", 565, 370)
    pages = ensure(bp, u.WidgetSwitcher, "ControlPages", content_size)
    for key, title in (("General", "GENERAL"), ("Killfeed", "KILLFEED"),
                       ("Appearance", "APPEARANCE"), ("Teams", "TEAMS"), ("Layout", "LAYOUT")):
        body_box = ensure(bp, u.VerticalBox, key + "Page", pages)
        tab_title = text(bp, body_box, key + "Title", title, 17, WHITE, True, u.TextJustify.LEFT)
        tab_title.get_editor_property("slot").set_padding(u.Margin(18, 14, 0, 6))


def build():
    assert not u.get_editor_subsystem(u.LevelEditorSubsystem).is_in_play_in_editor()
    for name, design in (("WBP_ObserverSettingsButton", opener), ("WBP_ObserverControlPanel", panel)):
        assets, blueprint = make_asset(name)
        design(blueprint)
        blueprint.modify()
        u.BlueprintEditorLibrary.compile_blueprint(blueprint)
        assert u.BlueprintEditorLibrary.generated_class(blueprint)
        assert assets.save_loaded_asset(blueprint, False)
        print("Settings UI saved:", blueprint.get_path_name())


if __name__ == "__main__":
    build()

