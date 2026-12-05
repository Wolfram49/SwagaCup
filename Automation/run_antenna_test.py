"""Start three-client PIE, toggle camera and run Antenna verification."""
import sys
import unreal as u

# Add automation directory to path
sys.path.insert(0, "A:/SquadEditor/SquadEditor/Squad/Plugins/Mods/SwagaCup/Automation")

from observer_combat_pie import CombatProbe
from observer_weapon_pie import toggle_first_camera
from observer_antenna_pie import run_antenna_verification


def run_test():
    """Execute the full Antenna test sequence."""
    print("Starting Antenna verification test")
    
    # Start PIE with observer fixtures
    probe = CombatProbe(icon_fixture=False)
    try:
        probe.start()
        print("Waiting for three-client Dedicated Server PIE to initialize...")
        
        # Wait for PIE to fully initialize (probe handles this)
        import time
        time.sleep(8)
        
        # Toggle first player into Admin Camera
        print("Toggling first player into Admin Camera...")
        toggle_first_camera()
        time.sleep(1)
        
        # Run the Antenna verification
        run_antenna_verification()
        
        print("\n=== ANTENNA TEST PASSED ===")
        
    except AssertionError as e:
        print(f"\n=== ANTENNA TEST FAILED ===")
        print(f"Assertion: {e}")
        raise
    except Exception as e:
        print(f"\n=== ANTENNA TEST ERROR ===")
        print(f"Exception: {e}")
        import traceback
        traceback.print_exc()
        raise
    finally:
        print("\nStopping PIE...")
        probe.stop()


if __name__ == "__main__":
    run_test()
