"""Compose combat graphs from exports of the current Blueprint Editor."""
import re
from pathlib import Path
from types import SimpleNamespace

from observer_transport_graph import ENTRY, Graph, script_class

ROOT = Path(__file__).resolve().parents[1]
EXPORTS = ROOT / "Resources" / "BlueprintExports"
SQUAD_CONTROLLER = script_class("Squad", "SQPlayerController")
SOLDIER = script_class("Squad", "SQSoldier")
CONTROLLER = script_class("Engine", "Controller")
ACTOR = script_class("Engine", "Actor")
PAWN = script_class("Engine", "Pawn")
PLAYER_STATE = script_class("Engine", "PlayerState")
OBJECT = "/Script/CoreUObject.Class'/Script/CoreUObject.Object'"
EQUIPABLE = script_class("Squad", "SQEquipableItem")
SYSTEM = script_class("Engine", "KismetSystemLibrary")
MATH = script_class("Engine", "KismetMathLibrary")
MAP_LIB = script_class("Engine", "BlueprintMapLibrary")
ARRAY_LIB = script_class("Engine", "KismetArrayLibrary")
GAMEPLAY = script_class("Engine", "GameplayStatics")
LOOP_REF = 'MacroGraphReference=(MacroGraph="/Script/Engine.EdGraph\x27/Engine/EditorBlueprintResources/StandardMacros.StandardMacros:ForEachLoop\x27",GraphBlueprint="/Script/Engine.Blueprint\x27/Engine/EditorBlueprintResources/StandardMacros.StandardMacros\x27",GraphGuid=99DBFD5540A796041F72A5A9DA655026)'


def class_path(name):
    return f"/SwagaCup/Killfeed/{name}.{name}_C"


def blueprint(name):
    return f"/Script/Engine.BlueprintGeneratedClass'/{class_path(name).lstrip('/')}'"


def nodes_for(asset):
    source = EXPORTS / f"{asset}.EventGraph.before.txt"
    nodes = re.findall(r"^Begin Object.*?^End Object", source.read_text(encoding="utf-8-sig"), re.M | re.S)
    assert nodes, source
    return {re.search(r' Name="([^"]+)"', node)[1]: node for node in nodes}


def serialized_pin(node, pin):
    return next(line for line in node.splitlines() if "CustomProperties Pin (" in line and f'PinName="{pin}"' in line)


def connect_export(nodes, name, pin, other):
    node = nodes[name]
    line = serialized_pin(node, pin)
    token = f"{other.node.name} {other.id},"
    if "LinkedTo=(" in line:
        new_line = line.replace("LinkedTo=(", "LinkedTo=(" + token)
    else:
        new_line = line[:-1] + f"LinkedTo=({token}),)"
    nodes[name] = node.replace(line, new_line)
    other.links.append(SimpleNamespace(node=SimpleNamespace(name=name), id=re.search(r"PinId=([A-F0-9]+)", line)[1]))


def retain(nodes, names):
    kept = {}
    for name in names:
        node = nodes[name]
        def clean(match):
            links = [s.strip() for s in match[1].split(",") if s.strip()]
            links = [link for link in links if link.split()[0] in names]
            return "LinkedTo=(" + ",".join(links) + ",)," if links else ""
        node = re.sub(r"LinkedTo=\(([^)]*)\),", clean, node)
        kept[name] = node
    return kept


def position(node, x, y):
    for label, value in (("NodePosX", x), ("NodePosY", y)):
        if label + "=" in node:
            node = re.sub(rf"{label}=-?\d+", f"{label}={value}", node)
        else:
            node = node.replace("\n", f"\n   {label}={value}\n", 1)
    return node


def store(name, old, graph):
    output = EXPORTS / f"{name}.import.txt"
    output.write_text("\n".join(old.values()) + "\n" + graph.render(), encoding="utf-8")
    print(output, len(old), len(graph.nodes))


