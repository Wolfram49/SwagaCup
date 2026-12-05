"""Build the match scoreboard and attach it to the existing observer lifecycle."""
from observer_combat_graph import (
    GAMEPLAY, MATH, OBJECT, SYSTEM, blueprint, bool_func, custom_event, on_true, read_member,
    store, valid,
)
from observer_revive_graph import setter
from observer_transport_graph import Graph, script_class
from observer_weapon_source_graph import typed_cast

HUD_FOLDER = "/SwagaCup/ObserverHUD/Widgets"
SCOREBOARD = f"{HUD_FOLDER}/WBP_ObserverScoreboard.WBP_ObserverScoreboard_C"
SCOREBOARD_CLASS = f"/Script/UMG.WidgetBlueprintGeneratedClass'{SCOREBOARD}'"
USER_WIDGET = script_class("UMG", "UserWidget")
WIDGET = script_class("UMG", "Widget")
TEXT = script_class("UMG", "TextBlock")
IMAGE = script_class("UMG", "Image")
TEXTURE = script_class("Engine", "Texture2D")
SQ_STATE = script_class("Squad", "SQGameState")
SQ_TEAM = script_class("Squad", "SQTeamState")
SQ_FACTION = script_class("Squad", "SQFaction")
SQ_PC = script_class("Squad", "SQPlayerController")
PC = script_class("Engine", "PlayerController")
BASE_STATE = script_class("Engine", "GameStateBase")
TIMESPAN = "/Script/CoreUObject.ScriptStruct'/Script/CoreUObject.Timespan'"
TEXT_LIBRARY = script_class("Engine", "KismetTextLibrary")
STRING_LIBRARY = script_class("Engine", "KismetStringLibrary")
SCOREBOARD_VAR = "ObserverScoreboard"
REFRESH = "RefreshMatchScoreboard"


def lifecycle_event(g, member, x, y):
    n = g.node("Event", member, x, y,
               f'EventReference=(MemberParent="{USER_WIDGET}",MemberName="{member}")',
               "bOverrideFunction=True")
    n.pin("OutputDelegate", "delegate", output=True)
    return n.pin("then", "exec", output=True)


def target(g, label, y, event):
    timer = g.function(label, 245, y, SYSTEM, event)
    g_self = g.node("Self", label+"Self", 0, y+125)
    g_self.pin("self", "object", obj=USER_WIDGET, output=True).connect(timer.pin("Object", "object", obj=OBJECT))
    timer.pin("FunctionName", "string", default=REFRESH)
    return timer


def string_to_text(g, label, x, y, value=None, default=None):
    node = g.function(label, x, y, TEXT_LIBRARY, "Conv_StringToText", pure=True)
    pin = node.pin("InString", "string", default=default)
    if value:
        value.connect(pin)
    return node.pin("ReturnValue", "text", output=True)


def int_to_text(g, label, x, y, integer):
    conv = g.function(label, x, y, TEXT_LIBRARY, "Conv_IntToText", pure=True)
    integer.connect(conv.pin("Value", "int"))
    conv.pin("bAlwaysSign", "bool", default="false")
    conv.pin("bUseGrouping", "bool", default="false")
    conv.pin("MinimumIntegralDigits", "int", default="1")
    conv.pin("MaximumIntegralDigits", "int", default="324")
    return conv.pin("ReturnValue", "text", output=True)


