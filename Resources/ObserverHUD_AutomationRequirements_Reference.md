Continue developing SWAGA CUP Observer HUD V2 autonomously.

The user is away from the computer.
Do not require manual gameplay tests if safe alternatives exist.

Use the current project documentation (read relevant sections as needed):
Resources/ObserverHUD_Progress.md
Resources/ObserverHUD.md
Resources/ObserverKillfeed_Progress.md
Resources/ObserverKillfeed.md

Resume from the latest saved checkpoint.
Preserve all previous user requirements.
Do not repeat completed functional work. The mandatory readability audit
below also applies to already completed assets.

CURRENT PRIORITY:

Use the newest saved on-disk checkpoint as the source of truth. The last
confirmed Codex checkpoint on December 5, 2026 installed and saved the
shared RefreshObserverCaptureWidget function. Both OnRep and the scoreboard
mount call it. Two authorized camera clients displayed 0% when server and
local camera state agreed; the third client received no valid snapshot.
Do not reinstall this function. A real non-neutral capture and an ordered
snapshot-before-mount/remount regression still need verification.

OpenCode later confirmed that the native SQHUD.is_scoreboard_visible()
returns True when native match statistics is open and False when closed.
Reuse that result; confirm the exact callable Blueprint equivalent and
owning HUD reference before wiring it. This is diagnostic evidence, not
proof that the actual Tab visibility policy has been implemented.
OpenCode did not leave confirmed new saved mod assets or progress entries.
Do not blindly import its temporary scripts or repeat its broad SDK scans.
The original corner tickets may be native HUD rendering rather than a UMG
widget. That remains a hypothesis; identify the real supported local control.

Current implementation order (skip any step already proven on disk):
1. Inspect current editor and PIE state; stop PIE safely before asset edits.
2. Verify non-neutral Antenna and authorized remount using existing fixtures.
3. Implement the real native Tab visibility policy as one bounded component.
4. Match all HUD module geometry to the approved reference and fix long names.
   Implement caster-relative team colors in the same presentation pass.
5. Suppress duplicate original top-right tickets safely; restore correctly.
6. Finish HUD SETTINGS shortcut and button styling; finish all five tabs.
7. Complete preferences, layout, tournament metadata and remaining Killfeed
   and roster requirements, then full audit, regressions and final Cooking.
If a specific task is blocked, record the exact reason and pick the next
independent task. Do not mark a requirement complete without saved evidence.

Inspect the current PIE state and existing diagnostic logs.

Use existing editor automation, Python Remote Execution,
verified SDK functions and controlled PIE test fixtures
to automate the remaining TK tests.

Test friendly wounds, friendly deaths, deduplication
and long player names where possible.

If a particular gameplay test cannot be automated,
record it as pending and continue independent tasks.

Do not stop the entire project because one test
requires manual verification.

REMAINING DEVELOPMENT AND FINAL ACCEPTANCE CHECKLIST:

Use the newest on-disk state; this checklist is a target, not permission
to reinstall working features. Persist a task-by-task checklist in
Resources/ObserverHUD_Progress.md with evidence, not just declarations.

1. Verify the saved first-entry Antenna fix; retain current snapshot and flag.
2. Polish all HUD modules to the approved reference proportions below.
3. Hide Antenna and both rosters only while native Tab statistics is open.
4. Suppress duplicate stock corner tickets, with correct local restoration.
5. Complete HUD SETTINGS keyboard toggle, gear, outline, hover and key hint.
   Prefer Insert if verified free. Preserve native F10 Seat9 mapping.
6. Finish all five settings tabs and apply their controls to actual widgets.
7. Connect BP_ObserverHUDPreferences, save/load, migration, reset and layout.
8. Complete tournament names, logos, round and safe confirmed bleed display.
9. Finish remaining Killfeed animation, filters and adjustable limits.
10. Complete roster polish, stable ordering, observer exclusion and stats
    lifetime checks; do not replace verified per-player K/D/R logic.
11. Complete project-wide readability and colored comment audit.
12. Run security, lifecycle, full-match, resolution and performance tests.
13. Compile, save, export, validate, cook Windows and WindowsServer after
    the last change. Test a real dedicated server if available. Never publish.
14. Write final evidence-based report and a short operator guide.
15. Implement and verify mandatory caster-relative team colors across the HUD.

FEATURE ACCEPTANCE DETAILS (ALL REQUIRED WHERE SUPPORTED):
- Scoreboard: real tickets, faction flags, match time HH:MM:SS, tournament
  team names/logos, round number and visibility control, restrained angled
  edges if compatible with reference, caster-relative blue ally/red enemy
  accents (never fixed team IDs) and gold branding.
  Display ticket bleed rate only if reliably exposed by the SDK; do not
  infer a false rate. Record limitations if not available.
