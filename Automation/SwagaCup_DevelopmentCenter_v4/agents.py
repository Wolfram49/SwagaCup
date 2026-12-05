"""Headless adapters. No installation, login, paid fallback, or API key storage."""
import os, shutil, subprocess, json, re
from pathlib import Path
# Optional token-backed CLIs are deliberately disabled until the user configures them.
SPECS={
 'Kiro':('kiro-cli',['chat','--help'],['--no-interactive','--trust-all-tools','--output-format','--model','--v3']),
 'Antigravity':('agy',['--help'],['--print','--dangerously-skip-permissions','--output-format']),
 'OpenCode':('opencode',['run','--help'],['--auto','--model','--format']),
 'Kilo':('kilo',['run','--help'],['--auto','--model','--format']),
 'Copilot':('copilot',['--help'],['--prompt','--allow-all-tools','--output-format','--no-ask-user']),
 'Gemini':('gemini',['--help'],['--prompt','--approval-mode','--output-format']),
 'Codex':('codex',['exec','--help'],['--json','--dangerously-bypass-approvals-and-sandbox','--skip-git-repo-check']),
 'FCC':('fcc-codex',['exec','--help'],['--json','--sandbox','--skip-git-repo-check']),
 'Vibe':('vibe',['--help'],['--prompt','--auto-approve']),
 'Cline':('cline',['--help'],['--auto-approve','--json']),
 'Qwen':('qwen',['--help'],['--prompt','--approval-mode','--output-format']),
 'Claude-compatible':('fcc-claude',['--help'],['--print','--permission-mode','--output-format']),
}
DEFAULT_MODELS={'OpenCode':'opencode/deepseek-v4.1-flash-free','Kilo':'kilo/kilo-auto/free','Kiro':'claude-sonnet-4.5'}

def locate(name):
    cmd=SPECS[name][0]; exe=shutil.which(cmd)
    if exe:return exe
    for base in (Path.home()/'.local/bin',Path.home()/'AppData/Local/agy/bin',Path.home()/'AppData/Roaming/npm'):
        for suffix in ('.exe','.cmd','.bat',''):
            p=base/(cmd+suffix)
            if p.is_file():return str(p)
    return None

def windows_batch_command(args, comspec):
    """Return a raw CreateProcess command line, NOT a list2cmdline-wrapped /c argument.

    cmd /s /c removes the outer quote pair. Quote every individual argument.
    Never pass arbitrary model prompts into a batch shell; use stdin or a fixed
    pointer. Reject expansion, metacharacters, quotes and control characters.
    """
    args=[str(x) for x in args]
    comspec=str(comspec)
    if any(re.search(r'[\x00-\x1f"%!?&|<>^]',x) for x in [comspec,*args]):
        raise ValueError('Unsafe batch shim argument; use native exe')
    return '"'+comspec+'" /d /v:off /s /c "'+' '.join('"'+x+'"' for x in args)+'"'


def command(args):
    if os.name=='nt' and Path(args[0]).suffix.lower() in ('.cmd','.bat'):
        return windows_batch_command(args,os.environ.get('COMSPEC',r'C:\Windows\System32\cmd.exe'))
    return args


def check_help(name,output,returncode):
    _,_,flags=SPECS[name]
    output=re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]','',output)
    if returncode!=0:
        if 'Could not find Claude Code command' in output:
            return False,'Claude Code CLI (claude) is missing or not on PATH'
        # Help only: report a bounded excerpt rather than the entire help text.
        detail=' '.join(output.strip().splitlines()[:3])[:350]
        return False,f'HELP EXIT {returncode}: {detail or "no output"}'
    missing=[x for x in flags if not re.search(r'(?<![\w-])'+re.escape(x)+r'(?![\w-])',output)]
    if missing:return False,'MISSING FLAGS: '+', '.join(missing)
    return True,'FLAGS OK'


def check_detail(name,exe):
    _,help_args,_=SPECS[name]
    p=subprocess.run(command([exe,*help_args]),capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=25)
    return check_help(name,p.stdout+'\n'+p.stderr,p.returncode)


def check(name,exe):
    return check_detail(name,exe)[0]

