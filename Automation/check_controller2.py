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
    
    # Get BP_ObserverController blueprint info using EditorUtilityLibrary
    cmds = [
        'import unreal; bp = unreal.EditorAssetLibrary.load_asset(\"/SwagaCup/Killfeed/BP_ObserverController\"); ui = unreal.EditorUtilityLibrary; print(\"BP loaded:\", bp); funcs = ui.get_blueprint_functions(bp); print(\"Functions:\", [f.get_name() for f in funcs])',
        'import unreal; bp = unreal.EditorAssetLibrary.load_asset(\"/SwagaCup/Killfeed/BP_ObserverController\"); ui = unreal.EditorUtilityLibrary; graphs = ui.get_blueprint_graphs(bp); print(\"Graphs:\", [g.get_name() for g in graphs])',
    ]
    
    for cmd in cmds:
        print('---')
        result = remote_exec.run_command(cmd, exec_mode=remote_execution.MODE_EXEC_FILE)
        print('Result:', result)
    
    remote_exec.close_command_connection()
remote_exec.stop()