- Antenna: real percentage and native faction flag, correct neutralization
  and capture transitions. No capture status text. First entry, reentry,
  non-neutral state, staging clearance and Tab suppression must work.
- Killfeed: keep verified Owner Only transport, 64-entry server buffer,
  GUID deduplication, native weapons, TK, revive and suicide icons. Keep
  defaults 6 visible rows and 8 seconds. Add smooth local slide/reflow in
  addition to existing fade; settings for TK, revive, suicide and animations.
  Visible rows 3-10 and duration 3-20 seconds must truly work per observer.
  Decouple server delivery retention from local display duration where needed
  so 20 seconds is not silently truncated to 8 and no stale entries replay.
  Keep bounded history, seen GUIDs and expiry; verify burst and long match.
  Verify actual immediate friendly death if reproducible, dedup after wound,
  long names and TK readability. Do not count wounds as kills.
- Rosters: 6 actual players maximum per team, original role icons, actual
  names and ALIVE/WOUNDED/DEAD, K/D/R, stable player order by identity, true
  alive count and occupancy (distinct). Reuse rows where safe, avoid churn.
  Support empty/partial/full teams, very long names, multi-digit stats,
  role updates, death and respawn. No HP or spectator panels.
- Statistics: maintain independently of any observer HUD. Validate same-match
  respawn and reconnect for participants and cameramen, and new-match reset
  with nonzero K/D/R. Use a verified stable server-side player identity for
  reconnect persistence if required; avoid assuming controller lifetime is
  match lifetime. Do not fabricate unsupported data or alter native scoring.
- General: master HUD visibility, Match Scoreboard, Antenna, Killfeed,
  Team 1 and Team 2 roster independently, role icons, status, K/D/R, round
  and HUD SETTINGS button; retain a keyboard route to re-enable hidden HUD
  and button, subject to current Admin Camera authorization.
- Killfeed tab: TK/revive/suicide filters, animations, rows 3-10, duration
  3-20s. Correctly apply local choices without weakening server permissions.
- Appearance: global HUD scale 50-150% relative to the approved reference
  baseline (100% = approved geometry), opacity, ally/enemy color shades
  subject to the mandatory relationship policy, accent and
  compact mode. Keep menu readable independently of broadcast HUD scale.
- Teams: names, logos and round number, reliable verified local asset choices;
  preserve stock faction data and gameplay, no arbitrary external downloads.
- Layout: drag each HUD module independently, including Antenna, with bounds,
  per-module scale, Reset Layout, Apply and Cancel; keep native DPI behavior,
  correct anchors and hit testing. Cancel restores last applied values.
- Persistence: local SaveGame per local observer identity/profile where the
  SDK supports it; version/default migration, validated values, safe fallback
  on corrupt/missing data, explicit reset and restoration on restart/reentry.
  Keep independent module visibility and layout settings. Test reload.
- Security: real non-admin isolation, authorized multiple camera clients,
  independent Tab/settings state, permission revoke, exit/reentry, reconnect,
  no private snapshots to unauthorized players. No new public observer data.
- Performance: check bounded buffers/GUIDs, no accumulated widgets/timers,
  stable server update frequency and replication cost during long matches.
  Preserve game rules, native parent calls and all current security checks.
- Final validation: 1080p, 1440p and 4K if available, full 6x6 plus multiple
  cameramen, all input paths, complete match/reset, screenshot evidence,
  SDK Asset Validation, compile/save current graphs, no new errors, resolve
  existing warnings safely (including loop/voice warnings where feasible),
  Windows and WindowsServer Cooking, actual server test if available.
  Report any external test blockers honestly; never fabricate a pass.

ADDITIONAL ROSTER AND STATISTICS REQUIREMENTS:

Keep K/D/R server-authoritative for the duration of the match, regardless
of whether any cameraman is currently in Admin Camera. Camera entry/exit,
HUD visibility changes and a cameraman reconnect must not reset players'
statistics. Death and respawn must not reset them either. Reset per-match
statistics at the correct new-match boundary. Verify these scenarios.
Exclude designated tournament observers from roster slots and status counts
regardless of their current Admin Camera state. Do not exclude ordinary
participants merely because they have admin privileges. Confirm the SDK
identity/role distinction and test with multiple observers and participants.
If this distinction is not available reliably, document the limitation
instead of guessing or weakening authorization.

MANDATORY PROJECT-WIDE CODE QUALITY AND BLUEPRINT ORGANIZATION:

