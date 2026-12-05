"""Run the antenna test immediately using the current editor session."""
import sys
sys.path.insert(0, "A:/SquadEditor/SquadEditor/Squad/Plugins/Mods/SwagaCup/Automation")

# First verify assets exist
print("=== Verifying Antenna Assets ===\n")
exec(open("A:/SquadEditor/SquadEditor/Squad/Plugins/Mods/SwagaCup/Automation/DevelopmentCenter/verify_antenna_assets.py").read())

print("\n=== Starting Antenna Test ===\n")
# Now run the full test
import run_antenna_test
run_antenna_test.run_test()
