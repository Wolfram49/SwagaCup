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
    
    # Get BP_ObserverController generated class info
    cmds = [
        'import unreal; bp = unreal.EditorAssetLibrary.load_asset(\"/SwagaCup/Killfeed/BP_ObserverController\"); gc = bp.generated_class; print(\"Generated class:\", gc); print(\"Functions:\", [f.get_name() for f in gc.functions])',
        'import unreal; bp = unreal.EditorAssetLibrary.load_asset(\"/SwagaCup/Killfeed/BP_ObserverController\"); gc = bp.generated_class; props = gc.get_editor_property(\"Properties\"); print(\"Properties:\", [(p.get_name(), str(p.get_type())) for p in props])',
    ]
    
    for cmd in cmds:
        print('---')
        result = remote_exec.run_command(cmd, exec_mode=remote_execution.MODE_EXEC_FILE)
        print('Result:', result)
    
    remote_exec.close_command_connection()
remote_exec.stop()
