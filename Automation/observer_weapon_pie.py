"""Controlled damage fixtures for an existing three-client Depot PIE session."""
import unreal as u

from observer_combat_pie import DEPOT, ENTRY_FIELDS, M4, ROOT, widget_rows

FRAG = "/Game/Blueprints/Items/Grenades/BP_C13Frag.BP_C13Frag_C"
DAMAGE = "/Game/Gameplay/DamageTypes/BP_SmallArms_DamageType.BP_SmallArms_DamageType_C"
FRAGMENTATION = "/Game/Gameplay/DamageTypes/BP_Fragmentation_DamageType.BP_Fragmentation_DamageType_C"
ENTRY_TYPE = "EventType_5_20D1EAC94B998D37D3E613A5FEBD6175"


def server_players():
    players = [pc for pc in u.ObjectIterator(u.SQPlayerController)
               if pc.get_path_name().startswith(DEPOT.rpartition("/")[0] + "/UEDPIE_")
               and pc.has_authority() and pc.get_editor_property("player_state")
               and u.SystemLibrary.is_dedicated_server(pc)]
    if len(players) != 3:
        raise RuntimeError(f"Expected three dedicated Depot players, got {len(players)}")
    return sorted(players, key=lambda pc: pc.get_name())


def deploy():
    players = server_players()
    mode = u.GameplayStatics.get_game_mode(players[0])
    role = u.load_asset("/SwagaCup/Settings/Roles/CAF/SWG_CAF_Rifleman_01")
    for i, pc in enumerate(players):
        if pc.get_soldier():
            continue
        pc.set_deploy_role(role)
        mode.restart_player_at_transform(pc, u.Transform(location=u.Vector(5050+290*i, -2900, 125)))
        assert pc.get_soldier()


def toggle_first_camera():
    players = server_players()
    local_inputs = [sub for sub in u.ObjectIterator(u.EnhancedInputLocalPlayerSubsystem)
                    if sub.get_outer().get_class().get_name() == "SQLocalPlayer"
                    and sub.get_path_name().startswith("/Engine/Transient.")]
    assert len(local_inputs) == len(players)
    first = min(local_inputs, key=lambda sub: int(sub.get_outer().get_name().rsplit("_", 1)[1]))
    chord = u.load_asset("/Game/Input/Default/IA_ToggleAdminCamChord")
    action = u.load_asset("/Game/Input/Default/IA_ToggleAdminCam")
    assert chord and action
    first.inject_input_vector_for_action(chord, u.Vector(1, 0, 0), [], [])
    first.inject_input_vector_for_action(action, u.Vector(1, 0, 0), [], [])


def participants():
    players = server_players()
    spectators = [pc for pc in players if pc.is_admin_camera()]
    assert len(spectators) == 1, f"Expected one Admin Camera, got {len(spectators)}"
    assert spectators[0].is_admin() and spectators[0].is_camera_man()
    gameplay = [pc for pc in players if pc not in spectators]
    return spectators[0], gameplay[0], gameplay[1]


def rules_and_manager(pc):
    mode = u.GameplayStatics.get_game_mode(pc)
    active = [r for r in mode.get_editor_property("rule_sets")
              if r.get_class().get_name() == "BP_ObserverKillDeathRuleset_C"]
    assert len(active) == 1
    manager_class = u.load_class(None, ROOT + "BP_ObserverFeedManager.BP_ObserverFeedManager_C")
    manager = u.GameplayStatics.get_actor_of_class(pc, manager_class)
    assert manager
    return active[0], manager


def point_impact(attacker, victim, causer):
    origin = victim.get_actor_location()
    hit = u.SystemLibrary.line_trace_single(attacker, origin+u.Vector(180, 0, 40),
                                             origin+u.Vector(-30, 0, 40), u.TraceTypeQuery.TRACE_TYPE_QUERY1,
                                             True, [attacker.get_soldier()], u.DrawDebugTrace.NONE, False)
    assert hit is not None and victim in hit.to_tuple()
    return u.GameplayStatics.apply_point_damage(victim, 350, u.Vector(-1, 0, 0), hit, attacker,
                                                causer, u.load_class(None, DAMAGE))