def fmt_clock(g, state):
    timer = g.function("NativeClock", 1650, 1250, SQ_STATE, "GetRemainingTimeSpan", pure=True)
    timer["self"].hidden = False
    state.connect(timer["self"])
    duration = timer.pin("ReturnValue", "struct", obj=TIMESPAN, output=True)
    parts = []
    for i, member in enumerate(("GetHours", "GetMinutes", "GetSeconds")):
        native = g.function(member, 1900, 1200+i*165, MATH, member, pure=True)
        duration.connect(native.pin("A", "struct", obj=TIMESPAN))
        number = native.pin("ReturnValue", "int", output=True)
        txt = int_to_text(g, "ClockDigits"+str(i), 2370, 1220+i*220, number)
        txt.node["MinimumIntegralDigits"].default = "2"
        convert = g.function("StringDigits"+str(i), 2620, 1220+i*220, TEXT_LIBRARY, "Conv_TextToString", pure=True)
        txt.connect(convert.pin("InText", "text"))
        parts.append(convert.pin("ReturnValue", "string", output=True))
    clock = parts[0]
    for i, value in enumerate(parts[1:]):
        label = g.function("ClockSeparator"+str(i), 2840+i*460, 1200, STRING_LIBRARY, "Concat_StrStr", pure=True)
        clock.connect(label.pin("A", "string"))
        label.pin("B", "string", default=":")
        joined = g.function("JoinClockDigits"+str(i), 3070+i*460, 1200, STRING_LIBRARY, "Concat_StrStr", pure=True)
        label.pin("ReturnValue", "string", output=True).connect(joined.pin("A", "string"))
        value.connect(joined.pin("B", "string"))
        clock = joined.pin("ReturnValue", "string", output=True)
    return string_to_text(g, "ClockText", 3770, 1200, clock)


def team_nodes(g, start, state, team, y):
    stem = f"Team{team}"
    get_team = g.function(stem+"State", 860, y+130, SQ_STATE, "TryGetTeamState", pure=True)
    get_team["self"].hidden = False
    state.connect(get_team["self"])
    get_team.pin("TeamId", "int", default=str(team))
    team_state = get_team.pin("OutTeamState", "object", obj=SQ_TEAM, output=True)
    present = on_true(g, stem+"Ready", 1100, y, start, get_team.pin("ReturnValue", "bool", output=True))
    tickets = read_member(g, stem+"RealTickets", 1110, y+280, "Tickets", None, SQ_TEAM, category="int")
    team_state.connect(tickets["self"])
    ticket_text = int_to_text(g, stem+"TicketDigits", 1360, y+220, tickets["Tickets"])
    ticket_label = read_member(g, stem+"TicketLabel", 1340, y+130, stem+"Tickets", TEXT)[stem+"Tickets"]
    display = setter(g, stem+"UpdateTicketLabel", 1600, y, TEXT, "SetText", ticket_label, present["then"])
    ticket_text.connect(display.pin("InText", "text"))
    get_name = g.function(stem+"FactionName", 1650, y+245, SQ_TEAM, "GetFactionDisplayName", pure=True)
    get_name["self"].hidden = False
    team_state.connect(get_name["self"])
    name = string_to_text(g, stem+"FactionNameText", 1890, y+245, get_name.pin("ReturnValue", "string", output=True))
    name_label = read_member(g, stem+"NameLabel", 1650, y+150, stem+"Name", TEXT)[stem+"Name"]
    display_name = setter(g, stem+"UpdateName", 2120, y, TEXT, "SetText", name_label, display["then"])
    name.connect(display_name.pin("InText", "text"))
    faction = g.function(stem+"Faction", 2140, y+245, SQ_TEAM, "GetFaction", pure=True)
    faction["self"].hidden = False
    team_state.connect(faction["self"])
    fac = faction.pin("ReturnValue", "object", obj=SQ_FACTION, output=True)
    have_faction = on_true(g, stem+"HasFaction", 2360, y, display_name["then"],
                           valid(g, stem+"FactionValid", 2360, y+145, fac))
    faction_var = stem+"FlagFaction"
    old = read_member(g, stem+"PreviousFlagFaction", 2390, y+320, faction_var, SQ_FACTION)[faction_var]
    changed = g.function(stem+"FactionChanged", 2610, y+285, MATH, "NotEqual_ObjectObject", pure=True)
    old.connect(changed.pin("A", "object", obj=OBJECT))
    fac.connect(changed.pin("B", "object", obj=OBJECT))
    refresh = on_true(g, stem+"RefreshFactionFlag", 2590, y, have_faction["then"],
                      changed.pin("ReturnValue", "bool", output=True))
    get_flag = g.function(stem+"FactionFlag", 2590, y, SQ_FACTION, "TryGetMediumSizeFlagExec")
    get_flag["self"].hidden = False
    fac.connect(get_flag["self"])
    refresh["then"].connect(get_flag["execute"])
    flag_ok = on_true(g, stem+"HasFactionFlag", 2810, y, get_flag["then"],
                      get_flag.pin("ReturnValue", "bool", output=True))
    logo = read_member(g, stem+"FlagImage", 2820, y+185, stem+"Logo", IMAGE)[stem+"Logo"]
    brush = setter(g, stem+"UpdateFlag", 3080, y, IMAGE, "SetBrushFromSoftTexture", logo, flag_ok["then"])
    get_flag.pin("OutTexture", "softobject", obj=TEXTURE, output=True).connect(
        brush.pin("SoftTexture", "softobject", obj=TEXTURE))
    brush.pin("bMatchSize", "bool", default="true")
    remember = g.node("VariableSet", stem+"RememberFlagFaction", 3330, y,
                      f'VariableReference=(MemberName="{faction_var}",bSelfContext=True)')
    remember.exec_pair()
    brush["then"].connect(remember["execute"])
    fac.connect(remember.pin(faction_var, "object", obj=SQ_FACTION))