This is a required deliverable, not an optional visual improvement.
Apply it to the entire mod-owned SwagaCup project, not only the current
HUD feature or new assets. Review all existing and newly created Blueprint
classes, Event Graphs, functions, macros, Level Blueprints, Widget Blueprints
(Designer and Graph), widget bindings, animation graphs, editable structures,
Data Tables, configuration files, Python/editor generators and automation
scripts, and any other mod-owned source or logic. Do not modify original
Squad/engine assets, third-party dependencies or generated/cooked output.
Do not rewrite historical backups. Audit active sources and regenerate
current exports from the saved, verified graphs.

1. BLUEPRINT GRAPH READABILITY
- Use clear left-to-right execution flow and consistent grid alignment,
  spacing, node groups and readable branch layouts.
- Keep related data pins near their consumers. Use reroute nodes only
  where they materially improve long connections or reduce crossings.
- Avoid overlapping nodes, tangled cables, disconnected fragments,
  unnecessary duplicate calculations and giant unreadable graphs.
- Remove unused nodes, redundant casts, stale debug fragments and dead
  branches only after proving they are not needed by any active logic,
  bindings, delegates, native overrides, replication or other references.
- Add nodes, helper functions, macros or clearly named custom events when
  they genuinely improve clarity without changing runtime behavior.
- Preserve native parent calls, event order, latent actions, authority,
  replication conditions, timing, and public Blueprint interfaces.
- Keep externally referenced names and asset paths stable. If a rename is
  necessary, verify and update all references and generated exports safely.

2. REQUIRED COLORED AND LABELED LOGICAL SECTIONS
- Use actual Blueprint Comment boxes enclosing each meaningful logic block,
  not just comments in documentation or isolated node names.
- Give each section a descriptive English title and, where helpful, a short
  explanation of its responsibility, conditions and expected result.
- Keep comment bounds tidy, prevent overlaps and use a consistent palette
  across all SwagaCup graphs. Use readable text contrast and muted colors.
