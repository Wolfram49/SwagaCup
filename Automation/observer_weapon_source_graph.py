"""Connect server-side damage receipts to the live kill/death Ruleset graph."""
import re
import sys
from pathlib import Path

from observer_combat_graph import (
    ACTOR, CONTROLLER, EQUIPABLE, EXPORTS, GAMEPLAY, MAP_LIB, MATH, OBJECT,
    SOLDIER, SQUAD_CONTROLLER, SYSTEM, ExportedOutput, authority, bool_func,
    build_entry, connect_export, custom_event, loop, on_true, read_member,
    serialized_pin, store, valid,
)
from observer_transport_graph import Graph, script_class

RULESET = script_class("Squad", "SQKillDeathRuleset")
BASE_RULESET = script_class("Squad", "SQGameRuleSet")
PROJECTILE = script_class("Squad", "SQProjectile")
DAMAGE_TYPE = script_class("Engine", "DamageType")
WEAPON = ("ObserverImpactWeapon", "object", EQUIPABLE)
ATTACKER = ("ObserverImpactAttacker", "object", SQUAD_CONTROLLER)
FRAME = ("ObserverImpactFrame", "int64", None)
NEXT_SCAN = "ObserverNextSoldierScan"


def impact_map(node, name, value, output=False):
    _, category, obj = value
    terminal = f'TerminalCategory="{category}"'
    if obj:
        terminal += f',TerminalSubCategoryObject="{obj}"'
    pin = node.pin(name, "object", obj=SOLDIER, container="Map", reference=not output, output=output)
    original = pin.render
    pin.render = lambda: original().replace(
        "PinType.ContainerType=Map", f"PinType.PinValueType=({terminal}),PinType.ContainerType=Map")
    return pin


def impact_op(graph, label, x, y, op, value, soldier=None, item=None):
    name, category, obj = value
    getter = graph.node("VariableGet", label + "Map", x - 170, y + 105,
                        f'VariableReference=(MemberName="{name}",bSelfContext=True)')
    find = op == "Find"
    node = graph.function(label, x, y, MAP_LIB, "Map_" + op, pure=find)
    impact_map(getter, name, value, True).connect(impact_map(node, "TargetMap", value))
    if soldier:
        soldier.connect(node.pin("Key", "object", obj=SOLDIER, reference=True))
    if op == "Add":
        value_pin = node.pin("Value", category, obj=obj, reference=True)
        if item:
            item.connect(value_pin)
    if find:
        node.pin("Value", category, obj=obj, output=True)
    if find or op == "Remove":
        node.pin("ReturnValue", "bool", output=True)
    return node


def typed_cast(graph, label, x, y, parent, result, source, start):
    cast = graph.node("DynamicCast", label, x, y, f'TargetType="{parent}"')
    cast.exec_pair()
    cast.pin("CastFailed", "exec", output=True)
    source.connect(cast.pin("Object", "object", obj=OBJECT))
    cast.pin(result, "object", obj=parent, output=True)
    start.connect(cast["execute"])
    return cast


def soldier_value(graph, label, x, y, name, soldier, category, subtype=""):
    node = graph.function(label, x, y, SOLDIER, name, pure=True)
    node["self"].hidden = False
    soldier.connect(node["self"])
    return node.pin("ReturnValue", category, output=True, subcategory=subtype)


def is_wounded(graph, label, x, y, soldier):
    wounded = read_member(graph, label, x, y, "bIsWounded", None, SOLDIER, category="bool")
    soldier.connect(wounded["self"])
    return wounded["bIsWounded"]


def current_frame(graph, label, x, y):
    node = graph.function(label, x, y, SYSTEM, "GetFrameCount", pure=True)
    return node.pin("ReturnValue", "int64", output=True)


def bind_damage(graph, label, x, y, start, soldier, callback):
    bind = graph.node("AddDelegate", label, x, y,
                      f'DelegateReference=(MemberParent="{ACTOR}",MemberName="OnTakeAnyDamage")')
    bind.exec_pair()
    start.connect(bind["execute"])
    soldier.connect(bind.pin("self", "object", obj=ACTOR))
    callback.connect(bind.pin("Delegate", "delegate"))


