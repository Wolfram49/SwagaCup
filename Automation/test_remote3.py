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
    
    # Try to find PIE state
    cmds = [
        'import unreal; import sys; print([m for m in dir(unreal) if \"play\" in m.lower() or \"pie\" in m.lower()])',
        'import unreal; editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem); print([m for m in dir(editor) if not m.startswith(\"_\")])',
        'import unreal; print(unreal.SystemLibrary.is_dedicated_server(unreal.EditorLevelLibrary.get_editor_world()))',
        'import unreal; sl = unreal.SlateApplication.get(); print(\"Slate:\", sl); print(\"IsGame:\", sl.is_game_application() if sl else None)',
    ]
    
    for cmd in cmds:
        print('---')
        result = remote_exec.run_command(cmd, exec_mode=remote_execution.MODE_EXEC_FILE)
        print('Result:', result)
    
    remote_exec.close_command_connection()
remote_exec.stop()
