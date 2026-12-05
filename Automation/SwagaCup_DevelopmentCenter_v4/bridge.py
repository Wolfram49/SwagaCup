"""Read-only command-line adapter for the existing local Squad SDK Python bridge."""
import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

DEFAULT = r'A:\SquadEditor\SquadEditor\Squad\Plugins\Mods\SwagaCup'
PREFIX = 'SWG_DC_JSON:'


def remote(root, code):
    root = Path(root).resolve()
    sdk = root.parents[3] / 'UnrealEngine/Engine/Plugins/Experimental/PythonScriptPlugin/Content/Python/remote_execution.py'
    if not sdk.is_file():
        raise RuntimeError('SDK remote_execution.py not found: ' + str(sdk))
    sys.path.insert(0, str(sdk.parent))
    from remote_execution import RemoteExecution, RemoteExecutionConfig, MODE_EXEC_FILE
    config = RemoteExecutionConfig()
    config.multicast_group_endpoint = ('239.0.0.1', 6766)
    config.multicast_bind_address = '127.0.0.1'
    config.multicast_ttl = 0
    config.command_endpoint = ('127.0.0.1', 6776)
    session = RemoteExecution(config)
    try:
        session.start()
        time.sleep(2.5)
        nodes = session.remote_nodes
        if len(nodes) != 1:
            raise RuntimeError(f'Expected exactly one local Unreal Editor, found {len(nodes)}')
        session.open_command_connection(nodes[0]['node_id'])
        result = session.run_command(code, unattended=True, exec_mode=MODE_EXEC_FILE)
        if not result.get('success'):
            raise RuntimeError('Remote query failed: ' + str(result.get('result', 'unknown')))
        for line in result.get('output', []):
            msg = str(line.get('output', ''))
            if PREFIX in msg:
                data=json.JSONDecoder().raw_decode(msg.split(PREFIX, 1)[1].lstrip())[0]
                if isinstance(data,dict): data["editor_node"]=nodes[0]["node_id"]
                return data
        raise RuntimeError('No structured response received from editor')
    finally:
        session.stop()


def status(root):
    return remote(root, '''import unreal as u, json
ed=u.get_editor_subsystem(u.UnrealEditorSubsystem)
w=ed.get_editor_world()
g=ed.get_game_world()
pie=bool(g)
try: pie=pie or bool(u.get_editor_subsystem(u.LevelEditorSubsystem).is_in_play_in_editor())
except Exception: pass
try: engine=u.SystemLibrary.get_engine_version()
except Exception: engine="unknown"
dirty=None
try:
    packages=list(u.EditorLoadingAndSavingUtils.get_dirty_content_packages())+list(u.EditorLoadingAndSavingUtils.get_dirty_map_packages())
    dirty=[p.get_name() for p in packages if p.get_name().startswith("/SwagaCup/")]
except Exception: pass
print("SWG_DC_JSON:"+json.dumps({"editor_world":w.get_path_name() if w else None,"pie":pie,"game_world":g.get_path_name() if g else None,"engine":engine,"dirty_mod_packages":dirty}))''')


def inspect_widgets(root, asset, names):
    if not re.fullmatch(r'/SwagaCup/[A-Za-z0-9_/]+', asset):
        raise ValueError('Use a mod-owned package path /SwagaCup/... without object suffix')
    if len(names) > 40 or any(not re.fullmatch(r'[A-Za-z0-9_]+', n) for n in names):
        raise ValueError('Supply at most 40 valid widget names')
    code = '''import unreal as u, json
asset=u.get_editor_subsystem(u.EditorAssetSubsystem).load_asset(ASSET)
assert asset, "Asset not found"
rows=[]
for name in NAMES:
    w=u.EditorUtilityLibrary.find_source_widget_by_name(asset,name)
    row={"name":name,"exists":bool(w)}
    if w:
        row["class"]=w.get_class().get_name()
        parent=w.get_parent()
        row["parent"]=parent.get_name() if parent else None
        for prop in ("width_override","height_override","visibility","text","font","slot"):
            try: row[prop]=str(w.get_editor_property(prop))
            except Exception: pass
    rows.append(row)
print("SWG_DC_JSON:"+json.dumps(rows,ensure_ascii=True))'''.replace('ASSET',repr(asset)).replace('NAMES',repr(names))
    return remote(root, code)


def inspect_assets(root, assets):
    """Registry existence check, no loading, rescanning, mutation or compilation."""
    if len(assets)>80 or any(not re.fullmatch(r'/SwagaCup/[A-Za-z0-9_/]+',a) for a in assets):
        raise ValueError('Expected at most 80 mod package names')
    code='import unreal as u, json\nassets='+repr(assets)+'\nprint("SWG_DC_JSON:"+json.dumps({a:bool(u.EditorAssetLibrary.does_asset_exist(a)) for a in assets}))'
    data=remote(root,code)
    return {a:data.get(a) is True for a in assets}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', default=DEFAULT)
    sub = p.add_subparsers(dest='cmd', required=True)
    sub.add_parser('status')
    a=sub.add_parser('assets'); a.add_argument('assets',nargs='+')
    w = sub.add_parser('widgets'); w.add_argument('asset'); w.add_argument('names', nargs='+')
    args = p.parse_args()
    try:
        data = status(args.root) if args.cmd == 'status' else inspect_assets(args.root,args.assets) if args.cmd=='assets' else inspect_widgets(args.root,args.asset,args.names)
        print(json.dumps(data, ensure_ascii=True, indent=2))
    except Exception as e:
        print('BRIDGE_ERROR: '+str(e), file=sys.stderr)
        return 1
    return 0

if __name__ == '__main__':
    sys.exit(main())
