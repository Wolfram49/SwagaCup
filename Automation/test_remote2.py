import sys
sys.path.insert(0, r'A:\SquadEditor\SquadEditor\UnrealEngine\Engine\Plugins\Experimental\PythonScriptPlugin\Content\Python')
import remote_execution
import time

remote_exec = remote_execution.RemoteExecution()
remote_exec.start()
time.sleep(2)
nodes = remote_exec.remote_nodes

if nodes:
    node_id = nodes[0]['node_id']
    remote_exec.open_command_connection(node_id)
    
    # Try different ways to check PIE state
    cmds = [
        'import unreal; print(\"GameInstance:\", unreal.GameplayStatics.get_game_instance(unreal.EditorLevelLibrary.get_editor_world()))',
        'import unreal; editor_subsystem = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem); print(\"EditorSubsystem:\", editor_subsystem); print(\"PIE:\", editor_subsystem.is_playing())',
        'import unreal; print(\"World type:\", type(unreal.EditorLevelLibrary.get_editor_world()))',
        'import unreal; world = unreal.EditorLevelLibrary.get_editor_world(); print(\"World:\", world); print(\"IsGameWorld:\", world.is_game_world() if world else None)',
    ]
    
    for cmd in cmds:
        print('---')
        result = remote_exec.run_command(cmd, exec_mode=remote_execution.MODE_EXEC_FILE)
        print('Result:', result)
    
    remote_exec.close_command_connection()
remote_exec.stop()
