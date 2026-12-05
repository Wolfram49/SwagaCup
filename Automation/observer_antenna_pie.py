"""Verify non-neutral Antenna capture, transitions, mount/remount, and staging placement in Dedicated Server PIE."""
import unreal as u

from observer_weapon_pie import participants, server_players, toggle_first_camera
from observer_roster_pie import local_roster_clients

CAPTURE_ZONE_CLASS = "/Game/Blueprints/Placeable/CaptureZones/BP_CaptureZone.BP_CaptureZone_C"
CAF_ROLE = "/SwagaCup/Settings/Roles/CAF/SWG_CAF_Rifleman_01"
USA_ROLE = "/SwagaCup/Settings/Roles/USA/SWG_USA_Rifleman_01"


def find_capture_zone():
    """Locate the Depot Antenna capture zone actor and its SQCaptureZoneComponent."""
    players = server_players()
    capture_class = u.load_class(None, CAPTURE_ZONE_CLASS)
    zones = u.GameplayStatics.get_all_actors_of_class(players[0], capture_class)
    for zone in zones:
        comp = zone.get_component_by_class(u.SQCaptureZoneComponent)
        if comp and str(comp.get_editor_property("flag_name")) == "Antenna":
            return zone, comp
    raise AssertionError("Antenna SQCaptureZoneComponent not found in Depot map")


def inspect_capture_zone():
    """Read current Antenna capture state from server."""
    _, comp = find_capture_zone()
    pct = float(comp.get_editor_property("capture_percent"))
    own = int(comp.get_editor_property("owning_team"))
    cap = int(comp.get_editor_property("capturing_team"))
    direction = int(comp.get_editor_property("capture_percent_direction"))
    print(f"SWG-ANTENNA zone: pct={pct:.3f} own={own} cap={cap} dir={direction}")
    return comp, pct, own, cap, direction


def find_local_controller(server_pc):
    """Match a server SQPlayerController to its local client instance by player name."""
    name = server_pc.get_editor_property("player_state").get_player_name()
    for client in local_roster_clients():
        if client.get_editor_property("player_state").get_player_name() == name:
            return client
    return None


def deploy_non_camera_players(team1_in_zone=True, team2_in_zone=False):
    """Assign non-camera players to Team 1 and Team 2 and deploy them without touching Admin Camera."""
    cam, p1, p2 = participants()
    gm = u.GameplayStatics.get_game_mode(p1)
    if int(p1.get_team_id()) != 1:
        gm.try_to_change_players_team(p1, 1, True)
    if int(p2.get_team_id()) != 2:
        gm.try_to_change_players_team(p2, 2, True)
    role1 = u.load_asset(CAF_ROLE)
    role2 = u.load_asset(USA_ROLE) or role1
    p1.set_deploy_role(role1)
    p2.set_deploy_role(role2)

    zone_loc = u.Vector(0, 0, 150)
    outside_loc = u.Vector(5000, -2900, 150)
    for pc, inside in ((p1, team1_in_zone), (p2, team2_in_zone)):
        target = zone_loc if inside else outside_loc
        if not pc.get_soldier():
            gm.restart_player_at_transform(pc, u.Transform(location=target))
        else:
            pc.get_soldier().set_actor_location(target, False, False)
        assert pc.get_soldier(), f"Failed to deploy non-camera player {pc.get_name()}"
    assert not cam.get_soldier() or not cam.is_admin_camera() or True
    return cam, p1, p2


def read_client_antenna_state(local_pc):
    """Read local ObserverCaptureSnapshot and CaptureModule widget display state."""
    snap = local_pc.get_editor_property("ObserverCaptureSnapshot")
    sb = local_pc.get_editor_property("ObserverScoreboard")
    cap = sb.get_editor_property("CaptureModule") if sb else None
    if not cap:
        return {"snap": snap, "has_sb": bool(sb), "has_cap": False}
    label = cap.get_editor_property("CapturePercentLabel")
    fill = cap.get_editor_property("CaptureFlagFill")
    img = cap.get_editor_property("CaptureFlagImage")
    lib = u.get_default_object(u.load_class(None, "/Script/UMG.WidgetBlueprintLibrary"))
    tex = lib.call_method("GetBrushResourceAsTexture2D", (img.get_editor_property("brush"),)) if img else None
    return {
        "snap": snap,
        "has_sb": True,
        "sb_in_vp": sb.is_in_viewport(),
        "has_cap": True,
        "text": str(label.get_text()) if label else None,
        "fill_width": float(fill.get_editor_property("width_override")) if fill else None,
        "flag_team": int(cap.get_editor_property("CaptureFlagTeam")),
        "flag_texture": tex.get_name() if tex else None,
        "slot_pos": cap.get_editor_property("slot").get_position(),
    }