def capture_damage(graph):
    # Bind once through the stock spawn notification. The native multicast
    # delegate carries the receiving soldier even for radial damage.
    spawn = graph.node("Event", "BindAfterSpawn", 0, 6850,
                       f'EventReference=(MemberParent="{RULESET}",MemberName="PostPlayerSpawn")',
                       "bOverrideFunction=True")
    spawn.pin("OutputDelegate", "delegate", output=True)
    spawn.pin("then", "exec", output=True)
    spawned = spawn.pin("SpawningSoldier", "object", obj=SOLDIER, output=True)
    original = graph.node("CallParentFunction", "PreservePostPlayerSpawn", 265, 6850,
                          f'FunctionReference=(MemberParent="{BASE_RULESET}",MemberName="PostPlayerSpawn")')
    original.exec_pair()
    spawn["then"].connect(original["execute"])
    spawned.connect(original.pin("SpawningSoldier", "object", obj=SOLDIER))
    spawn_guard = authority(graph, "ObserveSpawn", 515, 6850, original["then"])
    spawn_ok = on_true(graph, "ValidSpawnedSoldier", 730, 6850, spawn_guard["then"],
                       valid(graph, "SpawnedSoldierExists", 740, 6990, spawned))

    hit = custom_event(graph, "ObserverOnSoldierDamage", 0, 7430, [
        ("DamagedActor", "object", ACTOR), ("Damage", "real", None),
        ("DamageType", "object", DAMAGE_TYPE), ("InstigatedBy", "object", CONTROLLER),
        ("DamageCauser", "object", ACTOR),
    ])
    hit["Damage"].subcategory = "float"
    hit.properties = [prop.replace('PinCategory="real"', 'PinCategory="real",PinSubCategory="float"')
                      if 'PinName="Damage"' in prop else prop for prop in hit.properties]
    bind_damage(graph, "BindObservedSoldier", 985, 6850, spawn_ok["then"], spawned, hit["OutputDelegate"])

    guard = authority(graph, "CaptureDamage", 245, 7430, hit["then"])
    cast = typed_cast(graph, "DamagedSoldier", 480, 7430, SOLDIER, "AsSQSoldier",
                      hit["DamagedActor"], guard["then"])
    soldier = cast["AsSQSoldier"]
    frame = current_frame(graph, "DamageFrame", 720, 7840)
    prior = impact_op(graph, "PriorImpactFrame", 870, 7700, "Find", FRAME, soldier)
    same = graph.function("AlreadyObservedHitThisFrame", 1100, 7700, MATH, "EqualEqual_Int64Int64", pure=True)
    frame.connect(same.pin("A", "int64"))
    prior["Value"].connect(same.pin("B", "int64"))
    two = bool_func(graph, "MultipleHits", 1310, 7700, "BooleanAND", prior["ReturnValue"],
                    same.pin("ReturnValue", "bool", output=True))
    ambiguous = on_true(graph, "RejectMultipleHitsOnVictim", 1410, 7430, cast["then"], two)
    invalidate = impact_op(graph, "BlankAmbiguousWeapon", 1610, 7890, "Add", WEAPON, soldier)
    ambiguous["then"].connect(invalidate["execute"])
    stamped = impact_op(graph, "SaveDamageFrame", 1630, 7430, "Add", FRAME, soldier, frame)
    reset = impact_op(graph, "BlankPriorWeapon", 1850, 7430, "Add", WEAPON, soldier)
    ambiguous["else"].connect(reset["execute"])

    health = soldier_value(graph, "HealthBeforeDamage", 1690, 8320, "GetHealth", soldier, "real", "float")
    lethal = graph.function("DamageReachesHealth", 1920, 8330, MATH, "GreaterEqual_DoubleDouble", pure=True)
    hit["Damage"].connect(lethal.pin("A", "real", subcategory="double"))
    health.connect(lethal.pin("B", "real", subcategory="double"))
    positive = graph.function("PositiveHealth", 1920, 8560, MATH, "Greater_DoubleDouble", pure=True)
    health.connect(positive.pin("A", "real", subcategory="double"))
    positive.pin("B", "real", subcategory="double", default="0.0")
    healthy = bool_func(graph, "StillStanding", 1930, 8770, "Not_PreBool",
                        is_wounded(graph, "WoundedBeforeDamage", 1710, 8780, soldier))
    critical = bool_func(graph, "LethalHealthGivenHit", 2170, 8330, "BooleanAND",
                         lethal.pin("ReturnValue", "bool", output=True),
                         positive.pin("ReturnValue", "bool", output=True))
    eligible = bool_func(graph, "HealthySoldierTakesLethalHit", 2390, 8430, "BooleanAND", critical, healthy)
    candidate = on_true(graph, "ConsiderFatalImpact", 2100, 7430, reset["then"], eligible)
    candidate["then"].connect(stamped["execute"])
    instigator = typed_cast(graph, "ActualAttacker", 2320, 7430, SQUAD_CONTROLLER, "AsSQPlayerController",
                            hit["InstigatedBy"], stamped["then"])
    attacker = impact_op(graph, "SaveActualAttacker", 2540, 7430, "Add", ATTACKER, soldier,
                         instigator["AsSQPlayerController"])
    instigator["then"].connect(attacker["execute"])
    direct = typed_cast(graph, "DamageCauserItem", 2770, 7430, EQUIPABLE, "AsSQEquipableItem",
                        hit["DamageCauser"], attacker["then"])
    item = impact_op(graph, "SaveDirectWeapon", 3020, 7430, "Add", WEAPON, soldier, direct["AsSQEquipableItem"])
    direct["then"].connect(item["execute"])
    projectile = typed_cast(graph, "DamageCauserProjectile", 3020, 7810, PROJECTILE, "AsSQProjectile",
                            hit["DamageCauser"], direct["CastFailed"])
    weapon = graph.function("GetProjectileWeapon", 3260, 8050, PROJECTILE, "GetWeapon", pure=True)
    weapon["self"].hidden = False
    projectile["AsSQProjectile"].connect(weapon["self"])
    resolved = impact_op(graph, "SaveProjectileWeapon", 3480, 7800, "Add", WEAPON, soldier,
                         weapon.pin("ReturnValue", "object", obj=EQUIPABLE, output=True))
    projectile["then"].connect(resolved["execute"])
    return hit["OutputDelegate"]


