"""Optional read-only MCP extension; keep the existing Unreal write bridge unchanged."""
import json
import os
from pathlib import Path
from threading import Lock
from mcp.server.fastmcp import FastMCP
from bridge import DEFAULT, status, inspect_widgets, inspect_assets
from toolbox import exports, graph_summary
ROOT = Path(os.environ.get('SWG_MOD_ROOT', DEFAULT))
LOCK = Lock()
mcp = FastMCP('swagacup_inspect')

@mcp.tool()
def editor_status() -> dict:
    """Return actual editor map, engine and PIE state. Use before any asset mutation."""
    with LOCK:
        return status(ROOT)

@mcp.tool()
def widget_properties(asset: str, names: list[str]) -> list:
    """Read named source widgets, classes, parents and exposed geometry/text properties from a mod-owned Widget Blueprint."""
    with LOCK:
        return inspect_widgets(ROOT, asset, names)

@mcp.tool()
def tool_catalog() -> str:
    """List existing project-specific generators and PIE fixtures. Read source before running a mutating script."""
    return (Path(__file__).parent/'TOOL_CATALOG.md').read_text(encoding='utf-8')

@mcp.tool()
def asset_registry(packages: list[str]) -> dict:
    """Check if specific mod-owned packages exist in the live editor registry, no mutation."""
    with LOCK:return inspect_assets(ROOT,packages)

@mcp.tool()
def graph_exports(search: str='') -> list:
    """Locate saved Blueprint text exports by filename; distinguish fragments from full exports."""
    return exports(ROOT,search)

@mcp.tool()
def inspect_graph_export(filename: str) -> dict:
    """Extract members, comments and links from one existing text export, not live graph proof."""
    return graph_summary(ROOT,filename)

if __name__ == '__main__':
    mcp.run(transport='stdio')
