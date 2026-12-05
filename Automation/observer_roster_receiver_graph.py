"""Generate a local roster receiver for the owner-only snapshot."""
from observer_combat_graph import EXPORTS, MATH, blueprint, bool_func, custom_event, on_true, read_member, valid
from observer_hud_capture_graph import assign, method
from observer_hud_scoreboard_graph import PC, SQ_PC, USER_WIDGET, string_to_text
from observer_roster_decode_graph import PANEL_CLASS
from observer_roster_presentation_graph import LINEAR_COLOR, WIDGET
from observer_roster_transport_graph import SNAPSHOT, size
from observer_transport_graph import Graph

ASSET = "BP_ObserverController"
PANEL_PATH = "/SwagaCup/ObserverHUD/Widgets/WBP_ObserverTeamRoster.WBP_ObserverTeamRoster_C"


def targeted(g, label, x, y, owner, member, target, start):
    op = g.function(label, x, y, owner, member)
    op["self"].hidden = False
    target.connect(op["self"])
    start.connect(op["execute"])
    return op


def apply(g, stem, x, y, number, panel, start, snapshot):
    header = targeted(g, stem+"Header", x, y, PANEL_CLASS, "SetRosterHeader", panel, start)
    string_to_text(g, stem+"Title", x-140, y+135, default=f"TEAM {number}").connect(header.pin("TeamLabel", "text"))
    header.pin("HeaderCounts", "text")
    header.pin("RosterTotals", "text")
    color = "(R=0.02624,G=0.40198,B=1.0,A=1.0)" if number == 1 else "(R=1.0,G=0.05951,B=0.09084,A=1.0)"
    header.pin("Accent", "struct", obj=LINEAR_COLOR, default=color)
    notify = targeted(g, stem+"Fields", x+280, y, PANEL_CLASS, "ApplyRosterFields", panel, header["then"])
    snapshot.connect(notify.pin("Fields", "string", container="Array"))
    notify.pin("Team", "string", default=str(number))


def team(g, sequence, hide, number, snapshot):
    stem = "TeamOne" if number == 1 else "TeamTwo"
    var = "Observer" + stem + "Roster"
    y = 11400 + (number-1)*900
    panel = read_member(g, stem+"ExistingRoster", 230, y+230, var, PANEL_CLASS)[var]
    known = valid(g, stem+"ValidRoster", 480, y+210, panel)
    show_gate = on_true(g, stem+"UseExistingRoster", 695, y, sequence, known)
    apply(g, stem+"Update", 1040, y, number, panel, show_gate["then"], snapshot)
    create = g.node("CreateWidget", stem+"CreateRoster", 950, y+320)
    render = create.render
    create.render = lambda: render().replace("/Script/BlueprintGraph.K2Node_CreateWidget",
                                             "/Script/UMGEditor.K2Node_CreateWidget", 1)
    create.exec_pair()
    create.pin("Class", "class", obj=USER_WIDGET, default_object=PANEL_PATH)
    own = g.node("Self", stem+"RosterOwner", 740, y+500)
    own.pin("self", "object", obj=PC, output=True).connect(create.pin("OwningPlayer", "object", obj=PC))
    show_gate["else"].connect(create["execute"])
    new_panel = create.pin("ReturnValue", "object", obj=PANEL_CLASS, output=True)
    stored = assign(g, stem+"StoreRoster", 1210, y+320, var, new_panel, obj=PANEL_CLASS)
    create["then"].connect(stored["execute"])
    add = targeted(g, stem+"AddRosterViewport", 1460, y+320, USER_WIDGET, "AddToViewport", new_panel, stored["then"])
    add.pin("ZOrder", "int", default="5")
    side = "Left" if number == 1 else "Right"
    place = targeted(g, stem+"PositionRoster", 1710, y+320, PANEL_CLASS, "PlaceRosterBottom"+side, new_panel, add["then"])
    apply(g, stem+"Initialize", 1990, y+320, number, new_panel, place["then"], snapshot)

    hide_gate = on_true(g, stem+"RemoveRosterIfPresent", 670, y+700, hide, known)
    remove = targeted(g, stem+"RemoveRoster", 980, y+700, WIDGET, "RemoveFromParent", panel, hide_gate["then"])
    reset = assign(g, stem+"ForgetRoster", 1240, y+700, var, obj=PANEL_CLASS)
    remove["then"].connect(reset["execute"])


def split(g, label, x, y, start):
    n = g.node("ExecutionSequence", label, x, y)
    start.connect(n.pin("execute", "exec"))
    return [n.pin("then_"+str(i), "exec", output=True) for i in range(2)]


