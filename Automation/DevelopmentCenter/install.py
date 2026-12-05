"""Install only the Development Center files into the existing mod; never copy production assets."""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path
from datetime import datetime
from bridge import DEFAULT
from team import recovery_status, recover_lock, competing_processes

FILES=('agents.py','center.py','core.py','team.py','bridge.py','mcp_server.py','toolbox.py','TOOL_CATALOG.md','README_RU.txt','AGENTS_SETUP_RU.txt','requirements-mcp.txt','doctor.py','Check_Agents.cmd','scheduler.py','swarm.py','resources.py','V4_SDK_PROTOCOL.md','SDK_WORKFLOW.md','CODEX_HISTORICAL_CHECKPOINT.md','HUD_REFERENCE.png','README_V4_RU.md','test_scheduler.py','test_swarm.py')

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',default=DEFAULT);p.add_argument('--check',action='store_true');p.add_argument('--install-only',action='store_true');a=p.parse_args()
    if sys.version_info<(3,10): raise SystemExit('Python 3.10+ required')
    root=Path(a.root).resolve(); target=root/'Automation/DevelopmentCenter'; here=Path(__file__).resolve().parent
    if not all((root/x).exists() for x in ('SwagaCup.uplugin','AGENTS.md','Content','Resources/ObserverHUD_AutomationRequirements_Reference.md','Automation/squad_editor_ui.py')):
        raise SystemExit('Existing SwagaCup folder not found: '+str(root))
    status=recovery_status(root)
    if status=='active':raise SystemExit('Development Center / old CLI still running. Pause, then close before updating.')
    if status=='stale':recover_lock(root)
    if status=='manual':
        print('Interrupted old run detected. Close all old CLI and verify editor is not writing assets before updating. Type RECOVER to confirm, or close this window.')
        if input().strip()!='RECOVER':raise SystemExit('Update cancelled; previous state preserved.')
        recover_lock(root,True)
    if competing_processes():raise SystemExit('Close previous Development Center and all agent CLIs before installing.')
    target.mkdir(parents=True,exist_ok=True)
    stamp=datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    for name in FILES:
        src=here/name; dst=target/name
        if src.resolve()==dst.resolve(): continue
        if dst.exists() and src.read_bytes()!=dst.read_bytes():
            saved=target/'ProgramBackups'/stamp/name
            saved.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(dst,saved)
        tmp=dst.with_suffix(dst.suffix+'.installtmp');shutil.copy2(src,tmp);tmp.replace(dst)
    print('Development Center installed:',target,flush=True)
    if a.install_only:return 0
    args=[sys.executable,str(target/'center.py'),'--root',str(root)]
    if a.check:args.append('--check')
    return subprocess.call(args,cwd=root)

if __name__=='__main__':sys.exit(main())
