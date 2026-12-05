"""Create or update the Observer HUD Designer assets in Squad Editor."""
import unreal as u

from observer_designer import ensure

PATH = "/SwagaCup/ObserverHUD/Widgets"
H = u.HorizontalAlignment
V = u.VerticalAlignment
PASSIVE = u.SlateVisibility.HIT_TEST_INVISIBLE
def swatch(rgb, opacity=1):
    channels = (int(rgb[i:i+2], 16)/255 for i in (0, 2, 4))
    return (*(v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4 for v in channels), opacity)


WHITE = swatch("F2F4F8")
MUTED = swatch("A0A8B5")
BLUE = swatch("2DAAFF")
RED = swatch("FF4555")
GOLD = swatch("FFD45A")
PRIMARY = swatch("000000", .62)
SECONDARY = swatch("080A0E", .36)
TICKET_SURFACE = swatch("000000", .42)
CAPTURE_WIDTH = 506
CAPTURE_HEIGHT = 38
COMPACT_SCALE = .88


def color(value):
    return u.LinearColor(*value)


def size(bp, parent, name, width=None, height=None):
    widget = ensure(bp, u.SizeBox, name, parent)
    if width is not None:
        widget.set_width_override(width)
    if height is not None:
        widget.set_height_override(height)
    return widget


def border(bp, parent, name, tint, padding=0):
    widget = ensure(bp, u.Border, name, parent)
    widget.set_brush_color(color(tint))
    widget.set_padding(u.Margin(padding, 0, padding, 0))
    return widget


def rounded(widget, radius):
    brush = widget.get_editor_property("background")
    brush.set_editor_property("draw_as", u.SlateBrushDrawType.ROUNDED_BOX)
    outline = brush.get_editor_property("outline_settings")
    outline.set_editor_property("rounding_type", u.SlateBrushRoundingType.FIXED_RADIUS)
    outline.set_editor_property("corner_radii", u.Vector4(radius, radius, radius, radius))
    outline.set_editor_property("width", 0)
    brush.set_editor_property("outline_settings", outline)
    widget.set_brush(brush)


def text(bp, parent, name, value, pixels, tint=WHITE, bold=False,
         justify=u.TextJustify.CENTER):
    widget = ensure(bp, u.TextBlock, name, parent)
    widget.set_text(value)
    font = widget.get_editor_property("font")
    font.set_editor_property("size", pixels)
    font.set_editor_property("typeface_font_name", "Bold" if bold else "Regular")
    widget.set_font(font)
    widget.set_color_and_opacity(u.SlateColor(specified_color=color(tint)))
    widget.set_shadow_offset(u.Vector2D(0, 1))
    widget.set_shadow_color_and_opacity(color((0, 0, 0, .85)))
    widget.set_editor_property("justification", justify)
    widget.set_text_overflow_policy(u.TextOverflowPolicy.ELLIPSIS)
    return widget


def centered(widget):
    slot = widget.get_editor_property("slot")
    slot.set_horizontal_alignment(H.H_ALIGN_CENTER)
    slot.set_vertical_alignment(V.V_ALIGN_CENTER)


def scaled_label(bp, parent, stem, value, width, justify):
    holder = size(bp, parent, stem+"Box", width, 38)
    centered(holder)
    scale = ensure(bp, u.ScaleBox, stem+"Scale", holder)
    scale.set_stretch(u.Stretch.SCALE_TO_FIT)
    scale.set_stretch_direction(u.StretchDirection.DOWN_ONLY)
    return text(bp, scale, stem, value, 22, bold=True, justify=justify)


def flag(bp, parent, stem):
    cell = size(bp, parent, stem+"Cell", 61, 34)
    centered(cell)
    scale = ensure(bp, u.ScaleBox, stem+"Scale", cell)
    scale.set_stretch(u.Stretch.SCALE_TO_FIT)
    image = ensure(bp, u.Image, stem, scale)
    return image


def team(bp, strip, index, accent, mirrored):
    stem = f"Team{index}"
    column = ensure(bp, u.VerticalBox, stem+"Column", strip)
    cap = size(bp, column, stem+"AccentSize", height=3)
    border(bp, cap, stem+"Accent", accent)
    base = border(bp, column, stem+"Surface", SECONDARY, 14)
    height = size(bp, base, stem+"Height", height=85)
    lane = ensure(bp, u.HorizontalBox, stem+"Lane", height)
    if not mirrored:
        logo = flag(bp, lane, stem+"Logo")
        label = scaled_label(bp, lane, stem+"Name", "TEAM 1", 255, u.TextJustify.LEFT)
    cell = size(bp, lane, stem+"TicketCell", 90, 66)
    centered(cell)
    fill = border(bp, cell, stem+"TicketPlate", TICKET_SURFACE)
    rounded(fill, 5)
    points = text(bp, fill, stem+"Tickets", "—", 36, accent, True)
    centered(points)
    if mirrored:
        label = scaled_label(bp, lane, stem+"Name", "TEAM 2", 255, u.TextJustify.RIGHT)
        logo = flag(bp, lane, stem+"Logo")
    centered_logo = logo.get_parent().get_parent()
    centered_logo.get_editor_property("slot").set_padding(u.Margin(0 if not mirrored else 10,0,10 if not mirrored else 0,0))
    return logo, label, points