def build_mount_reconciliation():
    """Retry a missed RepNotify mount when the local camera becomes ready.

    Connect the fragment's local branch to the independent widget refresh
    sequence. The replicated snapshot remains the only source of roster data.
    """
    graph = Graph()
    local = method(graph, "RosterMountLocal", 0, 210, PC, "IsLocalController", None, "bool")
    only_local = graph.branch("RosterMountLocalOnly", 0, 0)
    local.connect(only_local["Condition"])

    admin = method(graph, "RosterMountAdmin", 256, 160, SQ_PC, "IsAdmin", None, "bool")
    camera_man = method(graph, "RosterMountCameraMan", 256, 272, SQ_PC, "IsCameraMan", None, "bool")
    camera = method(graph, "RosterMountInCamera", 256, 384, SQ_PC, "IsAdminCamera", None, "bool")
    role = bool_func(graph, "RosterMountAuthorizedRole", 544, 180, "BooleanAND", admin, camera_man)
    authorized = bool_func(graph, "RosterMountAuthorizedCamera", 768, 180, "BooleanAND", role, camera)
    snapshot = read_member(
        graph, "RosterMountSnapshot", 256, 520, SNAPSHOT, None,
        category="string", container="Array",
    )[SNAPSHOT]
    count = size(graph, "RosterMountSnapshotCount", 512, 520, snapshot)
    has_rows = graph.function("RosterMountHasRows", 768, 480, MATH, "Greater_IntInt", pure=True)
    count.connect(has_rows.pin("A", "int"))
    has_rows.pin("B", "int", default="0")
    desired = bool_func(
        graph, "RosterMountDesired", 1016, 180, "BooleanAND",
        authorized, has_rows.pin("ReturnValue", "bool", output=True),
    )
    panels = []
    for offset, team_name in enumerate(("One", "Two")):
        key = f"ObserverTeam{team_name}Roster"
        y = 660 + 120 * offset
        widget = read_member(graph, f"RosterMount{team_name}Panel", 256, y, key, PANEL_CLASS)[key]
        panels.append(valid(graph, f"RosterMount{team_name}Valid", 560, y, widget))
    both = bool_func(graph, "RosterMountBothPanels", 816, 660, "BooleanAND", *panels)
    either = bool_func(graph, "RosterMountAnyPanel", 816, 800, "BooleanOR", *panels)
    state = on_true(graph, "RosterMountShouldDisplay", 1264, 0, only_local["then"], desired)
    mounted = on_true(graph, "RosterMountAlreadyDisplayed", 1520, 0, state["then"], both)
    stale = on_true(graph, "RosterMountShouldRemove", 1520, 336, state["else"], either)
    for label, y, start in (
        ("Mount", 0, mounted["else"]),
        ("Unmount", 336, stale["then"]),
    ):
        refresh = graph.function(f"Roster{label}Refresh", 1792, y, blueprint(ASSET), "RefreshObserverRosters")
        start.connect(refresh["execute"])
    return graph.render()


def build():
    g = Graph()
    event = custom_event(g, "RefreshObserverRosters", -370, 11000, [])
    flags = [method(g, f"RosterClient{name}", -380+220*i, 11230, owner, name, None, "bool")
             for i,(owner,name) in enumerate(((PC,"IsLocalController"),(SQ_PC,"IsAdmin"),
                                             (SQ_PC,"IsCameraMan"),(SQ_PC,"IsAdminCamera")))]
    local = on_true(g, "RosterLocalOnly", -95, 11000, event["then"], flags[0])
    group = bool_func(g, "RosterLocalRole", 550, 11200, "BooleanAND", flags[1], flags[2])
    camera = bool_func(g, "RosterLocalInCamera", 790, 11200, "BooleanAND", group, flags[3])
    snapshot = read_member(g, "RosterClientSnapshot", -70, 11400, SNAPSHOT, None, category="string", container="Array")[SNAPSHOT]
    count = size(g, "RosterClientFieldCount", 240, 11440, snapshot)
    some = g.function("RosterClientHasRows", 500, 11430, MATH, "Greater_IntInt", pure=True)
    count.connect(some.pin("A", "int"))
    some.pin("B", "int", default="0")
    ready = bool_func(g, "RosterClientReady", 1050, 11200, "BooleanAND", camera, some.pin("ReturnValue", "bool", output=True))
    display = on_true(g, "RosterClientCanDisplay", 1280, 11000, local["then"], ready)
    show = split(g, "RefreshBothRosters", 1520, 11000, display["then"])
    hide = split(g, "HideBothRosters", 1520, 11145, display["else"])
    for i in range(2):
        team(g, show[i], hide[i], i+1, snapshot)
    (EXPORTS / (ASSET + ".RosterReceiver.import.txt")).write_text(g.render(), encoding="utf-8")
    (EXPORTS / (ASSET + ".RosterMount.import.txt")).write_text(
        build_mount_reconciliation(), encoding="utf-8"
    )


if __name__ == "__main__":
    build()