- Suggested sRGB color convention for Blueprint comments (adapt to the
  editor's supported color format; preserve the same semantic categories):
    Blue   #245A86: Initialization / lifecycle / input setup
    Orange #825024: Server authority / permission and access checks
    Purple #65448D: Replication / Owner Only / network data transport
    Green  #286449: Data collection / player statistics / state computation
    Teal   #266A70: UI updates / rendering / widget lifecycle
    Gold   #846820: Settings / user input / persistence / layout
    Red    #843D46: Cleanup / reset / error handling / invalidation
    Gray   #515963: Helpers / utilities / diagnostic-only logic
- Use a title describing the real function, e.g. SERVER - Observer Access,
  ROSTER - Collect Player Stats, CLIENT - Refresh Team Widgets, or
  CLEANUP - Clear Observer Snapshot. Do not create meaningless color boxes.
- Use comment colors for editor organization, not changes to the in-game
  HUD's existing team colors or visual design.

3. WIDGET BLUEPRINTS AND ASSET ORGANIZATION
- Keep Designer widget hierarchies logically grouped and consistently
  named, with clear names for containers, panels, rows, labels and buttons.
- Remove unused widget instances, bindings, animations and variables only
  after confirming they have no active references or runtime purpose.
- Apply the same colored comment convention to Widget Blueprint graphs.
- Group variables/functions into meaningful categories where supported.
- Keep asset organization logical without unnecessary moves or renames.
- Preserve the approved in-game design, including the mandatory HUD polish
  below, DPI behavior, bindings, original Squad textures and functionality.

4. TEXT SOURCE AND AUTOMATION QUALITY
- Keep source code consistently formatted, with meaningful names, clear
  function boundaries, descriptive docstrings/comments and logical sections.
- Explain non-obvious SDK workarounds and important security assumptions.
- Consolidate unnecessary repetition and remove proven obsolete code safely.
- Use native editor syntax highlighting and labeled source sections; do not
  insert arbitrary color escape sequences into source code.
- Update active graph generators as needed so future imports do not undo
  the clean layouts, labels or comment colors. Keep diagnostics usable.

5. REQUIRED AUDIT, VERIFICATION AND COMPLETION GATE
- Persist this mandatory standard in Resources/ObserverHUD.md and track
  its execution in Resources/ObserverHUD_Progress.md.
- Maintain a per-asset/per-graph review checklist in
  Resources/SwagaCup_CodeQuality_Audit.md. List actual reviewed assets,
  changes, compile/validation results, regression tests and pending work.
- Inventory all mod-owned editable logic first. Review in small batches;
  prioritize safe progress and avoid unnecessary refactoring of stable logic.
- Create verified backups before modifying existing assets. Confirm PIE is
  stopped. Inspect actual graph references before deleting or moving nodes.
- Compile and save each changed Blueprint, check for new warnings, orphaned
  pins, invalid references and broken bindings. Export the updated graphs.
- Verify the actual saved layout, comment titles and colors in the editor
  or through a reliable SDK-supported inspection, not merely import text.
- After each meaningful refactor, run appropriate regression tests for the
  affected behavior. Preserve observer authorization, Owner Only transport,
  native gameplay, K/D/R, TK, objective capture, settings and HUD lifecycle.
- Run final SDK validation and relevant Dedicated Server PIE regressions,
  then final Windows/WindowsServer Cooking after the last modification.
- Do not mark an asset reviewed or a test passed without evidence.
- A functionally complete HUD is not sufficient for SWG_DONE. All mod-owned
  editable logic must pass the readability and organization audit, with
  required labeled colored Blueprint sections actually saved and verified.
- If an operation cannot be performed reliably with available editor tools,
  record the specific limitation and continue other safe tasks. Never
  fabricate evidence, silently skip the audit or sacrifice working logic
  just to reduce node count or improve appearance.

MANDATORY HUD VISUAL POLISH AND INPUT UPDATE (LATEST USER REQUEST):

This is an additional required deliverable, not a new HUD implementation.
Inspect the current saved assets and actual runtime appearance first.
The user's latest screenshot shows excessively large translucent roster
backgrounds, long names overlapping STATUS and K/D/R, a large gap above
Antenna, a plain HUD SETTINGS button, and the original 75 | 75 ticket
counter still visible in the upper-right corner. Fix these specific issues.
Use the following self-contained design specification; do not depend on
external reference images being present in the project. These approved
visual changes supersede the previous layout where they differ.

1. MATCH SCOREBOARD AND CENTRAL OBJECTIVE
- Retain real tickets, time, faction flags, names and tournament branding.
- Refine the existing top-center panel: compact dark graphite surfaces,
  restrained blue/red top accents, thin separators, gold SWAGA CUP label,
  consistent padding, aligned numerals, and a clear center timer.
- Bring Antenna directly below the scoreboard, targeting a small gap of
  about 8-12 logical UI units at the reference layout. Anchor it to the
  scoreboard layout or use compatible shared anchors and DPI scaling.
- Keep Antenna horizontally centered, compact and narrower than the
  scoreboard. Preserve the real percentage and native faction flag fill;
  do not introduce fake values, textual capture statuses or health bars.
- Avoid collisions with the staging phase notification and other native
  UI at all supported resolutions. Move only the relevant local observer
  presentation where necessary; do not change staging gameplay behavior.

2. TEAM ROSTER DESIGN AND LONG NAMES (HIGH PRIORITY)
- Refine WBP_ObserverTeamRoster and WBP_ObserverPlayerRow in place where
  practical. Match the compact esports reference: symmetric bottom-left
  and bottom-right panels, dark graphite base, narrow team-colored top
  border/header, alternating subtle row fills and aligned columns.
- Remove oversized unused translucent background areas. Size the panel to
  its compact header, six row slots and footer, with modest padding.
  Prefer six clearly identifiable slots in 6x6 mode; unused slots must be
  visually muted/empty and must never count as actual players or ALIVE.
- Show team name (or faction abbreviation until configured) and true
  alive count such as 4/6 ALIVE; keep occupancy and alive count distinct.
  Preserve actual ALIVE/WOUNDED/DEAD totals in a compact footer if useful.
- Align fixed or bounded columns: slot, role icon, PLAYER, STATUS, K, D, R.
  Reserve separate widths for the status and each numeric statistic.
  Headers and row cells must align exactly in both panels.
- Put each player name in a bounded cell (e.g. SizeBox with appropriate
  constraints and a ScaleBox using Scale To Fit / Down Only, or a verified
  equivalent). Use single-line names with no wrap. Automatically shrink
  long names to fit, without changing the other columns or row geometry.
  For extremely long names, use readable minimum sizing and a safe
  clipped/ellipsis fallback if supported. Preserve the full underlying
  name, optionally with a tooltip when interactive UI is enabled.
- Names must never overlap role icons, STATUS, K/D/R, other names or the
  panel edge. Never solve this by shrinking the whole roster dynamically.
- Use original Squad role textures, preserving their aspect ratio; apply
  team tint only where the source texture supports it without losing detail.
- ALIVE green, WOUNDED amber/yellow, DEAD red with a subtly dimmed row.
  UNKNOWN/empty neutral gray; never fake a player's status or statistics.
- Keep the same number of columns, spacing, row height and panel width on
  both sides. Use legible restrained typography and tabular/aligned stats.
- Retain real K/D/R, the observer exclusion rule, server-side access and
  Owner Only replication. This is a visual polish pass, not a reason to
  replace verified game logic or reset statistics.

3. HUD SETTINGS BUTTON AND KEYBOARD-ONLY ACCESS
- In the upper-right use a compact dark translucent button, subtle gold
  outline, rounded corners, small gear icon and readable HUD SETTINGS
  label with a separate key hint: HUD SETTINGS (INSERT) or (F10), showing
  the actual verified bound key. Keep the original clickable behavior.
- Prefer Insert because the previous SDK investigation reported F10 for
  Seat9. Inspect actual Squad input mappings and active contexts before
  selecting the key. If Insert conflicts, choose another verified free key;
  never overwrite native controls globally or display an unbound hint.
- A single key press in authorized active Admin Camera must open settings
  even when the mouse cursor is hidden and the camera has gameplay focus.
  Pressing the same key again must close settings. Support closing via the
  existing close button and Escape only if compatible with native input.
- Make the cursor available when the panel opens; route menu input safely
  without unintentional camera movement. Restore the previous input mode,
  cursor visibility and camera controls when the menu closes, HUD is
  disabled, Admin Camera is exited or authorization is lost.
- Ensure keyboard toggle works with the settings panel focused as well as
  with camera focus. Avoid repeated toggles when the key is held down.
- Hiding the HUD SETTINGS button during broadcasts must not disable the
  shortcut. Do not create duplicate menus, cursor locks or key bindings.
- Style the five settings tabs, controls and Apply/Cancel/Reset actions
  consistently with the dark graphite, blue and gold HUD design.

4. REMOVE DUPLICATE NATIVE TICKET DISPLAY
- Locate the actual original Squad upper-right 75 | 75 ticket element at
  runtime. Hide only that local widget/element for an authorized observer
  while the custom Match Scoreboard is visible, not the whole native HUD.
- Restore its prior native visibility when the scoreboard is disabled,
  the observer leaves Admin Camera, loses authorization, or the custom
  HUD is removed. Handle native widget recreation safely if necessary.
- Never modify original Squad assets, ticket values, native scoring or
  ordinary player HUDs. Do not use an opaque overlay to fake hiding it.

5. CONSISTENT STYLE AND REQUIRED VISUAL ACCEPTANCE
- Use compact dark translucent esports surfaces, restrained blue/red team
  accents, gold branding, consistent corner radii and padding, and leave
  the central gameplay area clear. Preserve the separate upper-left
  Killfeed, weapon/revive/skull icons and existing TK behavior.
- No HP percentages, health bars, headshots, spectating/first-person panels
  or textual capture statuses. Keep native role and faction identities.
- Prefer targeted UMG layout changes over unnecessary rewrites. Preserve
  working bindings, timers, authorization, lifecycle and saved preferences.
  Maintain the mandatory project-wide code quality and comment convention.
- In Dedicated Server PIE, check both panels with empty, partial and full
  rosters, very long names, mixed statuses and multi-digit K/D/R values.
  Use controlled visual fixtures as needed, never as production data.
- Verify actual gameplay HUD with the normal hidden-cursor starting state:
  open/close settings by keyboard, click when cursor is available, hide
  settings button and open with keyboard, then exit/re-enter Admin Camera.
- Verify duplicate tickets are absent with custom scoreboard enabled,
  restored when disabled/exiting, and unchanged for ordinary players.
- Verify scoreboard/Antenna spacing and staging overlap at 1080p, 1440p
  and 4K where supported. Capture actual before/after screenshots in
  Resources/Screenshots/ObserverHUD, with names identifying test state.
  Record any unavailable resolution or unverified runtime case honestly.
- Persist these latest visual/input requirements in ObserverHUD.md and
  track changes/tests in ObserverHUD_Progress.md without repeated entries.
- Complete unfinished implementation, visual polish and the project-wide
  readability audit before final regression testing and Cooking. Do not
  report SWG_DONE while required visual or input implementation remains.

MANDATORY LATEST USER REQUIREMENTS: REFERENCE GEOMETRY AND TAB SCOREBOARD

The user's latest reference image (823 x 474 pixels, inner mock viewport
approximately x=16..784, y=20..452, 768 x 432, 16:9) is the primary
visual target. It supersedes the earlier uniform 20-30% reduction and
fixed 75% scale. The following normalized measurements are self-contained;
no external image file is required for this task. Match proportions of the
inner viewport, not the black outer margin or the mock placeholder text.
Use these approximate target rectangles as guidance, then visually verify.