def scoreboard():
    g = Graph()
    start = target(g, "RunScoreboardTimer", 0, "K2_SetTimer")
    lifecycle_event(g, "Construct", 0, 0).connect(start["execute"])
    start.pin("Time", "real", subcategory="float", default="0.25")
    start.pin("bLooping", "bool", default="true")
    start.pin("bMaxOncePerFrame", "bool", default="true")
    start.pin("InitialStartDelay", "real", subcategory="float", default="0.0")
    start.pin("InitialStartDelayVariance", "real", subcategory="float", default="0.0")
    stop = target(g, "StopScoreboardTimer", 345, "K2_ClearTimer")
    lifecycle_event(g, "Destruct", 0, 345).connect(stop["execute"])
    refresh = custom_event(g, REFRESH, 0, 685, [])
    get_match = g.function("GameState", 140, 875, GAMEPLAY, "GetGameState", pure=True)
    get_match.pin("WorldContextObject", "object", obj=OBJECT, hidden=True)
    match = typed_cast(g, "ReadSquadMatch", 380, 685, SQ_STATE, "AsSQGameState",
                       get_match.pin("ReturnValue", "object", obj=BASE_STATE, output=True), refresh["then"])
    state = match["AsSQGameState"]
    seq = g.node("ExecutionSequence", "RefreshColumnsAndClock", 640, 665)
    match["then"].connect(seq.pin("execute", "exec"))
    team_nodes(g, seq.pin("then_0", "exec", output=True), state, 1, 0)
    team_nodes(g, seq.pin("then_1", "exec", output=True), state, 2, 600)
    match_tick = seq.pin("then_2", "exec", output=True)
    started = g.function("HasStarted", 875, 1400, BASE_STATE, "HasMatchStarted", pure=True)
    started["self"].hidden = False
    state.connect(started["self"])
    branch = on_true(g, "MatchHasStarted", 1100, 1195, match_tick, started.pin("ReturnValue", "bool", output=True))
    text_target = read_member(g, "TimerLabel", 1100, 1510, "MatchTimer", TEXT)["MatchTimer"]
    time = setter(g, "UpdateClock", 4000, 1200, TEXT, "SetText", text_target, branch["then"])
    fmt_clock(g, state).connect(time.pin("InText", "text"))
    staging = setter(g, "UpdateStaging", 1510, 1650, TEXT, "SetText", text_target, branch["else"])
    string_to_text(g, "StagingText", 1240, 1670, default="WAITING").connect(staging.pin("InText", "text"))
    store("WBP_ObserverScoreboard", {}, g)