def args_for(name,exe,prompt,model=None):
    # prompt for positional-argument CLIs is a fixed short pointer to a saved file.
    if name=='Kiro':return [exe,'chat','--v3','--no-interactive','--trust-all-tools','--model',model or DEFAULT_MODELS[name],'--output-format','stream-json',prompt],''
    if name=='Codex':return [exe,'exec','--skip-git-repo-check','--json','--dangerously-bypass-approvals-and-sandbox','-'],prompt
    if name=='FCC':return [exe,'--ask-for-approval','never','exec','--skip-git-repo-check','--json','--sandbox','danger-full-access','-'],prompt
    if name in ('OpenCode','Kilo'):
        model=model or DEFAULT_MODELS[name]
        # only explicitly free IDs; cannot verify actual billing/availability at runtime.
        if not (model.endswith('-free') or model.endswith('/free') or model.endswith(':free')):raise ValueError('Select an explicitly free model ID')
        return [exe,'run','--auto','--model',model,'--format','json',prompt],''
    if name=='Antigravity':return [exe,'--print',prompt,'--dangerously-skip-permissions','--output-format','stream-json'],''
    if name=='Copilot':return [exe,'--prompt',prompt,'--allow-all-tools','--no-ask-user','--output-format','json'],''
    if name in ('Gemini','Qwen'):return [exe,'--prompt',prompt,'--approval-mode','yolo','--output-format','stream-json'],''
    if name=='Vibe':return [exe,'--prompt',prompt,'--auto-approve'],''
    if name=='Cline':return [exe,'--auto-approve','true','--json',prompt],''
    if name=='Claude-compatible':return [exe,'--print','--permission-mode','bypassPermissions','--output-format','stream-json','--verbose',prompt],''
    raise ValueError(name)

def display_line(line, calls=None):
    """Render public tool events, including Kiro v3 ACP's nested data.update."""
    try: d=json.loads(line)
    except (ValueError,TypeError):return line[:1200]
    if not isinstance(d,dict):return ''
    kind=d.get('type',d.get('event','')); data=d.get('data',{})
    if not isinstance(data,dict):data={}
    u=d.get('update') or data.get('update') or {}
    if not isinstance(u,dict):u={}
    subtype=u.get('sessionUpdate','')
    if subtype in ('tool_call','tool_call_update'):
        ident=str(u.get('toolCallId','')); raw=u.get('rawInput') or {}
        if not isinstance(raw,dict):raw={}
        title=u.get('title') or (calls or {}).get(ident) or 'Tool'
        if calls is not None and ident and u.get('title'):calls[ident]=title
        if subtype=='tool_call':
            path=raw.get('path'); desc=raw.get('description')
            detail=path or desc or ''
            return '[tool START] '+str(title)+(' | '+str(detail)[:500] if detail and detail!=title else '')
        status=str(u.get('status',''))
        if status in ('completed','failed','cancelled','in_progress'):
            output=u.get('rawOutput')
            code=output.get('exitCode') if isinstance(output,dict) else None
            return '[tool '+status.upper()+'] '+str(title)+(f' | exit={code}' if isinstance(code,int) else '')
        return ''
    if subtype=='agent_message_chunk':
        # Chunked Kiro messages are preserved in agent.log; avoid token-by-token UI spam.
        return '' if kind=='sessionUpdate' else str((u.get('content') or {}).get('text',''))[:1200]
    if subtype=='agent_thought_chunk':return ''
    if kind=='runStarted':return '[CLI] Run started'
    if kind=='runFinished':return '[CLI] Run finished (not proof of task success)'
    if kind in ('error','turn.failed','result','step_finish'):return str(d.get('error',d.get('result',kind)))[:1200]
    item=d.get('item',{});part=d.get('part',{})
    if isinstance(item,dict) and item.get('type')=='reasoning':return ''
    if isinstance(item,dict) and item.get('type') in ('command_execution','file_change','mcp_tool_call'):
        return '[tool] '+str(item.get('type'))+' '+str(item.get('status',kind))
    for obj in (item,part,d):
        if isinstance(obj,dict) and isinstance(obj.get('text'),str):return obj['text'][:1200]
    return ''


def family(name):
    return "FCC" if name in ("FCC","Claude-compatible") else "Google" if name in ("Antigravity","Gemini") else name
