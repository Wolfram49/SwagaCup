"""Generate the owner-only roster snapshot transport for BP_ObserverController."""
from observer_combat_graph import EXPORTS, MATH, OBJECT, SYSTEM, authority, bool_func, custom_event, on_true
from observer_hud_capture_graph import method
from observer_hud_scoreboard_graph import SQ_PC
from observer_transport_graph import Graph, script_class

ASSET = "BP_ObserverController"
SNAPSHOT = "ObserverRosterSnapshot"
CLEANUP = "ClearUnauthorizedRosterSnapshot"
MAX_FIELDS = 84  # 2 teams x 6 players x 7 ordered strings
ARRAY_LIB = script_class("Engine", "KismetArrayLibrary")


def size(graph, label, x, y, packet):
    count = graph.function(label, x, y, ARRAY_LIB, "Array_Length", pure=True, kind="CallArrayFunction")
    packet.connect(count.pin("TargetArray", "string", container="Array", reference=True))
    return count.pin("ReturnValue", "int", output=True)


def write(graph, label, x, y, start, packet):
    node = graph.node("VariableSet", label, x, y,
                      f'VariableReference=(MemberName="{SNAPSHOT}",bSelfContext=True)')
    node.exec_pair()
    packet.connect(node.pin(SNAPSHOT, "string", container="Array"))
    node.pin("Output_Get", "string", container="Array", output=True)
    start.connect(node["execute"])
    return node


def timer(graph, label, x, y, member):
    node = graph.function(label, x, y, SYSTEM, member)
    context = graph.node("Self", label + "Context", x-170, y+125)
    context.pin("self", "object", obj=SQ_PC, output=True).connect(node.pin("Object", "object", obj=OBJECT))
    node.pin("FunctionName", "string", default=CLEANUP)
    return node


def build():
    graph = Graph()
    event = graph.node("CustomEvent", "PublishObserverRosterSnapshot", 0, 9020,
                       'CustomFunctionName="PublishObserverRosterSnapshot"',
                       'CustomProperties UserDefinedPin (PinName="Fields",PinType=(PinCategory="string",ContainerType=Array),DesiredPinDirection=EGPD_Output)')
    event.pin("OutputDelegate", "delegate", output=True)
    fields = event.pin("Fields", "string", container="Array", output=True)
    server = authority(graph, "RosterPublish", 290, 9020, event.pin("then", "exec", output=True))
    admin, camera_role, in_camera = [
        method(graph, f"Roster{name}", 470 + index * 210, 9240, SQ_PC, name, None, "bool")
        for index, name in enumerate(("IsAdmin", "IsCameraMan", "IsAdminCamera"))
    ]
    role = bool_func(graph, "RosterObserverRole", 1100, 9250, "BooleanAND", admin, camera_role)
    allowed = bool_func(graph, "RosterObserverActive", 1330, 9250, "BooleanAND", role, in_camera)
    gate = on_true(graph, "AuthorizeRosterPublish", 1550, 9020, server["then"], allowed)
    count = size(graph, "IncomingRosterFields", 1400, 9460, fields)
    bounded = graph.function("RosterPacketIsBounded", 1640, 9450, MATH, "LessEqual_IntInt", pure=True)
    count.connect(bounded.pin("A", "int"))
    bounded.pin("B", "int", default=str(MAX_FIELDS))
    valid_size = on_true(graph, "RosterPacketFits", 1890, 9020, gate["then"],
                         bounded.pin("ReturnValue", "bool", output=True))
    stored = write(graph, "StoreRosterSnapshot", 2160, 9020, valid_size["then"], fields)
    start = timer(graph, "MonitorRosterAuthorization", 2490, 9020, "K2_SetTimer")
    stored["then"].connect(start["execute"])
    start.pin("Time", "real", subcategory="float", default="0.25")
    start.pin("bLooping", "bool", default="true")
    start.pin("bMaxOncePerFrame", "bool", default="true")
    start.pin("InitialStartDelay", "real", subcategory="float", default="0.0")
    start.pin("InitialStartDelayVariance", "real", subcategory="float", default="0.0")

    # Keep each fragment additive so the existing RefreshObserverFeed references stay intact.
    cleanup = custom_event(graph, CLEANUP, 0, 9660, [])
    cleanup_server = authority(graph, "RosterCleanup", 270, 9660, cleanup["then"])
    check = on_true(graph, "StillAuthorizedForRoster", 1310, 9660, cleanup_server["then"], allowed)
    previous = graph.node("VariableGet", "ReadPriorRoster", 1200, 9900,
                          f'VariableReference=(MemberName="{SNAPSHOT}",bSelfContext=True)')
    remaining = size(graph, "RosterCleanupCount", 1450, 9900,
                     previous.pin(SNAPSHOT, "string", container="Array", output=True))
    nonempty = graph.function("HasRosterToClear", 1740, 9900, MATH, "Greater_IntInt", pure=True)
    remaining.connect(nonempty.pin("A", "int"))
    nonempty.pin("B", "int", default="0")
    clear_gate = on_true(graph, "ClearRosterOnUnauthorized", 1760, 9660,
                         check["else"], nonempty.pin("ReturnValue", "bool", output=True))
    empty = graph.node("MakeArray", "EmptyRosterSnapshot", 2000, 9880, "NumInputs=0")
    cleared = write(graph, "ClearRosterSnapshot", 2250, 9660, clear_gate["then"],
                    empty.pin("Array", "string", container="Array", output=True))
    stop = timer(graph, "StopRosterAuthorizationMonitor", 2520, 9660, "K2_ClearTimer")
    cleared["then"].connect(stop["execute"])
    clear_gate["else"].connect(stop["execute"])
    path = EXPORTS / (ASSET + ".RosterPublishAndCleanup.import.txt")
    path.write_text(graph.render(), encoding="utf-8")


if __name__ == "__main__":
    build()