def make_asset(name):
    assets = u.get_editor_subsystem(u.EditorAssetSubsystem)
    blueprint = assets.load_asset(PATH+"/"+name) if assets.does_asset_exist(PATH+"/"+name) else None
    if blueprint is None:
        blueprint = u.AssetToolsHelpers.get_asset_tools().create_asset(
            name, PATH, u.WidgetBlueprint, u.WidgetBlueprintFactory()
        )
    assert isinstance(blueprint, u.WidgetBlueprint)
    return assets, blueprint


def build_scoreboard():
    if u.get_editor_subsystem(u.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError("End PIE before editing the HUD")
    assets, bp = make_asset("WBP_ObserverScoreboard")
    root = ensure(bp, u.CanvasPanel, "ScoreboardCanvas")
    root.set_visibility(PASSIVE)
    plate = ensure(bp, u.Border, "ScoreboardPlate", root)
    plate.set_brush_color(color(PRIMARY))
    rounded(plate, 7)
    plate.set_padding(u.Margin(2, 2, 2, 2))
    slot = plate.get_editor_property("slot")
    anchor = u.Vector2D(.5, 0)
    slot.set_anchors(u.Anchors(minimum=anchor, maximum=anchor))
    slot.set_alignment(anchor)
    slot.set_position(u.Vector2D(0, 20))
    slot.set_auto_size(True)
    plate.set_render_transform_pivot(anchor)
    plate.set_render_scale(u.Vector2D(COMPACT_SCALE, COMPACT_SCALE))
    strip = ensure(bp, u.HorizontalBox, "ScoreboardStrip", plate)
    first = team(bp, strip, 1, BLUE, False)
    middle = ensure(bp, u.VerticalBox, "MatchCenter", strip)
    title_pad = size(bp, middle, "TitlePlate", 164, 28)
    title = text(bp, title_pad, "TournamentTitle", "SWAGA CUP", 15, GOLD, True)
    centered(title)
    timer_pad = size(bp, middle, "TimerPlate", 164, 52)
    timer = text(bp, timer_pad, "MatchTimer", "WAITING", 26, WHITE, True)
    centered(timer)
    second = team(bp, strip, 2, RED, True)
    bp.modify()
    u.BlueprintEditorLibrary.compile_blueprint(bp)
    defaults = u.get_default_object(u.BlueprintEditorLibrary.generated_class(bp))
    for widget in (*first, *second, timer):
        try:
            defaults.get_editor_property(widget.get_name())
        except Exception:
            u.log(f"{widget.get_name()} needs Is Variable in the Designer")
    assert assets.save_loaded_asset(bp, False)
    return bp


def build_capture():
    if u.get_editor_subsystem(u.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError("End PIE before editing the HUD")
    assets, bp = make_asset("WBP_ObserverCaptureProgress")
    root = ensure(bp, u.Border, "CapturePlate")
    root.set_visibility(PASSIVE)
    root.set_brush_color(color(PRIMARY))
    rounded(root,6)
    root.set_padding(u.Margin(4, 3, 4, 4))
    stack = ensure(bp, u.VerticalBox, "CaptureContent", root)
    title_cell = size(bp, stack, "CaptureTitleCell", CAPTURE_WIDTH, 20)
    title = text(bp, title_cell, "CaptureTitle", "ANTENNA", 13, MUTED, True)
    centered(title)
    bar = size(bp, stack, "CaptureBar", CAPTURE_WIDTH, CAPTURE_HEIGHT)
    overlay = ensure(bp, u.Overlay, "CaptureOverlay", bar)
    track=border(bp, overlay, "CaptureTrack", SECONDARY)
    track.get_editor_property("slot").set_horizontal_alignment(H.H_ALIGN_FILL)
    track.get_editor_property("slot").set_vertical_alignment(V.V_ALIGN_FILL)
    fill = size(bp, overlay, "CaptureFlagFill", 0, CAPTURE_HEIGHT)
    slot = fill.get_editor_property("slot")
    slot.set_horizontal_alignment(H.H_ALIGN_LEFT)
    slot.set_vertical_alignment(V.V_ALIGN_FILL)
    clipped = ensure(bp, u.CanvasPanel, "CaptureFlagClip", fill)
    clipped.set_clipping(u.WidgetClipping.CLIP_TO_BOUNDS)
    ui = u.EditorUtilityLibrary
    image = ui.find_source_widget_by_name(bp,"CaptureFlagImage")
    scale = ensure(bp,u.ScaleBox,"CaptureFlagScale",clipped)
    scale.get_editor_property("slot").set_size(u.Vector2D(CAPTURE_WIDTH,CAPTURE_HEIGHT))
    scale.set_stretch(u.Stretch.SCALE_TO_FILL)
    scale.set_clipping(u.WidgetClipping.CLIP_TO_BOUNDS)
    if image is not None and image.get_parent() == clipped:
        scale.add_child(image)
    else:
        image = ensure(bp,u.Image,"CaptureFlagImage",scale)
    centered(image)
    image.set_color_and_opacity(color((.76,.79,.85,.64)))
    pct = text(bp, overlay, "CapturePercentLabel", "—", 23, WHITE, True)
    centered(pct)
    font=pct.get_editor_property("font")
    outline=font.get_editor_property("outline_settings")
    outline.set_editor_property("outline_size",1)
    outline.set_editor_property("outline_color",color((.003,.006,.011,1)))
    font.set_editor_property("outline_settings",outline)
    pct.set_font(font)
    status_cell = u.EditorUtilityLibrary.find_source_widget_by_name(bp,"CaptureStatusCell")
    if status_cell is not None and status_cell.get_parent():
        status_cell.remove_from_parent()
    bp.modify()
    u.BlueprintEditorLibrary.compile_blueprint(bp)
    assert assets.save_loaded_asset(bp,False)
    return bp


def mount_capture():
    if u.get_editor_subsystem(u.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError("End PIE before editing the HUD")
    assets=u.get_editor_subsystem(u.EditorAssetSubsystem)
    score=assets.load_asset(PATH+"/WBP_ObserverScoreboard")
    cap_class=assets.load_blueprint_class(PATH+"/WBP_ObserverCaptureProgress")
    ui=u.EditorUtilityLibrary
    canvas=ui.find_source_widget_by_name(score,"ScoreboardCanvas")
    capture=ui.find_source_widget_by_name(score,"CaptureModule")
    if capture is None:
        capture=ui.add_source_widget(score,cap_class,"CaptureModule",canvas.get_name())
    assert capture and capture.get_parent()==canvas
    slot=capture.get_editor_property("slot")
    anchor=u.Vector2D(.5,0)
    slot.set_anchors(u.Anchors(minimum=anchor,maximum=anchor))
    slot.set_alignment(anchor)
    # Leave space for the native staging notice above the objective.
    slot.set_position(u.Vector2D(0, 176))
    slot.set_auto_size(True)
    capture.set_render_transform_pivot(anchor)
    capture.set_render_scale(u.Vector2D(1, 1))
    score.modify()
    u.BlueprintEditorLibrary.compile_blueprint(score)
    assert assets.save_loaded_asset(score,False)


def style_existing_feed():
    if u.get_editor_subsystem(u.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError("End PIE before editing the Killfeed")
    assets=u.get_editor_subsystem(u.EditorAssetSubsystem)
    feed=assets.load_asset("/SwagaCup/Killfeed/WBP_ObserverFeed")
    row=assets.load_asset("/SwagaCup/Killfeed/WBP_ObserverFeedRow")
    ui=u.EditorUtilityLibrary
    rows=ui.find_source_widget_by_name(feed,"FeedRows")
    slot=rows.get_editor_property("slot")
    anchor=u.Vector2D(0,0)
    slot.set_anchors(u.Anchors(minimum=anchor,maximum=anchor))
    slot.set_alignment(anchor)
    slot.set_position(u.Vector2D(24,120))
    surface=ui.find_source_widget_by_name(row,"RowBorder")
    surface.set_brush_color(color(PRIMARY))
    surface.set_padding(u.Margin(9,2,9,2))
    rounded(surface,5)
    for name, width in (("KillerBox",142),("WeaponBox",84),("VictimBox",142)):
        cell=ui.find_source_widget_by_name(row,name)
        cell.set_width_override(width)
        cell.set_height_override(26)
    for bp in (row,feed):
        bp.modify()
        u.BlueprintEditorLibrary.compile_blueprint(bp)
        assert assets.save_loaded_asset(bp,False)
    assert slot.get_alignment()==anchor
    assert slot.get_position()==u.Vector2D(24,120)