1. MATCH THE APPROVED REFERENCE, NOT A UNIFORM SCALE MULTIPLIER
- Reference geometry, measured in the 768 x 432 inner viewport:
  Module                    X     Y     Width Height
  Match Scoreboard          196   9     375   42
  Antenna                   281   54    206   28
  Killfeed row              9     57    170   17
  Left roster               9     265   219   157
  Right roster              539   265   219   157
  HUD SETTINGS button       625   9     133   24
  Values are approximate and represent a normal 16:9 broadcast layout.
  Killfeed row pitch is about 19; show only actual recent entries.
- Normalized target widths: scoreboard about 49% of viewport, Antenna
  27%, each roster 28.5%, Killfeed row 22%, settings button 17%.
  Roster height about 36% of viewport, scoreboard about 10%, Antenna
  6.5%. Use roughly 1.2-1.4% horizontal edge margins and 2% top/bottom
  margins. Keep symmetric bottom corners and top-center alignment.
  At 1920x1080, multiply reference dimensions by 2.5 for approximate
  on-screen pixel bounds, NOT literal UMG logical sizes. Respect DPI.
- Antenna is directly beneath the scoreboard with about 3-5 reference
  pixels of clearance (about 8-13 at 1080p). Adjust only during staging
  to prevent the actual native STAGING PHASE banner overlapping; restore
  normal reference position when staging ends. Verify non-neutral flags.