def controller():
    asset = "BP_ObserverController"
    g = Graph()
    seq = g.node("ExecutionSequence", "RefreshIndependentWidgets", 0, 2520)
    seq.pin("execute", "exec")
    seq.pin("then_0", "exec", output=True)
    local = g.function("ScoreboardIsLocalController", 205, 2635, script_class("Engine", "Controller"),
                       "IsLocalController", pure=True)
    local_guard = on_true(g, "ScoreboardLocalOnly", 225, 2520, seq.pin("then_1", "exec", output=True),
                          local.pin("ReturnValue", "bool", output=True))
    flags = []
    for i, member in enumerate(("IsAdmin", "IsCameraMan", "IsAdminCamera")):
        n = g.function("Scoreboard"+member, 220+i*225, 2740, SQ_PC, member, pure=True)
        flags.append(n.pin("ReturnValue", "bool", output=True))
    rights = bool_func(g, "AdministrativeCameraRights", 790, 2745, "BooleanAND", flags[0], flags[1])
    permitted = bool_func(g, "ScoreboardCanBeShown", 1060, 2745, "BooleanAND", rights, flags[2])
    guard = on_true(g, "GateScoreboard", 1270, 2520, local_guard["then"], permitted)
    widget = read_member(g, "ReadScoreboard", 1240, 2980, SCOREBOARD_VAR, SCOREBOARD_CLASS)[SCOREBOARD_VAR]
    exists = valid(g, "HaveScoreboard", 1465, 2980, widget)
    show = on_true(g, "ScoreboardIsAlreadyShown", 1470, 2520, guard["then"], exists)
    hide = on_true(g, "ScoreboardNeedsRemoval", 1470, 2810, guard["else"], exists)
    create = g.node("CreateWidget", "CreateScoreboard", 1710, 2520)
    original = create.render
    create.render = lambda: original().replace("/Script/BlueprintGraph.K2Node_CreateWidget",
                                                "/Script/UMGEditor.K2Node_CreateWidget", 1)
    create.exec_pair()
    create.pin("Class", "class", obj=USER_WIDGET, default_object=SCOREBOARD)
    own = g.node("Self", "ScoreboardOwningController", 1485, 2690)
    own.pin("self", "object", obj=PC, output=True).connect(create.pin("OwningPlayer", "object", obj=PC))
    show["else"].connect(create["execute"])
    remember = g.node("VariableSet", "RememberScoreboard", 1940, 2520,
                      f'VariableReference=(MemberName="{SCOREBOARD_VAR}",bSelfContext=True)')
    remember.exec_pair()
    create["then"].connect(remember["execute"])
    created = create.pin("ReturnValue", "object", obj=SCOREBOARD_CLASS, output=True)
    created.connect(remember.pin(SCOREBOARD_VAR, "object", obj=SCOREBOARD_CLASS))
    add = setter(g, "ShowScoreboard", 2190, 2520, USER_WIDGET, "AddToViewport", created, remember["then"])
    add.pin("ZOrder", "int", default="4")
    # RepNotify can arrive before this widget exists. Apply the current owner snapshot on mount.
    refresh = g.function(
        "HydrateMountedCapture", 2440, 2520, blueprint(asset), "RefreshObserverCaptureWidget"
    )
    add["then"].connect(refresh["execute"])
    removed = setter(g, "RemoveScoreboard", 1720, 2810, WIDGET, "RemoveFromParent", widget, hide["then"])
    clear = g.node("VariableSet", "ClearScoreboard", 1940, 2810,
                    f'VariableReference=(MemberName="{SCOREBOARD_VAR}",bSelfContext=True)')
    clear.exec_pair()
    clear.pin(SCOREBOARD_VAR, "object", obj=SCOREBOARD_CLASS)
    removed["then"].connect(clear["execute"])
    store(asset+".Scoreboard", {}, g)


if __name__ == "__main__":
    scoreboard()
    controller()
