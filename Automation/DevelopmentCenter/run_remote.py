"""Execute Python code in Unreal Editor via remote execution."""
import sys
import time
sys.path.insert(0, r'A:\SquadEditor\SquadEditor\Squad\UnrealEngine\Engine\Plugins\Experimental\PythonScriptPlugin\Content\Python')
from remote_execution import RemoteExecution, RemoteExecutionConfig, MODE_EXEC_FILE

config = RemoteExecutionConfig()
config.multicast_group_endpoint = ('239.0.0.1', 6766)
config.multicast_bind_address = '127.0.0.1'
config.multicast_ttl = 0
config.command_endpoint = ('127.0.0.1', 6776)

session = RemoteExecution(config)
session.start()
time.sleep(2.5)

nodes = session.remote_nodes
if not nodes:
    print("ERROR: No Unreal Editor found")
    sys.exit(1)

node_id = nodes[0]['node_id']
session.open_command_connection(node_id)

# Execute the verification script
with open(r'A:\SquadEditor\SquadEditor\Squad\Plugins\Mods\SwagaCup\Automation\DevelopmentCenter\verify_antenna_assets.py', 'r') as f:
    code = f.read()

result = session.run_command(code, unattended=True, exec_mode=MODE_EXEC_FILE)

if result.get('success'):
    for line in result.get('output', []):
        print(line.get('output', ''))
else:
    print("ERROR:", result.get('result', 'Unknown error'))
    for line in result.get('output', []):
        print(line.get('output', ''))

session.stop()
