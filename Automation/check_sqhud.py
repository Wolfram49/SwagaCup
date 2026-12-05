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
    
    # Check SQHUD methods
    cmds = [
        'import unreal; print([m for m in dir(unreal.SQHUD) if not m.startswith(\"_\")])',
        'import unreal; print([m for m in dir(unreal.SQHUD) if \"scoreboard\" in m.lower() or \"visible\" in m.lower() or \"statistics\" in m.lower()])',
    ]
    
    for cmd in cmds:
        print('---')
        result = remote_exec.run_command(cmd, exec_mode=remote_execution.MODE_EXEC_FILE)
        print('Result:', result)
    
    remote_exec.close_command_connection()
remote_exec.stop()