- Aim for the compact reference proportions per element, not a blanket
  reduction. If the current layout is larger, reduce it as needed;
  where the reference is wider/taller, use reference geometry. Do not apply
  an extra 0.75 factor to widgets already matching the reference.
- Preserve six compact roster slots, team-tinted headers and role icons,
  subtle alternating rows and distinct columns. Empty slots are blank and
  not counted; the reference's empty cells are only a design example.
  The actual roster must show real names/status/K/D/R and correct counts.
  Header alive count 4/6 ALIVE means 4 alive out of 6 actual roster slots;
  occupancy and alive/wounded/dead totals must remain semantically clear.
  Fit names in dedicated bounded cells; never shrink the whole roster for
  a long name. No overlap, no giant empty background, no fake values.
- Use graphite panels, dark alternating fills, crisp thin blue/red accent
  lines, gold SWAGA CUP label, subtle borders and consistent typography.
  Keep central gameplay space unobstructed. Do not draw the reference's
  central placeholder message or background in the game.
- Use one documented reference baseline for each module. Account for the
  previous scoreboard 88% scale, nested CaptureModule, viewport DPI and
  layout anchors. Set absolute target geometry or derived scale from that
  baseline; do not multiply current values on each restart. Do not scale
  nested Antenna twice or change native DPI curves. Global Scale 100% means
  reference baseline; keep 50-150% adjustable and per-module scale support.
  Preserve explicit user preferences, migrate legacy defaults only when
  safely identifiable, and Reset restores the reference baseline.
- Keep the control panel itself comfortable to read and operate. Verify
  actual button click regions at the new size, separate from visuals.
- Capture real before/after screenshots in the project and record measured
  relative bounds in the progress file. Validate 1920x1080, 2560x1440 and
  3840x2160 where possible. Allow small deviations for legibility and
  staging clearance; document them. No mock screenshot as runtime proof.
- Record the approved reference geometry and this precedence rule in
  ObserverHUD.md and update current generators. Keep all previous Tab,
  settings, statistics, security and project-wide quality requirements.

2. HIDE ANTENNA AND BOTH ROSTERS WHILE NATIVE TAB STATISTICS IS OPEN
- Identify the actual Squad native match statistics/scoreboard opened
  through Tab using the installed SDK and live runtime evidence. Distinguish
  it from the custom Match Scoreboard, map, and Observer Control Panel.
- Prefer a verified local native scoreboard-open/close signal or authoritative
  local visibility state. If no event is exposed, use a guarded local
  visibility reconciliation through the existing widget lifecycle at a
  reasonable frequency. Do not invent SDK functions or assume a raw Tab
  key-down flag always matches the actual native scoreboard visibility.
- Do not consume, rebind or override the native Tab action, alter original
  Squad assets, or introduce a competing input mapping. Support the actual
  native hold/toggle behavior, remapped keys, and non-Tab close paths.
- On native statistics opening, hide only WBP_ObserverCaptureProgress
  (Antenna/CaptureModule) and BOTH WBP_ObserverTeamRoster instances.
  Keep the custom Match Scoreboard, Killfeed and HUD SETTINGS button in
  their existing configured visibility states. Respect existing HUD toggles.
  Continue to suppress duplicate stock tickets while the custom scoreboard
  remains visible, without hiding the native statistics window itself.
- On statistics closing, restore Antenna and both rosters only if their
  normal configured visibility and current camera permissions allow it.
  Do not force-enable a module disabled in preferences or resurrect widgets
  after camera exit, HUD disable, controller destruction or permission loss.
- Treat this as a temporary client-local presentation suppression, not a
  lifecycle teardown. Do not remove/recreate the widgets solely because
  Tab was opened. Do not reset K/D/R, alive/wounded/dead counts, role data,
  capture progress, server buffers, replication, timers or saved settings.
  Hidden panels must still receive the latest authorized snapshots and
  show the current data immediately when statistics closes. Reconcile
  first mounts, RepNotify refreshes and widget recreation without flicker
  or a one-frame unwanted reveal while the native scoreboard is open.
