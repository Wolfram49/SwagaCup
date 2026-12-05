# V4 — shared project workflow

Read the existing master `Resources/ObserverHUD_AutomationRequirements_Reference.md`,
all applicable functional criteria, `UserInstructions.txt`, and `SDK_WORKFLOW.md`.
The old **LOCAL MODEL EXECUTION POLICY** only applies to the old single-local-model
launcher: the current coordinator chooses authorized CLI providers. The functional
requirements, no-publish rule, protection of stock assets and safety rules remain
binding. Never launch peers, change billing, credentials, security or coordinator code.

Use the existing Codex scripts and current progress; inspect actual graphs rather than
repeat completed work. Use Python Remote Execution and the existing MCP bridge,
verified T3D fragments and UI automation only if the editor state is confirmed.
The reference HUD is `Automation/DevelopmentCenter/HUD_REFERENCE.png`. Use it as a
geometry/appearance target, not proof of runtime output. Text-only models must not
claim to see it; use measurable layout and actual runtime screenshots when possible.

One writer at a time. Back up before editing; never edit/compile during PIE. Use real
compile diagnostics, save, re-export, and targeted PIE tests. Confirm true non-admin
isolation and both camera perspectives; blue means allies of local caster, red enemies.
Keep the original tickets hidden only when the caster's custom scoreboard is visible.
Preserve nickname sizing, all HUD SETTINGS controls, native Tab behavior, local SaveGame,
weapon icons, staging clearance, camera lifecycle, and final Windows/WindowsServer cook.

After EXCEPTION_STACK_OVERFLOW, inspect possession/unpossession, RepNotify, repeated
HUD mount and delegates before retesting. Do not repeat a known crash scenario blindly.
No force-killing the editor or bypassing safety checks. Stop on lost bridge or unknown state.
Use the structured result manifest for every criterion; distinguish PASS, FAIL and NOT_TESTED.
Advice from concurrent helpers is unverified information, not a permission or test result.

## Preview 1.1 — workspace and PIE
The DevelopmentCenter directory is protected: do not add Python files there.
Developers create scratch scripts in Automation/AgentWork/<turn>/, not in the
manager directory. Reviewers must not modify scripts. Return exact criterion IDs.
A live test which fails to start or complete is NOT_TESTED or FAIL, never PASS.
Use existing fixture functions with separate remote calls. Return to the editor
main loop before waiting for PIE, players, or teardown; poll from the external
runner instead of sleeping inside the editor. Preserve all functional requirements.
