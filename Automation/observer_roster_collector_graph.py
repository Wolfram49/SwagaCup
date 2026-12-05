"""Generate the authority-only collector for live Observer roster records."""
from observer_combat_graph import EXPORTS, MATH, OBJECT, SYSTEM, authority, bool_func, custom_event, game_actor, loop, on_true, read_member, valid
from observer_hud_capture_graph import assign, method
from observer_hud_scoreboard_graph import SQ_PC, STRING_LIBRARY
from observer_roster_transport_graph import ARRAY_LIB
from observer_transport_graph import Graph, script_class
from observer_weapon_source_graph import typed_cast

ASSET = "BP_ObserverController"
PC = script_class("Engine", "Controller")
PS = script_class("Engine", "PlayerState")
SQ_PS = script_class("Squad", "SQPlayerState")
SOLDIER = script_class("Squad", "SQSoldier")
ROLE = script_class("Squad", "SQRoleSettings")
FIELDS = "ObserverRosterBuildFields"
STATUS = "ObserverRosterBuildStatus"
COUNTS = ("ObserverRosterTeamOneCount", "ObserverRosterTeamTwoCount")


def literal_or_link(pin, value):
    if isinstance(value, str):
        pin.default = value
    else:
        value.connect(pin)


def binary(graph, label, member, left, right, result="int"):
    node = graph.function(label, 0, 0, MATH, member, pure=True)
    left.connect(node.pin("A", "int"))
    literal_or_link(node.pin("B", "int"), right)
    return node.pin("ReturnValue", result, output=True)


def select(graph, label, member, kind, condition, a, b):
    node = graph.function(label, 0, 0, MATH, member, pure=True)
    condition.connect(node.pin("bPickA", "bool"))
    literal_or_link(node.pin("A", kind), a)
    literal_or_link(node.pin("B", kind), b)
    return node.pin("ReturnValue", kind, output=True)


def number_string(graph, label, value):
    node = graph.function(label, 0, 0, STRING_LIBRARY, "Conv_IntToString", pure=True)
    value.connect(node.pin("InInt", "int"))
    return node.pin("ReturnValue", "string", output=True)


def array(graph, label, member, target, start, value=None):
    node = graph.function(label, 0, 0, ARRAY_LIB, member, kind="CallArrayFunction")
    target.connect(node.pin("TargetArray", "string", container="Array", reference=True))
    start.connect(node["execute"])
    if value is not None:
        literal_or_link(node.pin("NewItem", "string", reference=True), value)
        node.pin("ReturnValue", "int", output=True)
    return node["then"]


def role_fallback(graph, current=None, state=None):
    deploy = graph.function("CollectedDeployRole", 0, 180, SQ_PS, "GetDeployRole", pure=True)
    deploy["self"].hidden = False
    if state is not None:
        state.connect(deploy["self"])
    candidate = deploy.pin("ReturnValue", "object", obj=ROLE, output=True)
    check = graph.function("HasCurrentRosterRole", 190, 0, SYSTEM, "IsValid", pure=True)
    current_input = check.pin("Object", "object", obj=OBJECT)
    choose = graph.function("SelectRosterRole", 400, 120, MATH, "SelectObject", pure=True)
    preferred = choose.pin("A", "object", obj=OBJECT)
    if current is not None:
        current.connect(current_input)
        current.connect(preferred)
    candidate.connect(choose.pin("B", "object", obj=OBJECT))
    check.pin("ReturnValue", "bool", output=True).connect(choose.pin("bSelectA", "bool"))
    return choose.pin("ReturnValue", "object", obj=OBJECT, output=True)