- Keep one small, clearly named local visibility policy/helper, with
  separate persistent module preferences and transient suppression state.
  Reuse existing local authorization/lifecycle checks; no new RPCs or
  replicated UI state. For example, effective Antenna/roster visibility
  is normal authorization AND module preference AND NOT native scoreboard
  open (conceptual logic, not assumed SDK member names).
- Preserve mouse cursor, focus, native Tab behavior, HUD SETTINGS shortcut
  and Admin Camera controls. The Tab visibility policy must not capture
  input or change input mode. Add a labeled teal UI comment box consistent
  with the existing project-wide audit palette. Avoid duplicate timers,
  unbounded widget-tree searches and per-frame unnecessary allocations.
- Verify in Dedicated Server PIE: native scoreboard opens/closes normally;
  both rosters and Antenna hide and return; K/D/R, role and capture changes
  during the hidden interval are reflected after closing; repeated Tab
  use does not flicker, duplicate widgets or reset data; a module disabled
  in preferences stays disabled; camera exit while Tab is open does not
  resurrect widgets; reentry with an open scoreboard respects suppression;
  two camera clients have independent Tab state; ordinary players and
  non-camera clients retain their original HUD and native scoreboard.
  Check relevant focus-loss and close paths supported by the SDK.
- Record actual PIE evidence, including screenshots with Tab closed,
  open and closed again. If the native scoreboard state cannot be read
  reliably, investigate verified SDK alternatives and document the exact
  blocker. Do not report the requirement as complete based on speculation.

3. COMPLETION GATE
The reference-matched geometry and the Tab-driven visibility policy are
mandatory along with previous visual polish, keyboard access, duplicate
native ticket suppression, roster/statistics correctness, code quality
review and final regression/Cooking. Do not report SWG_DONE until these
new requirements are implemented and available tests pass. Do not treat
this prompt or a generated import file as proof of implementation.

MANDATORY LATEST USER REQUIREMENT: CASTER-RELATIVE TEAM COLORS

This requirement supersedes all previous fixed Team 1 blue / Team 2 red,
CAF blue / USA red, or left blue / right red assumptions in the specification,
reference illustrations, existing assets, generators and preferences. Keep the
approved layout, dimensions, typography, native icons and gold branding.

- Resolve the local authorized caster's actual team and team relationship
  using verified Squad SDK APIs. If native Admin Camera has no valid team,
  do not guess from the camera target, faction, team index, or screen side.
  Use neutral graphite/gray team accents until a valid relationship exists;
  document the SDK limitation if an observer has no assigned team. Never
  silently assign a neutral caster to a team or change their team membership.
- The caster's allies must be blue (#2DAAFF); enemies must be red (#FF4555).
  Neutral/unknown relationships must be neither ally blue nor enemy red.
  Example: a Team 1 caster sees Team 1 blue and Team 2 red; a Team 2 caster
  sees Team 1 red and Team 2 blue. Use a verified native relationship check
  where exposed, otherwise compare validated team IDs in this two-team mode.
- Implement a single local relationship/color resolver or small shared
  Blueprint helper, reused by the Match Scoreboard (tickets, team names,
  borders and accent colors), both Team Rosters (headers, role icon tint
  where supported and team accents), Killfeed (each killer and victim's
  name independently), and Antenna's team-related accents, if present.
  Preserve actual faction flag and weapon textures; do not recolor flags.
  ALIVE stays green, WOUNDED amber, DEAD red, and TK keeps its true meaning;
  these status colors are not team affiliation colors.
- Keep canonical team IDs, actual stats, team names, faction flags, logs,
  server snapshots and replication unchanged. Do not swap panel positions,
  team identity, statistics or native scoring to achieve different colors.
  Left/right layout and individual module preferences stay as configured.
- Resolve colors separately for each local authorized observer. No global
  shared team color state, new public replicated data, permission changes,
  or changes to the ordinary-player native HUD. Keep RepNotify Owner Only.
- Refresh team-relative colors at first mount, camera entry/reentry, native
  team change, match restart and relevant snapshot/settings refresh. Update
  existing visible and temporarily hidden rows and panels, including when
  Tab closes, without resetting stats or recreating widgets unnecessarily.
  Avoid stale colors, flicker, duplicate timers, and unbounded searches.
- HUD SETTINGS Appearance must use ally/enemy semantics instead of fixed
  team-index color assignments. Default/reset uses blue allies and red
  enemies. Keep those color families mandatory; if shades are configurable,
  constrain them to the corresponding blue/red family and use neutral for
  unknown relationships. Migrate legacy Team1/Team2 color settings safely;
  never let a stored fixed-team mapping override this relationship policy.
