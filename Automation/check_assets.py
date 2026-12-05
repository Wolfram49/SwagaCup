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
    
    # Check for SQHUD and scoreboard visibility
    cmds = [
        'import unreal; print([m for m in dir(unreal) if \"SQHUD\" in m])',
        'import unreal; print([m for m in dir(unreal) if \"scoreboard\" in m.lower() or \"statistics\" in m.lower()])',
        'import unreal; assets = unreal.EditorAssetLibrary.list_assets(\"/SwagaCup\", recursive=True); print([a for a in assets if \"Observer\" in a and (a.endswith(\".BP_ObserverController\") or a.endswith(\".WBP_ObserverScoreboard\") or a.endswith(\".WBP_ObserverTeamRoster\") or a.endswith(\".WBP_ObserverCaptureProgress\"))])',
    ]
    
    for cmd in cmds:
        print('---')
        result = remote_exec.run_command(cmd, exec_mode=remote_execution.MODE_EXEC_FILE)
        print('Result:', result)
    
    remote_exec.close_command_connection()
remote_exec.stop()
