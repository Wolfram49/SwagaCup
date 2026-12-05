"""Install only the Development Center files into the existing mod; never copy production assets."""
import argparse
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path
from datetime import datetime
from bridge import DEFAULT
from team import recovery_status, recover_lock, competing_processes

FILES=('agents.py','center.py','core.py','team.py','bridge.py','mcp_server.py','toolbox.py','TOOL_CATALOG.md','README_RU.txt','AGENTS_SETUP_RU.txt','requirements-mcp.txt','doctor.py','Check_Agents.cmd','scheduler.py','swarm.py','resources.py','V4_SDK_PROTOCOL.md','SDK_WORKFLOW.md','CODEX_HISTORICAL_CHECKPOINT.md','HUD_REFERENCE.png','README_V4_RU.md','test_scheduler.py','test_swarm.py')

KNOWN_INTERRUPTED_FILES={'antenna_automated_test.py': '9486221b7477ca4f579125b775b79c613f7f464eaf7eaab91eb99c0460bf1d49', 'run_antenna_remote.py': '4a30be107cc8daae12e7ae1a0e1ad991e1591ba5f265359e6fcbaf62d9e64980', 'run_simple_check.py': 'b7b9b5285dcef6809d3912fac3168e71c9f13ae3d8c16391b5a8e599bf1863a9', 'simple_antenna_check.py': 'a88a7eebb190f34e402b2dab074c66c4470a266047ead4e7af0d0ac01b7a36d8', 'stop_pie.py': 'e6f121b065d13d87f002e37c916cf7953325b76a3e504881bb6774c1381e61eb', 'verify_antenna_implementation.py': 'f7335a23f493eac5c00ccb6d00506af3fb52a6b8205cf5bb5858acfa1ae3ef14'}

def archive_known_scratch(target, stamp):
    """Archive only the six exact files from the diagnosed run, never execute them."""
    moved=[]
    for name, expected in KNOWN_INTERRUPTED_FILES.items():
        src=target/name
        if not src.is_file() or src.is_symlink():continue
        if hashlib.sha256(src.read_bytes()).hexdigest()!=expected:
            print('Unrecognized version retained, do not run without review:',name)
            continue
        dst=target/'ProgramBackups'/stamp/'InterruptedKiroScratch'/name
        dst.parent.mkdir(parents=True,exist_ok=True)
        if dst.exists():raise RuntimeError('Unexpected archive collision: '+str(dst))
        src.rename(dst);moved.append(name)
        print('Archived interrupted scratch:',name)
    return moved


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
    archive_known_scratch(target,stamp)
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
