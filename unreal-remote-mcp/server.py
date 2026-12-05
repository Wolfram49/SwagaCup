"""Expose the Squad SDK's local Unreal Python connection over MCP stdio."""

import os
import sys
import time
from pathlib import Path
from threading import Lock
from typing import Any

from mcp.server.fastmcp import FastMCP

sdk_module = Path(os.environ["UNREAL_REMOTE_EXECUTION_PY"]).resolve()
if not sdk_module.is_file() or sdk_module.name != "remote_execution.py":
    raise SystemExit(f"Expected the SDK's remote_execution.py at {sdk_module}")

sys.path.insert(0, str(sdk_module.parent))
from remote_execution import MODE_EXEC_FILE, RemoteExecution, RemoteExecutionConfig

mcp = FastMCP("unreal")
command_lock = Lock()


@mcp.tool()
def run_unreal_python(code: str) -> dict[str, Any]:
    """Execute Python in the local Unreal Editor and return its result and log output."""
    if not code.strip():
        raise ValueError("Provide Python code to execute.")

    config = RemoteExecutionConfig()
    config.multicast_group_endpoint = ("239.0.0.1", 6766)
    session = RemoteExecution(config)

    with command_lock:
        try:
            session.start()
            # Allow more than one SDK discovery ping before selecting an editor.
            time.sleep(2.5)
            nodes = session.remote_nodes
            if not nodes:
                raise RuntimeError(
                    "No local Unreal Editor responded on 239.0.0.1:6766. "
                    "Enable Remote Execution in Project Settings > Plugins > Python."
                )
            if len(nodes) > 1:
                raise RuntimeError("Multiple Unreal editors responded. Leave only the intended editor running.")

            session.open_command_connection(nodes[0]["node_id"])
            return session.run_command(code, unattended=True, exec_mode=MODE_EXEC_FILE)
        finally:
            session.stop()


if __name__ == "__main__":
    mcp.run(transport="stdio")
