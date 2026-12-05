"""Generate local-only settings lifecycles for the two existing widgets.

The controller functions require nonreplicated references named ObserverSettingsButton
and ObserverControlPanel. The first function is called from the HUD tick sequence.
The second is called by the settings button. Both check current camera authorization.
"""
from observer_combat_graph import EXPORTS, blueprint, on_true, read_member, valid
from observer_control_navigation_graph import button_clicked
from observer_hud_capture_graph import assign, method
from observer_hud_scoreboard_graph import HUD_FOLDER, PC, SQ_PC, USER_WIDGET, WIDGET
from observer_roster_receiver_graph import targeted
from observer_transport_graph import Graph, script_class
from observer_weapon_source_graph import typed_cast

CONTROLLER = blueprint("BP_ObserverController")
BUTTON = "WBP_ObserverSettingsButton"
PANEL = "WBP_ObserverControlPanel"
INPUT_OWNER = "bObserverSettingsOwnsInput"
WIDGET_LIBRARY = script_class("UMG", "WidgetBlueprintLibrary")


def widget_class(name):
    return f"/Script/UMG.WidgetBlueprintGeneratedClass'{HUD_FOLDER}/{name}.{name}_C'"


def access(graph):
    """Check local ownership before querying the three native observer flags."""
    previous = None
    denied = []
    for i, (owner, name) in enumerate((
        (PC, "IsLocalController"), (SQ_PC, "IsAdmin"),
        (SQ_PC, "IsCameraMan"), (SQ_PC, "IsAdminCamera"),
    )):
        x = 260 * i
        flag = method(graph, "Settings" + name, x, 154, owner, name, None, "bool")
        branch = graph.branch("CheckSettings" + name, x, 0)
        flag.connect(branch["Condition"])
        if previous:
            previous["then"].connect(branch["execute"])
            denied.append(branch["else"])
        previous = branch
    return previous["then"], denied


def make_widget(graph, name, member, start, x, y, order):
    class_ref = widget_class(name)
    widget_path = f"{HUD_FOLDER}/{name}.{name}_C"
    create = graph.node("CreateWidget", "Create" + member, x, y)
    render = create.render
    create.render = lambda: render().replace(
        "/Script/BlueprintGraph.K2Node_CreateWidget", "/Script/UMGEditor.K2Node_CreateWidget", 1
    )
    create.exec_pair()
    create.pin("Class", "class", obj=USER_WIDGET, default_object=widget_path)
    controller = graph.node("Self", "OwnerOf" + member, x - 210, y + 145)
    controller.pin("self", "object", obj=PC, output=True).connect(
        create.pin("OwningPlayer", "object", obj=PC)
    )
    start.connect(create["execute"])
    widget = create.pin("ReturnValue", "object", obj=class_ref, output=True)
    stored = assign(graph, "Store" + member, x + 270, y, member, widget, obj=class_ref)
    create["then"].connect(stored["execute"])
    mounted = targeted(
        graph, "Mount" + member, x + 545, y, USER_WIDGET, "AddToViewport", widget, stored["then"]
    )
    mounted.pin("ZOrder", "int", default=str(order))


def build_open():
    graph = Graph()
    approved, _ = access(graph)
    panel = read_member(
        graph, "ExistingSettingsPanel", 1060, 180, "ObserverControlPanel", widget_class(PANEL)
    )["ObserverControlPanel"]
    present = valid(graph, "HasSettingsPanel", 1300, 180, panel)
    known = on_true(graph, "SettingsPanelExists", 1110, 0, approved, present)
    displayed = method(
        graph, "SettingsPanelIsDisplayed", 1570, 180, USER_WIDGET, "IsInViewport", panel, "bool"
    )
    gate = on_true(graph, "SettingsPanelOpen", 1570, 0, known["then"], displayed)
    # A closed panel can still be referenced. Reopen it to preserve its control state.
    mount = targeted(graph, "RemountControlPanel", 1830, 0, USER_WIDGET, "AddToViewport", panel, gate["else"])
    mount.pin("ZOrder", "int", default="21")
    make_widget(graph, PANEL, "ObserverControlPanel", known["else"], 1560, 420, 21)
    return graph.render()


def build_reconcile():
    graph = Graph()
    approved, unauthorized = access(graph)
    button = read_member(
        graph, "ExistingSettingsButton", 1070, 166, "ObserverSettingsButton", widget_class(BUTTON)
    )["ObserverSettingsButton"]
    button_present = valid(graph, "HasSettingsButton", 1330, 166, button)
    mount = on_true(graph, "SettingsButtonMounted", 1110, 0, approved, button_present)
    make_widget(graph, BUTTON, "ObserverSettingsButton", mount["else"], 1480, 0, 20)

    # All denied camera roles reach the same cleanup. The nonlocal path never touches UI.
    denied = graph.node("ExecutionSequence", "RemoveSettingsWidgets", 1130, 480)
    cleanup = denied.pin("execute", "exec")
    for rejected in unauthorized:
        rejected.connect(cleanup)
    for index, (member, name) in enumerate((
        ("ObserverSettingsButton", BUTTON), ("ObserverControlPanel", PANEL),
    )):
        y = 480 + index * 350
        holder = read_member(graph, "Cleanup" + member, 1340, y + 155, member, widget_class(name))[member]
        present = valid(graph, "CanRemove" + member, 1580, y + 155, holder)
        start = denied.pin(f"then_{index}", "exec", output=True)
        check = on_true(graph, "RemoveExisting" + member, 1580, y, start, present)
        remove = targeted(graph, "Unmount" + member, 1850, y, WIDGET, "RemoveFromParent", holder, check["then"])
        clear = assign(graph, "Forget" + member, 2120, y, member, obj=widget_class(name))
        remove["then"].connect(clear["execute"])
    return graph.render()


