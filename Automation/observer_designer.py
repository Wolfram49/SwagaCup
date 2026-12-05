"""Run in Squad Editor Python to build the Observer Killfeed Designer trees."""
import unreal

ROOT = "/SwagaCup/Killfeed/"
H = unreal.HorizontalAlignment
V = unreal.VerticalAlignment
UI = unreal.EditorUtilityLibrary


def ensure(blueprint, widget_class, name, parent=None):
    widget = UI.find_source_widget_by_name(blueprint, name)
    if widget:
        if not isinstance(widget, widget_class) or widget.get_parent() != parent:
            raise RuntimeError(f"Existing {name} has a different class or parent")
        return widget
    widget = UI.add_source_widget(
        blueprint, widget_class.static_class(), name, parent.get_name() if parent else "None"
    )
    if not widget or UI.find_source_widget_by_name(blueprint, name) != widget:
        raise RuntimeError(f"Could not add {name} to {blueprint.get_name()}")
    if widget.get_parent() != parent:
        raise RuntimeError(f"Unexpected parent for {name}")
    return widget


def size_box(blueprint, parent, name, width):
    box = ensure(blueprint, unreal.SizeBox, name, parent)
    box.set_width_override(width)
    box.set_height_override(32)
    slot = box.get_editor_property("slot")
    slot.set_vertical_alignment(V.V_ALIGN_CENTER)
    return box


def text_style(label, justification):
    font = label.get_editor_property("font")
    font.set_editor_property("size", 16)
    label.set_font(font)
    label.set_editor_property("justification", justification)
    label.set_text_overflow_policy(unreal.TextOverflowPolicy.ELLIPSIS)


def feed(blueprint):
    canvas = ensure(blueprint, unreal.CanvasPanel, "FeedCanvas")
    canvas.set_visibility(unreal.SlateVisibility.HIT_TEST_INVISIBLE)
    rows = ensure(blueprint, unreal.VerticalBox, "FeedRows", canvas)
    slot = rows.get_editor_property("slot")
    top_right = unreal.Vector2D(1, 0)
    slot.set_anchors(unreal.Anchors(minimum=top_right, maximum=top_right))
    slot.set_alignment(top_right)
    slot.set_position(unreal.Vector2D(-32, 32))
    slot.set_auto_size(True)
    assert slot.get_anchors().minimum == top_right
    assert slot.get_alignment() == top_right and slot.get_auto_size()
    assert slot.get_position() == unreal.Vector2D(-32, 32)
    return (rows,)


def row(blueprint):
    border = ensure(blueprint, unreal.Border, "RowBorder")
    border.set_padding(unreal.Margin(10, 4, 10, 4))
    border.set_brush_color(unreal.LinearColor(.025, .03, .04, .72))
    border.set_visibility(unreal.SlateVisibility.HIT_TEST_INVISIBLE)
    strip = ensure(blueprint, unreal.HorizontalBox, "RowContent", border)
    left = size_box(blueprint, strip, "KillerBox", 160)
    killer = ensure(blueprint, unreal.TextBlock, "KillerLabel", left)
    text_style(killer, unreal.TextJustify.LEFT)
    killer.get_editor_property("slot").set_vertical_alignment(V.V_ALIGN_CENTER)
    center = size_box(blueprint, strip, "WeaponBox", 96)
    overlay = ensure(blueprint, unreal.Overlay, "WeaponOverlay", center)
    scale = ensure(blueprint, unreal.ScaleBox, "WeaponScale", overlay)
    scale.set_stretch(unreal.Stretch.SCALE_TO_FIT)
    scale.get_editor_property("slot").set_horizontal_alignment(H.H_ALIGN_FILL)
    scale.get_editor_property("slot").set_vertical_alignment(V.V_ALIGN_FILL)
    image = ensure(blueprint, unreal.Image, "WeaponImage", scale)
    image.set_color_and_opacity(unreal.LinearColor(1, 1, 1, 1))
    image.set_visibility(unreal.SlateVisibility.HIDDEN)
    unknown = ensure(blueprint, unreal.TextBlock, "UnknownWeaponLabel", overlay)
    text_style(unknown, unreal.TextJustify.CENTER)
    unknown.set_text("?")
    unknown.set_color_and_opacity(unreal.SlateColor(specified_color=unreal.LinearColor(.78, .78, .78, 1)))
    unknown.get_editor_property("slot").set_horizontal_alignment(H.H_ALIGN_CENTER)
    unknown.get_editor_property("slot").set_vertical_alignment(V.V_ALIGN_CENTER)
    right = size_box(blueprint, strip, "VictimBox", 160)
    victim = ensure(blueprint, unreal.TextBlock, "VictimLabel", right)
    text_style(victim, unreal.TextJustify.RIGHT)
    victim.get_editor_property("slot").set_vertical_alignment(V.V_ALIGN_CENTER)
    assert [strip.get_child_at(i) for i in range(strip.get_children_count())] == [left, center, right]
    assert center.get_editor_property("width_override") == 96
    assert center.get_editor_property("height_override") == 32
    return killer, image, unknown, victim


def variable_status(widget, defaults):
    for name in ("bIsVariable", "is_variable"):
        try:
            return bool(widget.get_editor_property(name))
        except Exception:
            pass
    try:
        defaults.get_editor_property(widget.get_name())
        return True
    except Exception:
        return None


def apply():
    assets = unreal.get_editor_subsystem(unreal.EditorAssetSubsystem)
    library = unreal.BlueprintEditorLibrary
    targets = [
        (assets.load_asset(ROOT + name), build)
        for name, build in (("WBP_ObserverFeed", feed), ("WBP_ObserverFeedRow", row))
    ]
    if any(not isinstance(asset, unreal.WidgetBlueprint) for asset, _ in targets):
        raise RuntimeError("Both existing Observer Widget Blueprints must be available")
    for blueprint, build in targets:
        with unreal.ScopedEditorTransaction(f"Build {blueprint.get_name()} Designer") as transaction:
            blueprint.modify()
            try:
                widgets = build(blueprint)
                library.compile_blueprint(blueprint)
                generated = library.generated_class(blueprint)
                if not generated:
                    raise RuntimeError(f"Compile did not produce a class for {blueprint.get_name()}")
                defaults = unreal.get_default_object(generated)
                for widget in widgets:
                    unreal.log(f"{widget.get_name()} Is Variable: {variable_status(widget, defaults)}")
                if not assets.save_loaded_asset(blueprint, False):
                    raise RuntimeError(f"Save failed for {blueprint.get_name()}")
            except Exception:
                transaction.cancel()
                raise
        unreal.log(f"Saved {blueprint.get_path_name()}")


if __name__ == "__main__":
    apply()

