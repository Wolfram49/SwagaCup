import unittest, threading, tempfile, json
from pathlib import Path
import swarm

class SwarmTests(unittest.TestCase):
    def test_best_skips(self):self.assertEqual(swarm.select(['Codex','FCC'],'BEST',True),[])
    def test_allowlist(self):self.assertEqual(swarm.select(['Gemini','Codex','Kiro','FCC'],'AUTO',True),['Codex','FCC'])
    def test_simple_auto(self):self.assertEqual(swarm.select(['Codex','FCC'],'AUTO',False),[])
    def test_sandbox_arguments(self):
        a=swarm.args_for('Codex','codex');self.assertIn('read-only',a);self.assertNotIn('danger-full-access',a);self.assertNotIn('--dangerously-bypass-approvals-and-sandbox',a)
        with self.assertRaises(ValueError):swarm.args_for('Kiro','kiro')
    def test_parallel_workers(self):
        # Barrier proves two jobs entered before either can complete.
        gate=threading.Barrier(2)
        def worker(name,exe,model,prompt,folder,timeout,stop):
            gate.wait(timeout=3);return {'agent':name,'ok':True,'advice':str(folder)}
        with tempfile.TemporaryDirectory() as td:
            r=swarm.run(['Codex','FCC'],{'Codex':'c','FCC':'f'},{},'packet',Path(td),5,threading.Event(),worker)
        self.assertEqual(len(r),2);self.assertTrue(all(x['ok'] for x in r))
    def test_parse_agent_messages_only(self):
        data='\n'.join(json.dumps(x) for x in [{'type':'item.completed','item':{'type':'command_execution','text':'ignore'}},{'type':'item.completed','item':{'type':'agent_message','text':'advice'}}])
        self.assertEqual(swarm.extract(data),'advice')