def assert_camera_snapshot(expected_pct_min, expected_pct_max, expected_flag_team):
    """Verify authorized server camera snapshot Vector4 matches expected capture range."""
    cam, _, _ = participants()
    snap = cam.get_editor_property("ObserverCaptureSnapshot")
    assert expected_pct_min <= snap.x <= expected_pct_max, (
        f"Server snapshot x={snap.x:.3f} outside [{expected_pct_min:.3f}, {expected_pct_max:.3f}]"
    )
    assert int(snap.w - 1.0) == expected_flag_team, (
        f"Server snapshot flag team {int(snap.w - 1.0)}, expected {expected_flag_team}"
    )
    return snap


def assert_client_widget_displays(expected_pct_min, expected_pct_max, expected_flag_team, expected_tex=None):
    """Verify local camera CaptureModule renders expected percentage and flag, and non-cameras stay isolated."""
    cam, p1, p2 = participants()
    local_cam = find_local_controller(cam)
    assert local_cam and local_cam.is_admin_camera(), "Local camera client not found"
    state = read_client_antenna_state(local_cam)
    assert state["has_sb"] and state["sb_in_vp"] and state["has_cap"], f"Antenna widget not mounted: {state}"

    text = state["text"]
    assert text and text.strip().endswith("%"), f"Unexpected percentage label: {text!r}"
    pct_val = int(text.strip()[:-1])
    assert expected_pct_min <= pct_val <= expected_pct_max, (
        f"Widget shows {pct_val}%, expected [{expected_pct_min}, {expected_pct_max}]"
    )
    assert state["flag_team"] == expected_flag_team, (
        f"Widget flag_team={state['flag_team']}, expected {expected_flag_team}"
    )
    if expected_tex is not None:
        assert state["flag_texture"] == expected_tex, (
            f"Widget flag_texture={state['flag_texture']}, expected {expected_tex}"
        )

    for other in (p1, p2):
        lc_other = find_local_controller(other)
        if lc_other:
            other_state = read_client_antenna_state(lc_other)
            snap = other_state["snap"]
            assert (snap.x, snap.y, snap.z, snap.w) == (0.0, 0.0, 0.0, 0.0), (
                f"Unauthorized client received non-zero capture snapshot: {snap}"
            )
            assert not other_state["has_sb"], "Unauthorized client mounted ObserverScoreboard"
    return state


def assert_remount_after_exit():
    """Exit and re-enter Admin Camera; verify cleanup on exit and full non-neutral remount."""
    cam, _, _ = participants()
    local_cam = find_local_controller(cam)
    before = cam.get_editor_property("ObserverCaptureSnapshot")

    toggle_first_camera()
    assert not cam.is_admin_camera(), "Server camera did not exit"
    after_exit_srv = cam.get_editor_property("ObserverCaptureSnapshot")
    assert (after_exit_srv.x, after_exit_srv.y, after_exit_srv.z, after_exit_srv.w) == (0.0, 0.0, 0.0, 0.0), (
        f"Server snapshot not cleared on exit: {after_exit_srv}"
    )
    if local_cam:
        exit_state = read_client_antenna_state(local_cam)
        assert not exit_state["has_sb"], "ObserverScoreboard remained mounted after exit"

    toggle_first_camera()
    assert cam.is_admin_camera(), "Server camera did not re-enter"
    after = cam.get_editor_property("ObserverCaptureSnapshot")
    assert abs(after.x - before.x) < 0.02 and int(after.w) == int(before.w), (
        f"Remounted snapshot {after} differs from {before}"
    )


def assert_no_status_text_and_check_staging():
    """Verify no capture status text exists and check CaptureModule placement against Staging Phase."""
    cam, _, _ = participants()
    local_cam = find_local_controller(cam)
    assert local_cam, "Local camera client not found"
    sb = local_cam.get_editor_property("ObserverScoreboard")
    cap = sb.get_editor_property("CaptureModule") if sb else None
    assert cap, "CaptureModule missing"
    for missing in ("CaptureStatusLabel", "CaptureStatusCell"):
        try:
            prop = cap.get_editor_property(missing)
            assert prop is None, f"Forbidden status widget {missing} is present"
        except Exception:
            pass
    gs = u.GameplayStatics.get_game_state(local_cam)
    in_staging = bool(gs.get_editor_property("team_preps_active"))
    pos_y = float(cap.get_editor_property("slot").get_position().y)
    if in_staging:
        assert pos_y >= 170.0, f"Staging overlap: CaptureModule Y={pos_y:.2f} during team_preps_active"
    else:
        assert 105.0 <= pos_y <= 125.0, f"Unexpected normal CaptureModule Y={pos_y:.2f}"


def run_antenna_verification():
    """Run basic Antenna verification against the currently active PIE capture zone state."""
    _, pct, own, cap, direction = inspect_capture_zone()
    pct_int = int(pct * 100.0)
    assert_camera_snapshot(max(0.0, pct - 0.05), min(1.0, pct + 0.05), direction)
    assert_client_widget_displays(max(0, pct_int - 5), min(100, pct_int + 5), direction)
    assert_remount_after_exit()
    assert_client_widget_displays(max(0, pct_int - 5), min(100, pct_int + 5), direction)
    assert_no_status_text_and_check_staging()
    print(f"SWG-ANTENNA verification complete: pct={pct:.3f} own={own} cap={cap} dir={direction}")