def loop(graph, label, x, y, obj):
    node = graph.node("MacroInstance", label, x, y, LOOP_REF)
    node.pin("Exec", "exec")
    node.pin("Array", "object", obj=obj, container="Array")
    node.pin("LoopBody", "exec", output=True)
    node.pin("Array Element", "object", obj=obj, output=True)
    node.pin("Array Index", "int", output=True)
    node.pin("Completed", "exec", output=True)
    return node


def game_actor(graph, label, x, y, member, expected, all_actors=False):
    node = graph.function(label, x, y, GAMEPLAY, member)
    node.pin("WorldContextObject", "object", obj=OBJECT, hidden=True)
    node.pin("ActorClass", "class", obj=ACTOR, default_object=class_path(expected))
    node.pin("OutActors" if all_actors else "ReturnValue", "object", obj=blueprint(expected),
             container="Array" if all_actors else "None", output=True)
    return node


def read_member(graph, label, x, y, member, obj, owner=None, self_type=None, category="object", container="None"):
    reference = (f'MemberParent="{owner}",' if owner else "bSelfContext=True,") + f'MemberName="{member}"'
    result = graph.node("VariableGet", label, x, y, f"VariableReference=({reference})")
    if owner:
        result.pin("self", "object", obj=self_type or owner)
    result.pin(member, category, obj=obj, container=container, output=True)
    return result


def manager_graph():
    name = "BP_ObserverFeedManager"
    old = nodes_for(name)
    graph = Graph()
    search = game_actor(graph, "FindObserverControllers", 1770, 0, "GetAllActorsOfClass", "BP_ObserverController", True)
    for k in ("K2Node_VariableSet_SaveEntry0", "K2Node_VariableSet_SaveEntry1"):
        connect_export(old, k, "then", search["execute"])
    pc = blueprint("BP_ObserverController")
    foreach = loop(graph, "SendToAllObservers", 2110, 0, pc)
    search["then"].connect(foreach["Exec"])
    search["OutActors"].connect(foreach["Array"])
    send = graph.function("GuardedDispatch", 2480, 0, pc, "Server_SendObserverEntry")
    send["self"].hidden = False
    foreach["Array Element"].connect(send["self"])
    foreach["LoopBody"].connect(send["execute"])
    entry = read_member(graph, "ReadBuiltEntry", 2110, 245, "PendingObserverEntry", ENTRY, category="struct")
    entry["PendingObserverEntry"].connect(send.pin("Entry", "struct", obj=ENTRY))
    store(name, old, graph)


def bool_func(graph, label, x, y, member, a, b=None):
    node = graph.function(label, x, y, MATH, member, pure=True)
    a.connect(node.pin("A", "bool"))
    if b:
        b.connect(node.pin("B", "bool"))
    return node.pin("ReturnValue", "bool", output=True)


def valid(graph, label, x, y, value):
    node = graph.function(label, x, y, SYSTEM, "IsValid", pure=True)
    value.connect(node.pin("Object", "object", obj=OBJECT))
    return node.pin("ReturnValue", "bool", output=True)


def authority(graph, label, x, y, start):
    check = graph.function(label+"Authority", x, y+105, ACTOR, "HasAuthority", pure=True)
    guard = graph.branch(label+"ServerOnly", x, y)
    check.pin("ReturnValue", "bool", output=True).connect(guard["Condition"])
    if start:
        start.connect(guard["execute"])
    return guard


def on_true(graph, label, x, y, start, condition):
    branch = graph.branch(label, x, y)
    start.connect(branch["execute"])
    condition.connect(branch["Condition"])
    return branch


def custom_event(graph, name, x, y, fields):
    props = [f'CustomFunctionName="{name}"']
    for field, category, obj in fields:
        detail = f'PinCategory="{category}"'
        if obj:
            detail += f',PinSubCategoryObject="{obj}"'
        props.append(f'CustomProperties UserDefinedPin (PinName="{field}",PinType=({detail}),DesiredPinDirection=EGPD_Output)')
    event = graph.node("CustomEvent", name, x, y, *props)
    event.pin("OutputDelegate", "delegate", output=True)
    event.pin("then", "exec", output=True)
    for field, category, obj in fields:
        event.pin(field, category, obj=obj, output=True)
    return event


