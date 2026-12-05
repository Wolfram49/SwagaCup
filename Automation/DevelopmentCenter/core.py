"""SwagaCup Development Center shared task and artifact utilities."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path
from datetime import datetime
from bridge import DEFAULT
import agents

HERE = Path(__file__).resolve().parent
TASKS = [
 ('antenna','Verify non-neutral Antenna, snapshot-before-mount and authorized remount; preserve existing shared refresh.'),
 ('tab','Implement native statistics visibility: hide only Antenna and both rosters while stock Tab statistics is visible. Restore preferences.'),
 ('geometry','Match approved reference geometry; compact all modules, nickname ScaleBox, local caster-relative ally/enemy colors, staging clearance.'),
 ('tickets','Identify and safely suppress native duplicate top-right tickets only while custom scoreboard visible; verify restoration.'),
 ('settings_input','Finish HUD SETTINGS styling, gear, hint, conflict-free keyboard toggle and cursor ownership.'),
 ('settings_controls','Finish all five settings tabs; apply every supported control to actual widgets.'),
 ('preferences','Complete local SaveGame preferences, migration, reset, layout drag/scale, apply/cancel.'),
 ('metadata','Tournament team names, logos, round, reliable bleed only.'),
 ('killfeed','Remaining filters, motion, limits, weapon icons, GUID lifetime and real gameplay TK regressions.'),
 ('rosters','Roster role/status presentation, stable identity, designated caster exclusion, K/D/R lifetime, respawn/reconnect tests.'),
 ('quality','Complete project-wide readable graphs, colored comments and safety audit; preserve behavior.'),
 ('regression','Security, actual non-admin, opposite-team casters, lifecycle, full-match, resolution and performance regressions.'),
 ('cook','Final compile, save, export, SDK asset validation and Windows/WindowsServer cook after final asset change. No publish.'),
 ('report','Reconcile full master checklist with saved evidence; write final report and operator guide, disclose unavailable tests.')]
QUOTA = re.compile(r'usage limit|rate.limit|too many requests|\b429\b|quota exceeded|out of credits|credits exhausted|credit limit|weekly limit|monthly limit|insufficient.quota|resource.exhausted',re.I)
TRANSIENT = re.compile(r'\b(?:502|503|504|529)\b|overloaded|connection reset|temporarily unavailable|network error',re.I)
AUTH = re.compile(r'\b(?:401|403)\b|unauthorized|not logged in|authentication failed|invalid api key',re.I)


def write_json(path, obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(obj,indent=2,ensure_ascii=False),encoding='utf-8')
    os.replace(tmp,path)


def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()


def inventory(root, backup=None):
    """Hash all mod-owned production assets; optionally save deduplicated verified copies."""
    result={}
    for p in sorted((root/'Content').rglob('*')):
        if p.is_symlink() or not p.is_file() or p.suffix.lower() not in {'.uasset','.umap','.uexp','.ubulk','.uptnl'}: continue
        if not p.resolve().is_relative_to(root.resolve()): raise RuntimeError('Asset path escaped project')
        rel=p.relative_to(root).as_posix(); d=digest(p); result[rel]=d
        if backup is not None:
            dst=backup/d[:2]/d
            if not dst.exists():
                dst.parent.mkdir(parents=True,exist_ok=True)
                tmp=dst.with_suffix('.tmp'); shutil.copy2(p,tmp)
                if digest(tmp)!=d: raise RuntimeError('Asset changed while backing up: '+rel)
                os.replace(tmp,dst)
            elif digest(dst)!=d:
                raise RuntimeError('Corrupted backup object: '+str(dst))
    return result


def delta(before,after):
    return {k:{'before':before.get(k),'after':after.get(k)} for k in sorted(set(before)|set(after)) if before.get(k)!=after.get(k)}


def local_evidence(root, path):
    if not isinstance(path,str) or not path.strip(): return None
    p=(root/path).resolve()
    if not p.is_relative_to(root.resolve()) or not p.is_file(): return None
    if not p.is_relative_to((root/'Resources').resolve()) and not p.is_relative_to((root/'Automation').resolve()): return None
    if any(part in ('DevelopmentCenter','Backups','__pycache__') for part in p.relative_to(root).parts): return None
    if p.stat().st_size==0: return None
    return p


def verify_report(root, report, task, turn, changes, before_evidence):
    """Evidence gate, NOT a proof of gameplay correctness."""
    if not isinstance(report,dict) or report.get('task')!=task or report.get('turn')!=turn:
        return 'partial','Missing or mismatched result manifest'
    status=report.get('status')
    if status not in ('candidate','partial','blocked'): return 'partial','Unknown status'
    if status!='candidate': return status,str(report.get('reason','No reason supplied'))[:1000]
    evidence=report.get('evidence',[])
    if not isinstance(evidence,list) or not evidence: return 'partial','Missing evidence files'
    paths=[local_evidence(root,p) for p in evidence]
    if any(p is None for p in paths): return 'partial','Evidence file absent/outside project'
    if not any(before_evidence.get(p.relative_to(root).as_posix())!=digest(p) for p in paths):
        return 'partial','No new/changed evidence'
    if any(v['after'] is None for v in changes.values()): return 'blocked','Production asset deleted; review required'
    if task not in ('antenna','regression','cook','report','quality') and not changes:
        # An already implemented feature may be verified, but do not silently accept no-op claims.
        if report.get('already_implemented') is not True: return 'partial','No saved production asset changes'
    tests=report.get('tests')
    if not isinstance(tests,list) or not tests or any(not isinstance(t,dict) or t.get('result')!='PASS' or not t.get('name') for t in tests):
        return 'partial','Tests missing, failed or not tested'
    return 'candidate','New evidence and manifest checked; runtime assertions are agent-reported'


def evidence_inventory(root):
    result={}
    for base in ('Resources','Automation'):
        for p in (root/base).rglob('*'):
            rel=p.relative_to(root)
            if any(x in ('Backups','DevelopmentCenter','__pycache__') for x in rel.parts): continue
            if p.is_file() and not p.is_symlink() and p.suffix.lower() in ('.md','.txt','.json','.png','.log','.t3d','.jpg'):
                result[rel.as_posix()]=digest(p)
    return result


def script_inventory(root):
    return {p.relative_to(root).as_posix():digest(p) for p in (root/'Automation').rglob('*')
            if p.is_file() and not p.is_symlink() and p.suffix.lower() in ('.py','.ps1','.cmd','.bat')
            and not any(x in ('DevelopmentCenter','Backups','__pycache__') for x in p.relative_to(root).parts)}


def classify(code, text):
    if AUTH.search(text): return 'auth'
    if QUOTA.search(text): return 'quota'
    if TRANSIENT.search(text): return 'transient'
    return 'ok' if code==0 else 'error'


def cli_args(name, exe, prompt):
    # All prompt data goes on stdin: avoids quoting/command-length issues on Windows.
    if name=='Kiro':
        return [exe,'chat','--v3','--no-interactive','--trust-all-tools','--model','claude-sonnet-4.5','--output-format','stream-json'],prompt
    return [exe,'--ask-for-approval','never','exec','--skip-git-repo-check','--json','--sandbox','danger-full-access','-'],prompt


def redact(text):
    # Best-effort log masking only; do not share logs without inspection.
    text=re.sub(r'(?i)(authorization\s*[:=]\s*(?:bearer\s+)?)[^\s"\',]+',r'\1[REDACTED]',text)
    text=re.sub(r'(?i)((?:api[_-]?key|access[_-]?token|auth[_-]?token|password)\s*[=:]\s*["\']?)[^\s"\',]+',r'\1[REDACTED]',text)
    return text


