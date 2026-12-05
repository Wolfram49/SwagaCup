# Existing SwagaCup tools (inventory from uploaded archive)

Generators produce clipboard text; they do NOT install it. Designers mutate assets. PIE fixtures may mutate temporary game state. Never rerun all scripts or reinstall existing graphs. Review source and current saved state first.

Existing UI: `python Automation/squad_editor_ui.py list`; other actions require current handle, verified focus and often fresh templates. Existing remote bridge: `unreal-remote-mcp/server.py` (`run_unreal_python`).

## Automation/observer_combat_graph.py
Compose combat graphs from exports of the current Blueprint Editor.
Functions: class_path(name), blueprint(name), nodes_for(asset), serialized_pin(node, pin), connect_export(nodes, name, pin, other), retain(nodes, names), position(node, x, y), store(name, old, graph), loop(graph, label, x, y, obj), game_actor(graph, label, x, y, member, expected, all_actors), read_member(graph, label, x, y, member, obj, owner, self_type, category, container), manager_graph(), bool_func(graph, label, x, y, member, a, b), valid(graph, label, x, y, value), authority(graph, label, x, y, start), on_true(graph, label, x, y, start, condition), custom_event(graph, name, x, y, fields), map_pin(node, name, output), map_var(graph, label, x, y), map_call(graph, label, x, y, member, source, pure), controller_call(graph, label, x, y, subject, member, output, obj), build_entry(graph, label, x, y, target, victim_state, victim_team, event_type_pin, killer_state, killer_team), combat_lane(lane, start, victim, killer, event_type), publish_revive(lane, start, reviver, revived), ruleset_graph()

## Automation/observer_combat_pie.py
Load in the Squad Editor Python session to run a guarded Depot PIE probe.
Functions: log(), name(obj), flag(obj, member), snapshot(controller), widget_rows(controller)

## Automation/observer_control_navigation_graph.py
Generate menu tab handlers from the SDK's native component binding format.
Functions: button_clicked(graph, label, button, x, y, index, widget), close_panel_fragment(), build()

## Automation/observer_control_panel_designer.py
Create the Observer settings menu and separately mountable opener.
Functions: anchor(child, x, y, dx, dy), button(bp, parent, key, title, width, height, accent), opener(bp), panel(bp), build()

## Automation/observer_control_panel_fields.py
Add Observer settings controls to the existing menu outside PIE.
Functions: line(bp, parent, key, label), toggle(bp, page, key, title, checked), slider(bp, page, key, title, low, high, value, step), input_text(bp, page, key, title, hint), build()

## Automation/observer_damage_probe_graph.py
Create a temporary Blueprint binding to the native sparse damage delegate.
Functions: damage_probe()

## Automation/observer_designer.py
Run in Squad Editor Python to build the Observer Killfeed Designer trees.
Functions: ensure(blueprint, widget_class, name, parent), size_box(blueprint, parent, name, width), text_style(label, justification), feed(blueprint), row(blueprint), variable_status(widget, defaults), apply()

## Automation/observer_expiry_graph.py
Generate native Blueprint fragments for per-entry server expiry.
Functions: variable(graph, name, label, x, y, category, obj, subtype), deadlines(graph, label, x, y), array_call(graph, label, x, y, member, source, pure, category, subtype, obj), now(graph, label, x, y), expiry_sidecar(), expire_tick()

## Automation/observer_hud_capture_graph.py
Generate the Antenna snapshot and display graphs for Squad's native capture state.
Functions: assign(g, label, x, y, key, source, category, obj), method(g, label, x, y, owner, name, source, category, obj, output), op(g, label, x, y, name, category, left, right, default, result), vector(g, label, x, y, make), server(), widget(), notify()

## Automation/observer_hud_designer.py
Create or update the Observer HUD Designer assets in Squad Editor.
Functions: swatch(rgb, opacity), color(value), size(bp, parent, name, width, height), border(bp, parent, name, tint, padding), rounded(widget, radius), text(bp, parent, name, value, pixels, tint, bold, justify), centered(widget), scaled_label(bp, parent, stem, value, width, justify), flag(bp, parent, stem), team(bp, strip, index, accent, mirrored), make_asset(name), build_scoreboard(), build_capture(), mount_capture(), style_existing_feed()

## Automation/observer_hud_preferences.py
Create the local observer preferences SaveGame Blueprint outside PIE.
Functions: build()

## Automation/observer_hud_scoreboard_graph.py
Build the match scoreboard and attach it to the existing observer lifecycle.
Functions: lifecycle_event(g, member, x, y), target(g, label, y, event), string_to_text(g, label, x, y, value, default), int_to_text(g, label, x, y, integer), fmt_clock(g, state), team_nodes(g, start, state, team, y), scoreboard(), controller()

## Automation/observer_icon_graph.py
Generate the icon lookup fragment in the Observer feed row Blueprint.
Functions: image_graph()

## Automation/observer_killfeed_fade_graph.py
Stage the local Killfeed row entrance and exit opacity graph.

Import requires a Double member named ObserverRowBirthTime on the row.
The feed still owns removal, so the fade finishes at its eight-second deadline.
Functions: fade(graph, label, x, elapsed, start, end, first, last), generate()

## Automation/observer_revive_graph.py
Set the stock revive texture in the live row Blueprint export.
Functions: setter(graph, label, x, y, owner, member, target, source), render()

