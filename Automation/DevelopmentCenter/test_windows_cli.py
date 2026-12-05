"""Windows adapter regressions. The real cmd test runs only on Windows."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import agents

class WindowsAdapterTests(unittest.TestCase):
    def test_raw_command_preserves_cmd_quote_pair(self):
        result=agents.windows_batch_command([r'C:\Users\Test User\AppData\Roaming\npm\opencode.cmd','run','--help'],r'C:\Windows\System32\cmd.exe')
        self.assertEqual(result,r'"C:\Windows\System32\cmd.exe" /d /v:off /s /c ""C:\Users\Test User\AppData\Roaming\npm\opencode.cmd" "run" "--help""')
    def test_no_shell_metacharacters_or_prompt_injection(self):
        for value in ('bad&whoami','%PATH%','bad"arg','bad\narg','bad|arg','bad^arg','bad!arg','bad\x00arg'):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):agents.windows_batch_command(['cli.cmd',value],'cmd.exe')
    def test_help_exact_flags_and_error_reason(self):
        for name in ('Codex','OpenCode','Copilot','FCC','Kiro'):
            flags=agents.SPECS[name][2]
            self.assertEqual(agents.check_help(name,'\n'.join(flags),0),(True,'FLAGS OK'))
            result=agents.check_help(name,'\n'.join(flags[:-1]+[flags[-1]+'-wrong']),0)
            self.assertFalse(result[0]);self.assertIn(flags[-1],result[1])
        self.assertIn('Claude Code CLI',agents.check_help('Claude-compatible','Could not find Claude Code command: claude',1)[1])
        self.assertIn('HELP EXIT 1',agents.check_help('Codex','other error',1)[1])
    def test_ansi_help(self):
        text=' '.join('\x1b[32m'+x+'\x1b[0m' for x in agents.SPECS['OpenCode'][2])
        self.assertTrue(agents.check_help('OpenCode',text,0)[0])
    def test_confirmed_codex_and_copilot_args(self):
        args,stdin=agents.args_for('Codex','codex.cmd','full prompt')
        self.assertEqual(args[1:3],['exec','--skip-git-repo-check']);self.assertEqual(args[-1],'-');self.assertEqual(stdin,'full prompt')
        self.assertIn('--dangerously-bypass-approvals-and-sandbox',args)
        args,stdin=agents.args_for('Copilot','copilot.cmd','read task')
        self.assertIn('--no-ask-user',args);self.assertIn('--output-format',args);self.assertEqual(stdin,'');self.assertNotIn('--fleet',args)
    def test_diagnostic_subprocess(self):
        response=subprocess.CompletedProcess([],0,'--auto --model --format','')
        with patch('agents.subprocess.run',return_value=response) as run:
            self.assertEqual(agents.check_detail('OpenCode','opencode'),(True,'FLAGS OK'))
            self.assertEqual(run.call_args.args[0],['opencode','run','--help'])
    @unittest.skipUnless(os.name=='nt','Actual Windows cmd.exe unavailable on this platform')
    def test_real_windows_batch_with_space_path_and_stdin(self):
        with tempfile.TemporaryDirectory(prefix='SWG test ') as d:
            path=Path(d)/'fixture.cmd'
            path.write_bytes(b'@echo off\r\necho ARG1=%~1\r\necho ARG2=%~2\r\nset /p LINE=\r\necho INPUT=%LINE%\r\n')
            args=agents.command([str(path),'--help','read task file'])
            result=subprocess.run(args,input='sample input\n',capture_output=True,text=True,timeout=10)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertIn('ARG1=--help',result.stdout)
            self.assertIn('ARG2=read task file',result.stdout)
            self.assertIn('INPUT=sample input',result.stdout)

if __name__=='__main__':unittest.main(verbosity=2)
