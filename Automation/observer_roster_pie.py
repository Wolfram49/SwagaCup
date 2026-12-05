"""Inspect the real roster contract during three-client Dedicated Server PIE."""
import unreal as u

from observer_weapon_pie import participants, rules_and_manager, server_players


def describe(controller):
    state = controller.get_editor_property("player_state")
    soldier = controller.get_soldier()
    if soldier and soldier.is_wounded:
        status = "WOUNDED"
    elif soldier and soldier.is_soldier_alive():
        status = "ALIVE"
    elif soldier:
        status = "DEAD"
    else:
        status = "UNKNOWN"
    role = state.get_current_role() or state.get_deploy_role()
    return (int(controller.get_team_id()), str(state.get_player_name()), status,
            state.get_num_kills(), state.get_num_deaths(),
            controller.get_editor_property("ObserverConfirmedRevives"),
            role.get_path_name() if role else "")


def collect_for(observer):
    """Return diagnostic fields to the editor script only. No replication or asset writes."""
    if not (observer.has_authority() and observer.is_admin()
            and observer.is_camera_man() and observer.is_admin_camera()):
        return []
    rows = {1: [], 2: []}
    for controller in server_players():
        if controller.is_admin_camera():
            continue
        team = int(controller.get_team_id())
        if team in rows and len(rows[team]) < 6:
            rows[team].append(describe(controller))
    return rows[1] + rows[2]


def verify():
    players = server_players()
    camera = next(player for player in players if player.is_admin_camera())
    others = [player for player in players if player != camera]
    assert all(not collect_for(player) for player in others)
    rows = collect_for(camera)
    assert len(rows) == len(others) and all(row[2] == "ALIVE" for row in rows), rows
    assert all(row[1] and row[-1] for row in rows), rows
    print("Roster fixture: authorized snapshot includes both deployed players, with role and ALIVE; unauthorized empty.")


def publish_live_fixture():
    """Feed real server rows into the production publication event in PIE."""
    camera = next(player for player in server_players() if player.is_admin_camera())
    rows = collect_for(camera)
    assert rows
    fields = [str(value) for row in rows for value in row]
    camera.call_method("PublishObserverRosterSnapshot", (fields,))
    return rows


def exercise_two_revives():
    """Exercise stock soldier transitions and the ruleset event before entering the camera."""
    players = server_players()
    assert all(not player.is_admin_camera() for player in players)
    _, medic, victim = players
    ruleset, _ = rules_and_manager(medic)
    assert medic.get_editor_property("ObserverConfirmedRevives") == 0
    assert victim.get_editor_property("ObserverConfirmedRevives") == 0
    for expected in (1, 2):
        soldier = victim.get_soldier()
        assert soldier.wound(120, u.DamageEvent(), medic, medic.get_soldier())
        soldier.revive_server_only()
        # This invokes the native override after the transition, without an input injector.
        ruleset.call_method("PlayerRevived", (medic, victim))
        assert medic.get_editor_property("ObserverConfirmedRevives") == expected
        assert victim.get_editor_property("ObserverConfirmedRevives") == 0


def assert_two_revives_in_roster():
    """Check automatic publication after camera entry and one roster refresh."""
    _, medic, victim = participants()
    assert medic.get_editor_property("ObserverConfirmedRevives") == 2
    assert victim.get_editor_property("ObserverConfirmedRevives") == 0
    assert_live_panels([describe(medic), describe(victim)])


def restart_match_with_recorded_revives():
    """Start native match restart once the server fixture has credited two revives."""
    players = server_players()
    mode = u.GameplayStatics.get_game_mode(players[0])
    assert str(mode.get_match_state()) == "InProgress"
    assert sorted(p.get_editor_property("ObserverConfirmedRevives") for p in players) == [0, 0, 2]
    mode.restart_game()


def assert_restart_cleared_revives():
    """Check the new match after the three clients reconnect through map travel."""
    players = server_players()
    mode = u.GameplayStatics.get_game_mode(players[0])
    assert str(mode.get_match_state()) == "WaitingToStart"
    assert all(p.get_editor_property("ObserverConfirmedRevives") == 0 for p in players)


def assert_roster_snapshot_before_mount(expected):
    """Separate fixture delivery failures from local roster presentation failures."""
    clients = local_roster_clients()
    observers = [controller for controller in clients if controller.is_admin_camera()]
    assert len(observers) == 1
    for controller in clients:
        snapshot = list(controller.get_editor_property("ObserverRosterSnapshot"))
        if controller not in observers:
            assert not snapshot
            continue
        assert len(snapshot) % 7 == 0
        records = {tuple(snapshot[index:index + 7]) for index in range(0, len(snapshot), 7)}
        assert records == {tuple(map(str, record)) for record in expected}


def local_roster_clients():
    from observer_weapon_pie import DEPOT

    clients = [
        controller for controller in u.ObjectIterator(u.SQPlayerController)
        if controller.get_path_name().startswith(DEPOT.rpartition("/")[0] + "/UEDPIE_")
        and not controller.has_authority() and controller.is_local_controller()
    ]
    assert len(clients) == 3
    return clients


def assert_live_panels(expected):
    clients = local_roster_clients()
    assert sum(bool(controller.is_admin_camera()) for controller in clients) == bool(expected)
    for controller in clients:
        for team, name in enumerate(("ObserverTeamOneRoster", "ObserverTeamTwoRoster"), 1):
            panel = controller.get_editor_property(name)
            if not controller.is_admin_camera():
                assert not panel
                assert not controller.get_editor_property("ObserverRosterSnapshot")
                continue
            assert panel and panel.is_in_viewport()
            rows = panel.get_editor_property("RosterRows").get_all_children()
            records = [record for record in expected if record[0] == team]
            actual = [
                tuple(str(row.get_editor_property(label).get_text()) for label in
                      ("NameLabel", "StatusLabel", "KillsLabel", "DeathsLabel", "RevivesLabel"))
                for row in rows
            ]
            assert actual == [tuple(map(str, record[1:6])) for record in records], actual