def impact_fixture(weapon_path=M4, radial=False):
    camera, attacker, victim = participants()
    soldier, shooter = victim.get_soldier(), attacker.get_soldier()
    assert soldier and shooter and not soldier.is_wounded
    ruleset, manager = rules_and_manager(attacker)
    causer_class = u.load_class(None, weapon_path)
    causer = shooter.add_inventory_item(u.SQInventoryData(equipable_item=causer_class, minimum_count_on_spawn=1))
    assert causer
    origin = soldier.get_actor_location()
    health = soldier.get_health()
    before = len(camera.get_editor_property("ObserverReplicatedEntries"))
    if radial:
        applied = u.GameplayStatics.apply_radial_damage(attacker, 115, origin+u.Vector(80, 0, 25), 250,
                                                        u.load_class(None, FRAGMENTATION), [shooter],
                                                        causer, attacker, True)
    else:
        applied = point_impact(attacker, soldier, causer)
    assert applied and (soldier.is_wounded or not soldier.is_soldier_alive())
    entries = camera.get_editor_property("ObserverReplicatedEntries")
    entry = manager.get_editor_property("PendingObserverEntry")
    weapon = entry.get_editor_property(ENTRY_FIELDS["weapon"])
    print("SWG-WEAPON-FIXTURE", "radial" if radial else "point", "before", health, "damage", applied,
          "requested", weapon_path, "recorded", weapon.get_path_name() if weapon else None,
          "frame_receipt", ruleset.get_editor_property("ObserverImpactFrame").get(soldier),
          "authorized", len(entries)-before, "attacker_entries", len(attacker.get_editor_property("ObserverReplicatedEntries")),
          "victim_entries", len(victim.get_editor_property("ObserverReplicatedEntries")))


def crossed_impacts():
    camera, first, second = participants()
    first_soldier, second_soldier = first.get_soldier(), second.get_soldier()
    first_weapon = first_soldier.add_inventory_item(u.SQInventoryData(equipable_item=u.load_class(None, M4)))
    second_item = second_soldier.add_inventory_item(u.SQInventoryData(equipable_item=u.load_class(None, FRAG)))
    assert first_weapon and second_item
    before = u.SystemLibrary.get_frame_count()
    assert point_impact(first, second_soldier, first_weapon)
    assert point_impact(second, first_soldier, second_item)
    assert u.SystemLibrary.get_frame_count() == before
    entries = camera.get_editor_property("ObserverReplicatedEntries")
    paths = [entry.get_editor_property(ENTRY_FIELDS["weapon"]).get_path_name() for entry in entries[-2:]]
    ids = [entry.get_editor_property(ENTRY_FIELDS["id"]).to_string() for entry in entries[-2:]]
    assert paths == [M4, FRAG] and len(set(ids)) == 2, (paths, ids)
    print("SWG-WEAPON-FIXTURE separate victims same frame", before, paths, ids)


def restore_victim():
    _, reviver, victim = participants()
    soldier = victim.get_soldier()
    ruleset, _ = rules_and_manager(reviver)
    assert soldier and soldier.is_wounded
    soldier.revive_server_only()
    ruleset.call_method("PlayerRevived", (reviver, victim))


def suicide_fixture():
    camera, bystander, victim = participants()
    soldier = victim.get_soldier()
    assert soldier and not soldier.is_wounded
    before = len(camera.get_editor_property("ObserverReplicatedEntries"))
    soldier.suicide()
    queue = camera.get_editor_property("ObserverReplicatedEntries")
    assert len(queue) == before + 1
    entry = queue[-1]
    name = victim.get_editor_property("player_state").get_player_name()
    assert entry.get_editor_property(ENTRY_TYPE) == 3
    assert entry.get_editor_property(ENTRY_FIELDS["has_killer"])
    assert str(entry.get_editor_property(ENTRY_FIELDS["killer"])) == name
    assert str(entry.get_editor_property(ENTRY_FIELDS["victim"])) == name
    assert entry.get_editor_property(ENTRY_FIELDS["killer_team"]) == entry.get_editor_property(ENTRY_FIELDS["victim_team"])
    assert not entry.get_editor_property(ENTRY_FIELDS["weapon"])
    assert not bystander.get_editor_property("ObserverReplicatedEntries")
    print("SWG-WEAPON-FIXTURE native suicide", name, entry.get_editor_property(ENTRY_FIELDS["id"]).to_string())


def report_camera():
    camera, _, _ = participants()
    expected = camera.get_editor_property("player_state").get_player_name()
    client = next(pc for pc in u.ObjectIterator(u.SQPlayerController)
                  if not pc.has_authority() and pc.is_local_controller() and pc.get_editor_property("player_state")
                  and pc.get_editor_property("player_state").get_player_name() == expected)
    assert client.is_admin_camera()
    entries = client.get_editor_property("ObserverReplicatedEntries")
    print("SWG-WEAPON-FIXTURE client", [(entry.get_editor_property(ENTRY_TYPE),
          str(entry.get_editor_property(ENTRY_FIELDS["victim"]))) for entry in entries], widget_rows(client))
