"""Inline Antenna test for existing PIE session. Load after PIE is running with Admin Camera."""
import sys
sys.path.insert(0, "A:/SquadEditor/SquadEditor/Squad/Plugins/Mods/SwagaCup/Automation")

from observer_antenna_pie import (
    inspect_capture_zone,
    assert_snapshot_before_first_mount,
    assert_camera_snapshot,
    assert_client_widget_displays,
    assert_remount_after_exit,
    participants
)

try:
    print("\n=== ANTENNA INLINE TEST ===\n")
    
    # 1. Inspect zone state
    zone, zone_progress, zone_team = inspect_capture_zone()
    
    # 2. Check snapshot exists before mount
    assert_snapshot_before_first_mount()
    
    # 3. Verify server camera snapshot
    snapshot_progress = assert_camera_snapshot(zone_progress - 2, zone_progress + 2, zone_team)
    
    # 4. Verify client widget display
    assert_client_widget_displays(snapshot_progress - 2, snapshot_progress + 2, zone_team)
    
    # 5. Test remount
    assert_remount_after_exit()
    
    # 6. Verify widget after remount
    assert_client_widget_displays(snapshot_progress - 2, snapshot_progress + 2, zone_team)
    
    print(f"\n=== ANTENNA TEST PASSED ===")
    print(f"Tested with zone at {zone_progress:.1f}% team={zone_team}")
    
except AssertionError as e:
    print(f"\n=== ANTENNA TEST FAILED ===")
    print(f"Assertion: {e}")
    import traceback
    traceback.print_exc()
except Exception as e:
    print(f"\n=== ANTENNA TEST ERROR ===")
    print(f"Exception: {e}")
    import traceback
    traceback.print_exc()