def build():
    g = Graph()
    event = custom_event(g, "CollectObserverRosterSnapshot", 0, 0, [])
    server = authority(g, "CollectRoster", 0, 0, event["then"])
    admin, camera, active = (method(g, "Collector"+name, 0, 0, SQ_PC, name, None, "bool")
                             for name in ("IsAdmin", "IsCameraMan", "IsAdminCamera"))
    eligible = bool_func(g, "CollectorRole", 0, 0, "BooleanAND", admin, camera)
    eligible = bool_func(g, "CollectorActive", 0, 0, "BooleanAND", eligible, active)
    gate = on_true(g, "CollectForAuthorizedObserver", 0, 0, server["then"], eligible)
    packet = read_member(g, "BuildRosterFields", 0, 0, FIELDS, None, category="string", container="Array")[FIELDS]
    start = array(g, "ResetRosterBuild", "Array_Clear", packet, gate["then"])
    for count in COUNTS:
        reset = assign(g, "Reset"+count, 0, 0, count, category="int")
        reset[count].default = "0"
        start.connect(reset["execute"])
        start = reset["then"]
    search = game_actor(g, "FindRosterControllers", 0, 0, "GetAllActorsOfClass", ASSET, True)
    start.connect(search["execute"])
    ctrl_class = search["OutActors"].obj
    players = loop(g, "VisitRosterControllers", 0, 0, ctrl_class)
    search["then"].connect(players["Exec"])
    search["OutActors"].connect(players["Array"])
    publish = g.function("PublishCollectedRoster", 0, 0, ctrl_class, "PublishObserverRosterSnapshot")
    players["Completed"].connect(publish["execute"])
    packet.connect(publish.pin("Fields", "string", container="Array"))
    array(g, "ReleaseRosterBuildFields", "Array_Clear", packet, publish["then"])
    player = players["Array Element"]
    in_camera = method(g, "CollectedControllerIsObserver", 0, 0, SQ_PC, "IsAdminCamera", player, "bool")
    skip = on_true(g, "IgnoreSpectators", 0, 0, players["LoopBody"], in_camera)
    team = method(g, "CollectedTeam", 0, 0, SQ_PC, "GetTeamId", player, "int")
    one = binary(g, "CollectedTeamOne", "EqualEqual_IntInt", team, "1", "bool")
    two = binary(g, "CollectedTeamTwo", "EqualEqual_IntInt", team, "2", "bool")
    playable = bool_func(g, "CollectedPlayableTeam", 0, 0, "BooleanOR", one, two)
    team_gate = on_true(g, "CollectPlayableTeam", 0, 0, skip["else"], playable)
    count_one, count_two = [read_member(g, "Read"+count, 0, 0, count, None, category="int")[count] for count in COUNTS]
    count = select(g, "CollectedTeamSize", "SelectInt", "int", one, count_one, count_two)
    room = binary(g, "CollectedTeamHasRoom", "Less_IntInt", count, "6", "bool")
    cap = on_true(g, "CollectAtMostSix", 0, 0, team_gate["then"], room)
    player_state = read_member(g, "CollectedPlayerState", 0, 0, "PlayerState", PS, PC)
    player.connect(player_state["self"])
    cast = typed_cast(g, "CollectedSquadState", 0, 0, SQ_PS, "AsSQPlayerState", player_state["PlayerState"], cap["then"])
    state = cast["AsSQPlayerState"]
    soldier = method(g, "CollectedSoldier", 0, 0, SQ_PC, "GetSoldier", player, "object", SOLDIER)
    reset = assign(g, "UnknownRosterStatus", 0, 0, STATUS, category="string")
    reset[STATUS].default = "UNKNOWN"
    cast["then"].connect(reset["execute"])
    seq = g.node("ExecutionSequence", "ResolveThenAppendRosterStatus", 0, 0)
    reset["then"].connect(seq.pin("execute", "exec"))
    good = on_true(g, "CollectedHasSoldier", 0, 0, seq.pin("then_0", "exec", output=True),
                   valid(g, "CollectedValidSoldier", 0, 0, soldier))
    alive = method(g, "CollectedAlive", 0, 0, SOLDIER, "IsSoldierAlive", soldier, "bool")
    wounded_node = read_member(g, "CollectedWounded", 0, 0, "bIsWounded", None, SOLDIER, category="bool")
    soldier.connect(wounded_node["self"])
    ordinary = select(g, "CollectedAliveOrDead", "SelectString", "string", alive, "ALIVE", "DEAD")
    status = select(g, "CollectedWoundStatus", "SelectString", "string", wounded_node["bIsWounded"], "WOUNDED", ordinary)
    resolve = assign(g, "ResolvedRosterStatus", 0, 0, STATUS, status, "string")
    good["then"].connect(resolve["execute"])
    status = read_member(g, "ReadResolvedRosterStatus", 0, 0, STATUS, None, category="string")[STATUS]
    role = method(g, "CollectedCurrentRole", 0, 0, SQ_PS, "GetCurrentRole", state, "object", ROLE)
    path = g.function("CollectedRolePath", 0, 0, SYSTEM, "GetPathName", pure=True)
    role_fallback(g, role, state).connect(path.pin("Object", "object", obj=OBJECT))
    pending_revives = g.function("UnverifiedRevives", 0, 0, SYSTEM, "MakeLiteralString", pure=True)
    pending_revives.pin("Value", "string", default="")
    values = (
        number_string(g, "CollectedTeamString", team),
        method(g, "CollectedPlayerName", 0, 0, PS, "GetPlayerName", state, "string"),
        status,
        number_string(g, "CollectedKills", method(g, "ReadRosterKills", 0, 0, SQ_PS, "GetNumKills", state, "int")),
        number_string(g, "CollectedDeaths", method(g, "ReadRosterDeaths", 0, 0, SQ_PS, "GetNumDeaths", state, "int")),
        pending_revives.pin("ReturnValue", "string", output=True),
        path.pin("ReturnValue", "string", output=True),
    )
    start = seq.pin("then_1", "exec", output=True)
    for index, value in enumerate(values):
        start = array(g, f"AppendRosterField{index}", "Array_Add", packet, start, value)
    side = on_true(g, "IncrementRosterTeam", 0, 0, start, one)
    for key, previous, route in zip(COUNTS, (count_one, count_two), ("then", "else")):
        increment = binary(g, "Increment"+key, "Add_IntInt", previous, "1")
        update = assign(g, "Store"+key, 0, 0, key, increment, "int")
        side[route].connect(update["execute"])
    for index, node in enumerate(g.nodes):
        node.x = (index % 10) * 315
        node.y = (index // 10) * 245
    (EXPORTS / (ASSET + ".RosterCollector.import.txt")).write_text(g.render(), encoding="utf-8")


if __name__ == "__main__":
    build()
    fragment = Graph()
    role_fallback(fragment)
    (EXPORTS / (ASSET + ".RosterRoleFallback.import.txt")).write_text(fragment.render(), encoding="utf-8")