## Automation/observer_roster_collector_graph.py
Generate the authority-only collector for live Observer roster records.
Functions: literal_or_link(pin, value), binary(graph, label, member, left, right, result), select(graph, label, member, kind, condition, a, b), number_string(graph, label, value), array(graph, label, member, target, start, value), role_fallback(graph, current, state), build()

## Automation/observer_roster_counters_graph.py
Generate team counters from the roster rows actually rendered.
Functions: variable(status), append(graph, label, start, suffix), build()

## Automation/observer_roster_decode_graph.py
Decode a bounded replication snapshot into an individual team panel.
Functions: integer(g, label, x, y, member, src, literal, result), field(g, fields, base, offset), convert(g, label, offset, member, value, kind), build()

## Automation/observer_roster_designer.py
Build the compact Observer rosters outside PIE.
Functions: cell(bp, strip, name, width, height), player_row(bp), roster(bp), build()

## Automation/observer_roster_pie.py
Inspect the real roster contract during three-client Dedicated Server PIE.
Functions: describe(controller), collect_for(observer), verify(), publish_live_fixture(), exercise_two_revives(), assert_two_revives_in_roster(), restart_match_with_recorded_revives(), assert_restart_cleared_revives(), assert_roster_snapshot_before_mount(expected), local_roster_clients(), assert_live_panels(expected)

## Automation/observer_roster_placement_graph.py
Generate DPI-aware default placement for the two roster panels.
Functions: placement(graph, side, x, dx, y)

## Automation/observer_roster_presentation_graph.py
Generate presentation events for the two roster Widget Blueprints.
Functions: widget(graph, name, x, y, cls), set_text(graph, label, x, start, value), image_visibility(graph, label, y, target, start, visibility), player_row(), team_roster()

## Automation/observer_roster_receiver_graph.py
Generate a local roster receiver for the owner-only snapshot.
Functions: targeted(g, label, x, y, owner, member, target, start), apply(g, stem, x, y, number, panel, start, snapshot), team(g, sequence, hide, number, snapshot), split(g, label, x, y, start), build_mount_reconciliation(), build()

## Automation/observer_roster_revive_graph.py
Generate additive graphs for a match-local count of native revive events.
Functions: revive_count_comment(), build_match_reset(), build()

## Automation/observer_roster_role_icons.py
Import the original icons of SwagaCup's configured roster roles.
Functions: build()

## Automation/observer_roster_role_lookup_graph.py
Generate the local roster lookup for a replicated role object path.
Functions: generate()

## Automation/observer_roster_rows_graph.py
Generate bounded row construction and cleanup events for the roster panel.
Functions: bound_call(graph, label, x, y, owner, member, target, start, pure), build()

## Automation/observer_roster_timer_graph.py
Generate a one-second server timer for the live roster collector.
Functions: build()

## Automation/observer_roster_transport_graph.py
Generate the owner-only roster snapshot transport for BP_ObserverController.
Functions: size(graph, label, x, y, packet), write(graph, label, x, y, start, packet), timer(graph, label, x, y, member), build()

## Automation/observer_settings_lifecycle_graph.py
Generate local-only settings lifecycles for the two existing widgets.

The controller functions require nonreplicated references named ObserverSettingsButton
and ObserverControlPanel. The first function is called from the HUD tick sequence.
The second is called by the settings button. Both check current camera authorization.
Functions: widget_class(name), access(graph), make_widget(graph, name, member, start, x, y, order), build_open(), build_reconcile(), build_click(), build_input(), build()

## Automation/observer_settings_pie.py
Exercise the real settings widget bindings in three-client Dedicated Server PIE.
Functions: assert_settings_absent(), assert_settings_click_lifecycle()

## Automation/observer_suicide_graph.py
Add explicit suicide rows and the native scoreboard skull to live exports.
Functions: live_graph(asset), unlink(nodes, node, pin), coordinates(node), ruleset(), row()

## Automation/observer_teamkill_graph.py
Generate the native teamkill event routing and the row's TK label.
Functions: ruleset(), row()

## Automation/observer_transport_graph.py
Generate clipboard fragments for the Observer transport Blueprint.
Functions: new_id(), script_class(module, name), server_queue(), client_dedup(), reset_inactive()

## Automation/observer_weapon_icons.py
Index original Squad item icons for the Observer feed, outside PIE.
Functions: ensure_editor_world(), class_paths(package_prefix), icon_row(class_path), save_rows(rows), texture_path(row), prune_unshipped_icons(validator_log), write_rows(table, rows, row_struct), validate_rows(rows, row_struct), schedule_scan(apply, batch_size, package_prefix)

## Automation/observer_weapon_pie.py
Controlled damage fixtures for an existing three-client Depot PIE session.
Functions: server_players(), deploy(), toggle_first_camera(), participants(), rules_and_manager(pc), point_impact(attacker, victim, causer), impact_fixture(weapon_path, radial), crossed_impacts(), restore_victim(), suicide_fixture(), report_camera()

## Automation/observer_weapon_source_graph.py
Connect server-side damage receipts to the live kill/death Ruleset graph.
Functions: impact_map(node, name, value, output), impact_op(graph, label, x, y, op, value, soldier, item), typed_cast(graph, label, x, y, parent, result, source, start), soldier_value(graph, label, x, y, name, soldier, category, subtype), is_wounded(graph, label, x, y, soldier), current_frame(graph, label, x, y), bind_damage(graph, label, x, y, start, soldier, callback), capture_damage(graph), scan_existing_soldiers(graph, start, callback), combat_weapon(graph, nodes, member, wound, y), render(base)