def map_pin(node, name, output=False):
    pin = node.pin(name, "object", output=output, obj=SQUAD_CONTROLLER, container="Map", reference=not output)
    original = pin.render
    pin.render = lambda: original().replace(
        "PinType.ContainerType=Map", f'PinType.PinValueType=(TerminalCategory="object",TerminalSubCategoryObject="{PAWN}"),PinType.ContainerType=Map')
    return pin


def map_var(graph, label, x, y):
    node = graph.node("VariableGet", label, x, y, 'VariableReference=(MemberName="WoundedPawns",bSelfContext=True)')
    return map_pin(node, "WoundedPawns", True)


def map_call(graph, label, x, y, member, source, pure):
    node = graph.function(label, x, y, MAP_LIB, member, pure=pure)
    source.connect(map_pin(node, "TargetMap"))
    node.pin("Key", "object", obj=SQUAD_CONTROLLER, reference=True)
    return node


def controller_call(graph, label, x, y, subject, member, output, obj=None):
    node=graph.function(label, x, y, SQUAD_CONTROLLER, member, pure=True)
    node["self"].hidden=False
    subject.connect(node["self"])
    return node.pin("ReturnValue", output, obj=obj, output=True)


def build_entry(graph, label, x, y, target, victim_state, victim_team, event_type_pin, killer_state=None, killer_team=None, *, event_type=0):
    node = graph.function(label, x, y, blueprint("BP_ObserverFeedManager"), "BuildObserverEntry")
    node["self"].hidden = False
    target.connect(node["self"])
    input_state = node.pin("KillerState", "object", obj=PLAYER_STATE)
    input_team = node.pin("KillerTeam", "int", default="0")
    victim_state.connect(node.pin("VictimState", "object", obj=PLAYER_STATE))
    victim_team.connect(node.pin("VictimTeam", "int", default="0"))
    pin = node.pin("EventType", "byte", default=str(event_type))
    if event_type_pin:
        event_type_pin.connect(pin)
    node.pin("WeaponClass", "softclass", obj=EQUIPABLE)
    node.pin("WeaponName", "text")
    if killer_state:
        killer_state.connect(input_state)
        killer_team.connect(input_team)
    return node


class Lane(Graph):
    def __init__(self, group, label, x_offset, y_offset):
        self.nodes = group.nodes
        self.label, self.x_offset, self.y_offset = label, x_offset, y_offset

    def node(self, kind, label, x, y, *properties):
        return super().node(kind, self.label+label, x+self.x_offset, y+self.y_offset, *properties)


class ExportedOutput:
    def __init__(self, nodes, name, pin):
        self.nodes, self.name, self.pin = nodes, name, pin

    def connect(self, other):
        connect_export(self.nodes, self.name, self.pin, other)


