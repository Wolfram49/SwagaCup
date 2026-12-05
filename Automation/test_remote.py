import sys
sys.path.insert(0, r'A:\SquadEditor\SquadEditor\UnrealEngine\Engine\Plugins\Experimental\PythonScriptPlugin\Content\Python')
import remote_execution
import time

remote_exec = remote_execution.RemoteExecution()
remote_exec.start()
print('Started discovery...')
time.sleep(2)
nodes = remote_exec.remote_nodes
print('Discovered nodes:', nodes)

if nodes:
    node_id = nodes[0]['node_id']
    print('Connecting to node:', node_id)
    remote_exec.open_command_connection(node_id)
    print('Connected! Running command...')
    
    # Run a simple command to get the current level
    cmd1 = 'import unreal; world = unreal.EditorLevelLibrary.get_editor_world(); print(\"World:\", world); print(\"Level:\", world.get_name() if world else None)'
    result = remote_exec.run_command(cmd1, exec_mode=remote_execution.MODE_EXEC_FILE)
    print('Result:', result)
    
    # Check for BP_ObserverController
    cmd2 = 'import unreal; assets = unreal.EditorAssetLibrary.list_assets("/SwagaCup", recursive=True); print([a for a in assets if "ObserverController" in a])'
    result2 = remote_exec.run_command(cmd2, exec_mode=remote_execution.MODE_EXEC_FILE)
    print('ObserverController assets:', result2)
    
    # Check PIE state
    cmd3 = 'import unreal; print("PIE playing:", unreal.EditorLevelLibrary.is_editor_world_playing())'
    result3 = remote_exec.run_command(cmd3, exec_mode=remote_execution.MODE_EXEC_FILE)
    print('PIE state:', result3)
    
    remote_exec.close_command_connection()
remote_exec.stop()