def build_click():
    graph = Graph()
    clicked = button_clicked(graph, "OpenObserverSettings", "OpenSettingsButton", 0, 0, 0, BUTTON)
    owner = method(graph, "SettingsButtonOwner", 0, 145, USER_WIDGET, "GetOwningPlayer", None, "object", PC)
    cast = typed_cast(graph, "SettingsOwnerController", 360, 0, CONTROLLER, "AsBP Observer Controller", owner, clicked)
    targeted(
        graph, "OpenSettingsForOwner", 680, 0, CONTROLLER, "OpenObserverSettings",
        cast["AsBP Observer Controller"], cast["then"],
    )
    return graph.render()


def build_input():
    """Leave input alone when the camera already provides a visible cursor."""
    graph = Graph()
    local = method(graph, "SettingsInputLocalController", 0, 140, PC, "IsLocalController", None, "bool")
    local_only = graph.branch("SettingsInputLocalOnly", 0, 0)
    local.connect(local_only["Condition"])
    panel = read_member(
        graph, "SettingsInputPanel", 255, 165, "ObserverControlPanel", widget_class(PANEL)
    )["ObserverControlPanel"]
    valid_panel = valid(graph, "SettingsInputPanelValid", 535, 165, panel)
    exists = on_true(graph, "SettingsInputHasPanel", 270, 0, local_only["then"], valid_panel)
    visible = method(graph, "SettingsInputPanelVisible", 800, 165, USER_WIDGET, "IsInViewport", panel, "bool")
    displayed = on_true(graph, "SettingsInputPanelDisplayed", 805, 0, exists["then"], visible)

    owned = read_member(graph, "SettingsInputOwned", 805, 620, INPUT_OWNER, None, category="bool")[INPUT_OWNER]
    release = on_true(graph, "SettingsInputNeedsRestore", 1080, 500, exists["else"], owned)
    displayed["else"].connect(release["execute"])
    controller = graph.node("Self", "SettingsInputController", 1340, 300)
    self_controller = controller.pin("self", "object", obj=PC, output=True)
    cursor = read_member(
        graph, "SettingsInputCursor", 1080, 145, "bShowMouseCursor", None, PC, category="bool"
    )
    self_controller.connect(cursor["self"])
    use_cursor = on_true(
        graph, "SettingsInputCursorAlreadyVisible", 1080, 0, displayed["then"], cursor["bShowMouseCursor"]
    )

    for acquire, (branch, mode, y) in enumerate((
        (release["then"], "SetInputMode_GameOnly", 500),
        (use_cursor["else"], "SetInputMode_GameAndUIEx", 0),
    )):
        name = "Acquire" if acquire else "Release"
        setting = graph.function("SettingsInput" + name, 1720, y, WIDGET_LIBRARY, mode)
        self_controller.connect(setting.pin("PlayerController", "object", obj=PC))
        setting.pin("bFlushInput", "bool", default="false")
        if acquire:
            panel.connect(setting.pin("InWidgetToFocus", "object", obj=WIDGET))
            setting.pin("bHideCursorDuringCapture", "bool", default="false")
        cursor_write = graph.node(
            "VariableSet", "SettingsCursor" + name, 1450, y,
            f'VariableReference=(MemberParent="{PC}",MemberName="bShowMouseCursor")',
        )
        cursor_write.exec_pair()
        self_controller.connect(cursor_write.pin("self", "object", obj=PC))
        cursor_write.pin("bShowMouseCursor", "bool", default=str(bool(acquire)).lower())
        branch.connect(cursor_write["execute"])
        cursor_write["then"].connect(setting["execute"])
        own = assign(graph, "SettingsInputRecord" + name, 2040, y, INPUT_OWNER, category="bool")
        own[INPUT_OWNER].default = str(bool(acquire)).lower()
        setting["then"].connect(own["execute"])
    return graph.render()


def build():
    for name, fragment in (
        ("BP_ObserverController.OpenObserverSettings", build_open()),
        ("BP_ObserverController.ReconcileObserverSettings", build_reconcile()),
        ("BP_ObserverController.ReconcileObserverSettingsInput", build_input()),
        (BUTTON + ".Open", build_click()),
    ):
        (EXPORTS / (name + ".import.txt")).write_text(fragment, encoding="utf-8")


if __name__ == "__main__":
    build()