def combat_lane(lane, start, victim, killer, event_type):
    own = authority(lane,"Combat", 840,0,start)
    victim_valid = valid(lane,"VictimExists",860,200,victim)
    check_victim = on_true(lane,"VerifyVictim",1060,0,own["then"],victim_valid)
    soldier = controller_call(lane,"VictimSoldier",1110,285,victim,"GetSoldier","object",SOLDIER)
    alive_map = map_var(lane,"ObservedLives",1140,455)
    lookup = map_call(lane,"SeenLife",1380,275,"Map_Find",alive_map,True)
    victim.connect(lookup["Key"])
    old_soldier = lookup.pin("Value","object",obj=PAWN,output=True)
    found = lookup.pin("ReturnValue","bool",output=True)
    equals = lane.function("SameSoldier",1600,280,MATH,"EqualEqual_ObjectObject",pure=True)
    soldier.connect(equals.pin("A","object",obj=OBJECT))
    old_soldier.connect(equals.pin("B","object",obj=OBJECT))
    missing = bool_func(lane,"SoldierCleared",1550,450,"Not_PreBool",valid(lane,"CurrentSoldierValid",1320,530,soldier))
    either = bool_func(lane,"SameOrCleared",1810,315,"BooleanOR",equals.pin("ReturnValue","bool",output=True),missing)
    already = bool_func(lane,"KnownLife",2020,310,"BooleanAND",found,either)
    repeat = on_true(lane,"LifeWasPublished",1510,0,check_victim["then"],already)
    mark=map_call(lane,"RecordLife",1735,0,"Map_Add",alive_map,False)
    victim.connect(mark["Key"])
    soldier.connect(mark.pin("Value","object",obj=PAWN,reference=True))
    repeat["else"].connect(mark["execute"])
    lookup_manager = game_actor(lane,"FindFeedManager",1910,0,"GetActorOfClass","BP_ObserverFeedManager")
    mark["then"].connect(lookup_manager["execute"])
    manager = lookup_manager["ReturnValue"]
    manager_ok = on_true(lane,"ManagerReady",2120,0,lookup_manager["then"],valid(lane,"ManagerExists",2100,480,manager))
    if killer is None:
        state = read_member(lane,"VictimState",2210,675,"PlayerState",PLAYER_STATE,CONTROLLER)
        victim.connect(state["self"])
        team=controller_call(lane,"VictimTeam",2210,780,victim,"GetTeamId","int")
        empty=build_entry(lane,"PublishUnattributed",2440,0,manager,state["PlayerState"],team,None,event_type=event_type)
        manager_ok["then"].connect(empty["execute"])
        return
    killer_ok = on_true(lane,"HasKiller",2180,0,manager_ok["then"],valid(lane,"KillerExists",2160,600,killer))
    states=[]
    for role,x in (("Victim",2210),("Killer",2530)):
        getter=read_member(lane,role+"State",x,675,"PlayerState",PLAYER_STATE,CONTROLLER)
        (victim if role=="Victim" else killer).connect(getter["self"])
        team=controller_call(lane,role+"Team",x,780,(victim if role=="Victim" else killer),"GetTeamId","int")
        states.append((getter["PlayerState"],team))
    with_name=build_entry(lane,"PublishAttributed",2440,0,manager,*states[0],None,*states[1],event_type=event_type)
    missing_name=build_entry(lane,"PublishUnattributed",2440,290,manager,*states[0],None,event_type=event_type)
    killer_ok["then"].connect(with_name["execute"])
    killer_ok["else"].connect(missing_name["execute"])


def publish_revive(lane, start, reviver, revived):
    yes = on_true(lane,"RevivedPlayerValid",0,0,start,valid(lane,"RevivedExists",0,145,revived))
    get_manager = game_actor(lane,"FindManagerForRevive",215,0,"GetActorOfClass","BP_ObserverFeedManager")
    yes["then"].connect(get_manager["execute"])
    manager = get_manager["ReturnValue"]
    ready = on_true(lane,"ReviveManagerValid",430,0,get_manager["then"],valid(lane,"ReviveManagerExists",400,225,manager))
    shooter = on_true(lane,"ReviverValid",630,0,ready["then"],valid(lane,"ReviverExists",600,255,reviver))
    names=[]
    for role,control,x in (("Revived",revived,680),("Reviver",reviver,930)):
        state=read_member(lane,role+"State",x,465,"PlayerState",PLAYER_STATE,CONTROLLER)
        control.connect(state["self"])
        team=controller_call(lane,role+"Team",x,575,control,"GetTeamId","int")
        names.append((state["PlayerState"],team))
    with_reviver=build_entry(lane,"PublishRevive",880,0,manager,*names[0],None,*names[1],event_type=2)
    without=build_entry(lane,"PublishReviveWithoutName",880,225,manager,*names[0],None,event_type=2)
    shooter["then"].connect(with_reviver["execute"])
    shooter["else"].connect(without["execute"])


