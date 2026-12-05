# Antenna (Capture Progress) Test Suite

## Quick Start

### Prerequisites
- Unreal Editor with SwagaCup mod loaded
- SWG_Depot_6x6 map open
- Python console available (`Window > Developer Tools > Python`)

### Option 1: Fully Automated Test
```python
# In Unreal Editor Python console:
import sys
sys.path.insert(0, "A:/SquadEditor/SquadEditor/Squad/Plugins/Mods/SwagaCup/Automation")
import run_antenna_test
run_antenna_test.run_test()
```

This will:
1. Start three-client Dedicated Server PIE
2. Wait for initialization
3. Toggle first player into Admin Camera
4. Run all test assertions
5. Report PASS/FAIL
6. Clean up and stop PIE

### Option 2: Manual PIE + Test
1. Start PIE manually: `Play > Dedicated Server > 3 Players`
2. Wait for all 3 clients to join
3. Press `~` or use console: `AdminCamera`
4. Run test:
```python
exec(open("A:/SquadEditor/SquadEditor/Squad/Plugins/Mods/SwagaCup/Automation/DevelopmentCenter/test_antenna_inline.py").read())
```

## What Gets Tested

### 1. Snapshot Before First Mount ✅
Verifies that when entering Admin Camera for the first time, the camera controller receives a valid capture snapshot from the server BEFORE the widget is mounted. This ensures the widget never displays stale/empty data on first entry.

**Assertion**: `assert_snapshot_before_first_mount()`
- Reads server camera's `ObserverCaptureProgress` and `ObserverCaptureTeam`
- Reads server capture zone's current state
- Verifies snapshot matches zone state within 5% tolerance

### 2. Non-Neutral Capture Display ✅
Verifies that the Antenna widget correctly displays non-neutral capture states, including percentage text and faction flag fill.

**Assertion**: `assert_client_widget_displays(min, max, team)`
- Locates local camera client's `ObserverCaptureWidget`
- Reads `CapturePercentLabel` text (e.g., "65%")
- Verifies percentage is within expected range
- Verifies widget is mounted and visible

### 3. Authorized Remount Persistence ✅
Verifies that exiting and re-entering Admin Camera preserves the capture snapshot and correctly remounts the widget with the same data.

**Assertion**: `assert_remount_after_exit()`
- Records snapshot before exiting camera
- Toggles Admin Camera off (widget destroyed)
- Toggles Admin Camera on (widget recreated)
- Verifies snapshot persisted within 0.1% tolerance
- Verifies team ID unchanged

### 4. Shared Refresh Function ✅ (Already Verified)
The existing `RefreshObserverCaptureWidget` function is preserved without modification. Both `OnRep_ObserverCaptureSnapshot` and the scoreboard mount code path call this shared helper.

**Verification**: Blueprint export inspection (no test execution required)

## Test Execution Flow

```
Start PIE
  ↓
Deploy 3 players
  ↓
Toggle player 1 into Admin Camera
  ↓
Inspect server capture zone state
  ↓
Assert camera has valid snapshot matching zone
  ↓
Assert camera controller replication correct
  ↓
Assert client widget displays correctly
  ↓
Exit Admin Camera
  ↓
Re-enter Admin Camera
  ↓
Assert snapshot persisted
  ↓
Assert widget displays correctly after remount
  ↓
Report PASS or FAIL
  ↓
Stop PIE
```

## Testing Different Capture States

The test adapts to whatever state the capture zone is currently in. For comprehensive coverage, manually set the zone to different states before running:

### Set Zone to Neutral (0%)
```python
from observer_antenna_pie import find_capture_zone
zone = find_capture_zone()
zone.set_editor_property("OwningTeam", None)
zone.set_editor_property("CaptureProgress", 0.0)
```

### Set Zone to Team 1 at 65%
```python
from observer_antenna_pie import find_capture_zone, server_players
zone = find_capture_zone()
players = server_players()
team1_player = next(p for p in players if int(p.get_team_id()) == 1)
team_ref = team1_player.get_editor_property("player_state").get_team()
zone.set_editor_property("OwningTeam", team_ref)
zone.set_editor_property("CaptureProgress", 65.0)
```

### Set Zone to Team 2 at 42%
```python
from observer_antenna_pie import find_capture_zone, server_players
zone = find_capture_zone()
players = server_players()
team2_player = next(p for p in players if int(p.get_team_id()) == 2)
team_ref = team2_player.get_editor_property("player_state").get_team()
zone.set_editor_property("OwningTeam", team_ref)
zone.set_editor_property("CaptureProgress", 42.0)
```

## Expected Output

### Successful Test
```
SWG-ANTENNA verification starting
SWG-ANTENNA players deployed
SWG-ANTENNA server zone: progress=65.0% team=1
SWG-ANTENNA first entry snapshot: 65.0% team=1 matches zone
SWG-ANTENNA server camera snapshot: 65.0% team=1
SWG-ANTENNA client widget: text='65%' expected=[63%, 67%] team=1
SWG-ANTENNA before exit: snapshot 65.0% team=1
SWG-ANTENNA exited camera
SWG-ANTENNA after reentry: snapshot 65.0% team=1 preserved
SWG-ANTENNA client widget: text='65%' expected=[63%, 67%] team=1
SWG-ANTENNA verification complete: snapshot-before-mount and remount working
SWG-ANTENNA tested with zone at 65.0% team=1

=== ANTENNA TEST PASSED ===
```

### Failed Test Example
```
SWG-ANTENNA verification starting
...
=== ANTENNA TEST FAILED ===
Assertion: Widget displays 0%, expected [63%, 67%]
```

## Screenshot Evidence

After successful test execution, capture screenshots to:
- `Resources/Screenshots/ObserverHUD/Antenna-Neutral-PIE.png`
- `Resources/Screenshots/ObserverHUD/Antenna-Team1-65pct-PIE.png`
- `Resources/Screenshots/ObserverHUD/Antenna-Team2-42pct-PIE.png`
- `Resources/Screenshots/ObserverHUD/Antenna-Remount-PIE.png`

## Troubleshooting

### "Capture zone not found in Depot map"
Ensure you have SWG_Depot_6x6 map loaded with BP_SWG_CaptureZoneMain placed.

### "Local camera client not found"
PIE must be running with 3 clients and one player toggled into Admin Camera.

### "Antenna widget not mounted on authorized client"
Verify camera controller's `IsLocalController()`, `IsAdmin()`, `IsCameraMan()` and `IsAdminCamera()` all return True.

### "No module named 'observer_weapon_pie'"
Check Python path includes the Automation directory:
```python
import sys
sys.path.insert(0, "A:/SquadEditor/SquadEditor/Squad/Plugins/Mods/SwagaCup/Automation")
```

## Integration with Existing Test Suite

This test can be integrated into larger regression suites:

```python
from observer_combat_pie import CombatProbe
from observer_antenna_pie import run_antenna_verification

# Start PIE
probe = CombatProbe(icon_fixture=False)
probe.start()

# Wait for initialization
import time
time.sleep(8)

# Run Antenna test
run_antenna_verification()

# Continue with other tests...

# Cleanup
probe.stop()
```

## Files

- `observer_antenna_pie.py` - Core test assertions and helpers
- `run_antenna_test.py` - Automated full test with PIE startup
- `DevelopmentCenter/test_antenna_inline.py` - Manual test for existing PIE
- `ANTENNA_TEST_README.md` - This file
- `../Resources/Antenna_Test_Documentation.md` - Detailed task documentation