def scan_existing_soldiers(graph, start, callback):
    # Some SDK spawn paths bypass PostPlayerSpawn. Native Blueprint multicast
    # binding adds each receiver/function pair once without retaining actors.
    time = graph.function("WorldGameTime", 2660, 6560, GAMEPLAY, "GetTimeSeconds", pure=True)
    time.pin("WorldContextObject", "object", obj=OBJECT, hidden=True)
    seconds = graph.function("WholeGameSeconds", 2900, 6670, MATH, "FTrunc", pure=True)
    time.pin("ReturnValue", "real", subcategory="double", output=True).connect(
        seconds.pin("A", "real", subcategory="double"))
    now = seconds.pin("ReturnValue", "int", output=True)
    upcoming = read_member(graph, "ReadNextSoldierScan", 2660, 6810, NEXT_SCAN, None, category="int")[NEXT_SCAN]
    elapsed = graph.function("SoldierScanIsDue", 2910, 6540, MATH, "GreaterEqual_IntInt", pure=True)
    now.connect(elapsed.pin("A", "int"))
    upcoming.connect(elapsed.pin("B", "int"))
    scan = on_true(graph, "ScanSpawnedSoldiers", 2880, 6380, start, elapsed.pin("ReturnValue", "bool", output=True))
    interval = graph.function("NextSoldierScanTime", 3140, 6550, MATH, "Add_IntInt", pure=True)
    now.connect(interval.pin("A", "int"))
    interval.pin("B", "int", default="1")
    next_time = graph.node("VariableSet", "ScheduleNextSoldierScan", 3120, 6380,
                           f'VariableReference=(MemberName="{NEXT_SCAN}",bSelfContext=True)')
    next_time.exec_pair()
    scan["then"].connect(next_time["execute"])
    interval.pin("ReturnValue", "int", output=True).connect(next_time.pin(NEXT_SCAN, "int"))
    actors = graph.function("FindExistingSoldiers", 3380, 6380, GAMEPLAY, "GetAllActorsOfClass")
    actors.pin("WorldContextObject", "object", obj=OBJECT, hidden=True)
    actors.pin("ActorClass", "class", obj=ACTOR, default_object="/Script/Squad.SQSoldier")
    next_time["then"].connect(actors["execute"])
    each = loop(graph, "BindEachExistingSoldier", 3650, 6380, SOLDIER)
    actors["then"].connect(each["Exec"])
    actors.pin("OutActors", "object", obj=SOLDIER, container="Array", output=True).connect(each["Array"])
    bind_damage(graph, "BindIfSpawnNotificationWasMissed", 3940, 6380, each["LoopBody"], each["Array Element"], callback)