def ruleset_graph():
    name = "BP_ObserverKillDeathRuleset"
    all_nodes = nodes_for(name)
    event_names = {"PlayerWounded": 0, "PlayerTeamWounded": 0, "PlayerKilled": 1,
                   "PlayerTeamKilled": 1, "PlayerDied": 1, "PlayerRevived": 0}
    keep = {k for k in all_nodes if k.startswith(("K2Node_Event_", "K2Node_CallParentFunction_"))}
    # Keep exactly one override and its existing parent call for each callback.
    for member in event_names:
        alternatives = [k for k in keep if re.search(rf'EventReference=.*MemberName="{member}"', all_nodes[k])]
        expected = "K2Node_Event_Observer"+member
        assert expected in alternatives, (member, alternatives)
        keep.difference_update(set(alternatives) - {expected})
    old = retain(all_nodes, keep)
    graph = Graph()
    pending = read_member(graph, "QueuedDeaths", 80, 4900, "ObserverPendingDeaths", SQUAD_CONTROLLER, container="Array")["ObserverPendingDeaths"]
    for i,(member, kind) in enumerate(event_names.items()):
        event_name = "K2Node_Event_Observer"+member
        parent_name = "K2Node_CallParentFunction_Observer"+member
        y = i*920
        old[event_name] = position(old[event_name],-850,y)
        old[parent_name] = position(old[parent_name],-560,y)
        if member == "PlayerRevived":
            scoped = authority(graph, "Revive", -275, y, None)
            connect_export(old, parent_name, "then", scoped["execute"])
            remove = map_call(graph, "RememberRevive", 80, y, "Map_Remove", map_var(graph, "MapRevive", -120, y+155), False)
            connect_export(old, event_name, "RevivedPlayer", remove["Key"])
            scoped["then"].connect(remove["execute"])
            remove.pin("ReturnValue", "bool", output=True)
            publish_revive(Lane(graph,"ReviveRow",330,y),remove["then"],
                           ExportedOutput(old,event_name,"Reviver"),
                           ExportedOutput(old,event_name,"RevivedPlayer"))
        elif member == "PlayerDied":
            scoped = authority(graph, "Died", -275, y, None)
            connect_export(old, parent_name, "then", scoped["execute"])
            add = graph.function("QueueUnknownDeath", 115, y, ARRAY_LIB, "Array_AddUnique", kind="CallArrayFunction")
            scoped["then"].connect(add["execute"])
            pending.connect(add.pin("TargetArray", "object", obj=SQUAD_CONTROLLER, container="Array", reference=True))
            connect_export(old,event_name,"Victim",add.pin("NewItem","object",obj=SQUAD_CONTROLLER,reference=True))
            add.pin("ReturnValue","int",output=True)
        else:
            combat_lane(Lane(graph,member,-1100,y),
                        ExportedOutput(old,parent_name,"then"),
                        ExportedOutput(old,event_name,"Victim"),
                        ExportedOutput(old,event_name,"Killer"),kind)

    tick_name = next(k for k in old if k.startswith("K2Node_CallParentFunction_") and 'MemberName="ReceiveTick"' in old[k])
    for k in old:
        if 'MemberName="ReceiveTick"' in old[k]:
            old[k] = re.sub(r"^\s*(?:EnabledState=Disabled|bCommentBubbleVisible=True)\s*$", "", old[k], flags=re.M)
            old[k] = position(old[k], -850 if k.startswith("K2Node_Event_") else -560, 5740)
    ticker = authority(graph, "FlushDeaths", -280, 5740, None)
    connect_export(old, tick_name, "then", ticker["execute"])
    foreach = loop(graph, "DeferredDeaths", 140, 5740, SQUAD_CONTROLLER)
    pending.connect(foreach["Array"])
    ticker["then"].connect(foreach["Exec"])
    combat_lane(Lane(graph,"DeferredDeath",0,5740),foreach["LoopBody"],foreach["Array Element"],None,1)
    clear = graph.function("ClearDeferredDeaths",440,2390,ARRAY_LIB,"Array_Clear",kind="CallArrayFunction")
    foreach["Completed"].connect(clear["execute"])
    pending.connect(clear.pin("TargetArray","object",obj=SQUAD_CONTROLLER,container="Array",reference=True))

    store(name,old,graph)


if __name__=="__main__":
    manager_graph()
    ruleset_graph()