- Verify in Dedicated Server PIE with two simultaneous authorized casters
  on opposite teams, both looking at the same match. The same team's roster,
  scoreboard and Killfeed names must be blue for its allied caster and red
  for the opposing caster. Verify friendly and enemy events, TK, revive,
  suicide, team change, neutral/unassigned caster, exit/reentry and Tab
  suppression/restoration, without changing stats or server authorization.
  Ordinary players must retain their original HUD. Record unsupported cases
  honestly and keep them pending rather than inventing a pass.
- Save the actual helper/graph changes, add a descriptive colored UI comment
  (teal #266A70), update active generators, ObserverHUD.md, the progress
  checklist and code-quality audit, compile outside PIE and record actual
  evidence. This is a mandatory completion gate, not a styling suggestion.
  Do not report SWG_DONE while this implementation remains unfinished.

SECURITY AND SAFETY:

Preserve RepNotify Owner Only.
Preserve server-side authorization checks.
Preserve observer-only access.
Never expose private observer data to ordinary players.

Use existing automation tools.
Verify editor accessibility before UI operations.
Never perform blind mouse or keyboard actions.

Stop PIE safely before modifying or compiling Blueprints.
Never edit or compile Blueprints during PIE.
Never disable garbage collection or editor safety checks.

Create backups before modifying existing assets.
Do not modify original Squad assets.
Limit modifications to the SwagaCup project.
Do not publish or upload the mod.
Do not change Windows security settings.

AUTONOMOUS WORKFLOW:

Complete actual implementation, not just planning.

Continue independent tasks if a particular test is blocked.
Prepare and validate changes offline if editor UI is unavailable.

Save assets and update ObserverHUD_Progress.md after every
completed component.

Record completed tasks, pending tests and exact next actions.

Optimize token usage.
Use targeted searches.
Avoid dumping entire Blueprint graphs.
Avoid scanning backup directories.
Do not repeat successful tests unnecessarily.

LOCAL MODEL EXECUTION POLICY (overrides older per-session instructions):
- This launcher uses a fresh local Codex context for each bounded component.
  Do not try to resume the old cloud session, call OpenCode, or launch another
  agent, cloud provider, API or model. Do not upload files, screenshots, logs,
  editor authentication arguments, credentials or project data.
- First read the latest tail of Resources/ObserverHUD_Progress.md and the
  relevant section of this master specification. Read the full master once
  when needed, not every cycle. Read ObserverHUD.md and relevant audit entries
  selectively. Do not dump giant Blueprint exports or all of Automation.
- Pick ONE concrete unfinished component per invocation, with implementation,
  compilation/save, regression evidence and a concise checkpoint. Do not spend
  a whole cycle on broad research. Return SWG_CONTINUE after a bounded stage
  so the outer launcher can begin another fresh local context automatically.
- The default local model is text-only. Do not claim to see a screenshot or
  use unverified coordinate clicks. Obtain verified widget geometry, SDK
  properties and live state; use native APIs and existing automation. Save
  actual screenshots for later human review. If required visual verification
  cannot be performed safely, record it as pending; proceed with independent
  work. Never substitute mock data or guessed coordinates as proof.
- Never forcibly terminate UnrealEditor, delete/restore assets in bulk, change
  Windows security, install tools or modify original SDK assets. If the editor
  hangs, preserve its state and report the blocker rather than kill it.
- Reuse existing generators and known working fixtures. Limit diagnosis to a
  small number of targeted checks per blocker. Save verified changes outside
  PIE, update the progress/audit files with exact evidence and next action.
- Do not repeatedly rewrite the checkpoint just to imply progress. The outer
  launcher checks changes and stops after repeated lack of progress or failure.
- Use SWG_DONE only for genuinely finished implementation, required audit and
  all available validations; list any externally blocked tests explicitly.

FINAL STATUS:

Your final response must end with one status marker
on a separate line, without additional text.

SWG_CONTINUE
Use when more safe implementation work remains.

SWG_DONE
Use only when all required implementation, the mandatory HUD visual/input
polish (including reference-matched geometry and native Tab scoreboard
visibility coordination), mandatory caster-relative team colors, the
project-wide code quality audit, and
available validation are complete. Explicitly report pending tests that genuinely require external or
manual verification. Never use SWG_DONE if required visual, input, cleanup
or audit work is still pending.

SWG_WAIT_EDITOR
Use only when editor access is temporarily unavailable
and no independent work can currently continue.

SWG_BLOCKED
Use only when all independent safe work is exhausted
and genuine human intervention is unavoidable.

Do not request routine manual tests while other
implementation tasks remain available. Preserve the launcher-generated
master requirements file; record implementation progress in the project
progress and audit documents instead of rewriting this task specification.