def combat_weapon(graph, nodes, member, wound, y):
    def output(node, pin):
        return ExportedOutput(nodes, node, pin)

    soldier = output(f"K2Node_CallFunction_SWG_{member}VictimSoldier", "ReturnValue")
    killer = output(f"K2Node_Event_Observer{member}", "Killer")
    publish = f"K2Node_CallFunction_SWG_{member}PublishAttributed"
    recorded_weapon = impact_op(graph, member+"DamageWeapon", 1670, y, "Find", WEAPON, soldier)
    recorded_attacker = impact_op(graph, member+"DamageAttacker", 1670, y+210, "Find", ATTACKER, soldier)
    recorded_frame = impact_op(graph, member+"DamageFrame", 1670, y+420, "Find", FRAME, soldier)
    has_receipt = bool_func(graph, member+"UsableDamageReceipt", 2190, y-530, "BooleanAND",
                           valid(graph, member+"LiveVictimObject", 1950, y-640, soldier),
                           valid(graph, member+"LiveWeaponObject", 1950, y-450, recorded_weapon["Value"]))
    source = f"K2Node_IfThenElse_SWG_{member}HasKiller"
    for name, pin in ((source, "then"), (publish, "execute")):
        line = serialized_pin(nodes[name], pin)
        nodes[name] = nodes[name].replace(line, re.sub(r"LinkedTo=\([^)]*\),", "", line))
    guard = on_true(graph, member+"HasWeaponReceipt", 1970, y-270, output(source, "then"), has_receipt)
    without_weapon = build_entry(
        graph, member+"PublishWithoutWeapon", 2250, y-200,
        output(f"K2Node_CallFunction_SWG_{member}FindFeedManager", "ReturnValue"),
        output(f"K2Node_VariableGet_SWG_{member}VictimState", "PlayerState"),
        output(f"K2Node_CallFunction_SWG_{member}VictimTeam", "ReturnValue"), None,
        output(f"K2Node_VariableGet_SWG_{member}KillerState", "PlayerState"),
        output(f"K2Node_CallFunction_SWG_{member}KillerTeam", "ReturnValue"),
        event_type=0 if wound else 1,
    )
    guard["else"].connect(without_weapon["execute"])
    same_attacker = graph.function(member+"SameAttacker", 1900, y+190, MATH, "EqualEqual_ObjectObject", pure=True)
    recorded_attacker["Value"].connect(same_attacker.pin("A", "object", obj=OBJECT))
    killer.connect(same_attacker.pin("B", "object", obj=OBJECT))
    same_frame = graph.function(member+"SameFrame", 1900, y+400, MATH, "EqualEqual_Int64Int64", pure=True)
    recorded_frame["Value"].connect(same_frame.pin("A", "int64"))
    current_frame(graph, member+"CurrentFrame", 1640, y+635).connect(same_frame.pin("B", "int64"))
    match = bool_func(graph, member+"MatchedDamage", 2130, y+270, "BooleanAND",
                      same_attacker.pin("ReturnValue", "bool", output=True),
                      same_frame.pin("ReturnValue", "bool", output=True))
    # This native ruleset callback reports the outcome. The wounded/dead
    # properties may still be in transition while the native call is running.
    confirmed = on_true(graph, member+"ResolveWeaponOnMatch", 2510, y-215, guard["then"], match)
    confirmed["else"].connect(without_weapon["execute"])
    connect_export(nodes, publish, "execute", confirmed["then"])
    cls = graph.function(member+"GetDamageWeaponClass", 2825, y, GAMEPLAY, "GetObjectClass", pure=True)
    recorded_weapon["Value"].connect(cls.pin("Object", "object", obj=OBJECT))
    soft = graph.node("ConvertAsset", member+"WeaponReference", 3050, y)
    cls.pin("ReturnValue", "class", obj=EQUIPABLE, output=True).connect(soft.pin("Input", "class", obj=EQUIPABLE))
    connect_export(nodes, publish, "WeaponClass", soft.pin("Output", "softclass", obj=EQUIPABLE, output=True))
    consumed = impact_op(graph, member+"ConsumeWeaponReceipt", 3280, y-180, "Remove", WEAPON, soldier)
    output(publish, "then").connect(consumed["execute"])


def render(base=None):
    asset = "BP_ObserverKillDeathRuleset"
    source = (base or EXPORTS / f"{asset}.EventGraph.txt").read_text(encoding="utf-8-sig")
    nodes = {re.search(r' Name="([^"]+)"', node)[1]: node
             for node in re.findall(r'^Begin Object.*?^End Object', source, re.M | re.S)}
    if any("ObserverOnSoldierDamage" in node for node in nodes.values()):
        raise RuntimeError("The live export already includes damage handling")
    graph = Graph()
    callback = capture_damage(graph)
    for i, (member, wound) in enumerate([
        ("PlayerWounded", True), ("PlayerTeamWounded", True),
        ("PlayerKilled", False), ("PlayerTeamKilled", False),
    ]):
        combat_weapon(graph, nodes, member, wound, i * 1100)
    flush = next(name for name in nodes if name.endswith("_SWG_ClearDeferredDeaths"))
    tail = ExportedOutput(nodes, flush, "then")
    for i, field in enumerate((WEAPON, ATTACKER, FRAME)):
        clear = impact_op(graph, "Clear" + field[0], 2100 + i * 240, 6380, "Clear", field)
        tail.connect(clear["execute"])
        tail = clear["then"]
    scan_existing_soldiers(graph, tail, callback)
    store(asset + ".WeaponSource", nodes, graph)


if __name__ == "__main__":
    render(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
