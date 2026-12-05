"""Offline tests; simulated CLI and editor, plus real local subprocess lifecycle tests."""
import json, os, re, sys, tempfile, threading, time, unittest
from pathlib import Path
from unittest.mock import patch
import team, core, agents, bridge, toolbox

class TeamTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.root=Path(self.temp.name)
        for d in ('Content','Resources','Automation'): (self.root/d).mkdir()
        for f in ('AGENTS.md','SwagaCup.uplugin','Resources/ObserverHUD_AutomationRequirements_Reference.md','Automation/squad_editor_ui.py'): (self.root/f).write_text('fixture',encoding='utf8')
        self.asset=self.root/'Content/test.uasset';self.asset.write_bytes(b'original');self.calls=[];self.messages=[]
    def tearDown(self):self.temp.cleanup()
    def runner(self,n=4,providers=None,architect=True):
        return team.Runner(self.root,self.messages.append,threading.Event(),providers or ['Kiro','Antigravity','OpenCode'],n,architect=architect)
    def manifest(self,folder,role,task,turn,status='candidate',candidate_id='',fresh=True):
        evidence=[]
        for key,_ in team.CRITERIA[task]:
            path=self.root/'Resources/DevelopmentCenterEvidence'/turn/(key+'.txt');path.parent.mkdir(parents=True,exist_ok=True)
            if fresh:path.write_text('simulated runtime fixture '+key,encoding='utf8')
            evidence.append({'id':key,'result':'PASS' if status=='candidate' else 'FAIL','test':'mock assertion','evidence':[path.relative_to(self.root).as_posix()]})
        d={'task':task,'turn':turn,'role':role,'status':status,'reason':'fixture','criteria':evidence,'candidate_id':candidate_id,'already_implemented':True,'steps':['inspect existing graph, then test'],'findings':['verified mock fact'],'next_steps':['specific mock repair']}
        core.write_json(folder/'result.json',d);return d
    def simulate(self,n,outcomes,providers=None,architect=True):
        r=self.runner(n,providers,architect)
        def fake(name,exe,prompt,log):
            i=len(self.calls);role=re.search(r'ROLE: (\w+)',prompt).group(1).lower();task=re.search(r'SWAGA CUP team task (\w+):',prompt).group(1);turn=re.search(r'TURN: ([a-f0-9]+)',prompt).group(1)
            self.calls.append((name,role,task));status=outcomes[i]
            if status=='quota':return 1,'429 rate limit'
            if status=='timeout':r.quarantine('simulated timeout');return 124,'timeout'
            if status=='mutate':self.asset.write_bytes(b'bad review change');status='candidate'
            if status=='change':self.asset.write_bytes(b'new saved asset');status='candidate'
            if status=='new_instructions':r.user_file.write_text('changed instruction');status='candidate'
            if status=='modify_evidence':
                next((self.root/'Resources/DevelopmentCenterEvidence').rglob('*.txt')).write_text('tampered');status='candidate'
            candidate=r.state['tasks'].get(task,{}).get('candidate',{}).get('turn','')
            self.manifest(log.parent,role,task,turn,status,candidate)
            return 0,'done'
        with patch.object(r,'probe',return_value={'editor_world':'/SwagaCup/Test'}),patch.object(r,'resolve',return_value={x:'mock' for x in r.providers}),patch.object(r,'verify_packages',return_value={'ok':True}),patch.object(r,'run_agent',side_effect=fake),patch('team.competing_processes',return_value=[]):r.run()
        return r
    def test_team_review_repair_same_task(self):
        r=self.simulate(4,['candidate','partial','candidate','candidate']);self.assertEqual([x[1] for x in self.calls],['develop','review','develop','review']);self.assertEqual({x[2] for x in self.calls},{'antenna'});self.assertEqual(r.state['tasks']['antenna']['status'],'reviewed');self.assertIn('next_steps',r.state['tasks']['antenna']);self.assertTrue(r.state['memory']);self.assertFalse(r.lock.exists())
    def test_quota_switch_and_review(self):
        r=self.simulate(3,['quota','candidate','candidate']);self.assertEqual(len({x[0] for x in self.calls}),3);self.assertEqual(r.state['tasks']['antenna']['status'],'reviewed');self.assertGreater(r.state['cooldowns']['Kiro'],time.time())
    def test_grouped_backends(self):
        self.assertEqual(agents.family('FCC'),agents.family('Claude-compatible'));self.assertEqual(agents.family('Gemini'),agents.family('Antigravity'))
        r=self.simulate(3,['candidate'],['FCC','Claude-compatible']);self.assertEqual(len(self.calls),1);self.assertEqual(r.state['tasks']['antenna']['status'],'candidate')
    def test_single_provider_cannot_self_review(self):
        r=self.simulate(4,['candidate'],['Kiro']);self.assertEqual(len(self.calls),1);self.assertEqual(r.state['tasks']['antenna']['status'],'candidate')
    def test_readonly_mutation_holds(self):
        r=self.simulate(2,['candidate','mutate']);self.assertTrue(r.hold.exists());self.assertTrue(r.lock.exists());self.assertIn('inflight',r.state);self.assertTrue((r.home/'BackupObjects').exists())
    def test_evidence_tamper_holds(self):
        r=self.simulate(2,['candidate','modify_evidence']);self.assertTrue(r.hold.exists())
    def test_timeout_holds(self):
        r=self.simulate(4,['timeout']);self.assertEqual(len(self.calls),1);self.assertTrue(r.hold.exists());self.assertIn('inflight',r.state)
    def test_instruction_change_invalidates_candidate(self):
        r=self.simulate(1,['new_instructions']);self.assertEqual(r.state['tasks']['antenna']['status'],'partial');self.assertNotIn('candidate',r.state['tasks']['antenna'])
    def test_architect_handoff(self):
        r=self.simulate(4,['candidate','candidate','candidate','candidate']);self.assertEqual([x[1] for x in self.calls],['develop','review','develop','review']);self.assertEqual(self.calls[2][2],'tab');self.assertEqual(r.state['tasks']['tab']['status'],'reviewed')
    def test_swarm_manager_handoff(self):
        r=self.runner(3,['Codex','FCC']); r.mode='SWARM'
        events=[]
        def helpers(names,*args,**kwargs):
            events.append(('helpers',list(names)))
            return [{'agent':n,'ok':True,'advice':'Use the existing fixture'} for n in names]
        def writer(name,exe,prompt,log):
            events.append(('writer',name)); self.assertIn('Parallel advisor findings',prompt)
            turn=re.search(r'TURN: ([a-f0-9]+)',prompt).group(1)
            self.manifest(log.parent,'develop','antenna',turn)
            return 0,'done'
        with patch.object(r,'probe',return_value={'editor_world':'/SwagaCup/Test'}),patch.object(r,'resolve',return_value={'Codex':'mock','FCC':'mock'}),patch.object(r,'run_agent',side_effect=writer),patch('team.competing_processes',return_value=[]),patch('team.free_memory_gib',return_value=10),patch('team.swarm.run',side_effect=helpers):r.run()
        self.assertEqual([e[0] for e in events],['helpers','writer']);self.assertEqual(r.state['tasks']['antenna']['status'],'candidate');self.assertFalse(r.lock.exists())
    def test_swarm_mutation_holds_before_writer(self):
        r=self.runner(3,['Codex','FCC']);r.mode='SWARM'
        def helpers(*args,**kwargs):
            self.asset.write_bytes(b'unexpected change');return []
        with patch.object(r,'probe',return_value={'editor_world':'/SwagaCup/Test'}),patch.object(r,'resolve',return_value={'Codex':'mock','FCC':'mock'}),patch.object(r,'run_agent') as writer,patch('team.competing_processes',return_value=[]),patch('team.free_memory_gib',return_value=10),patch('team.swarm.run',side_effect=helpers):r.run()
        writer.assert_not_called();self.assertTrue(r.hold.exists());self.assertTrue(r.lock.exists())
    def test_no_progress_bounded(self):
        r=self.simulate(3,['partial','partial','partial']);self.assertEqual(r.state['tasks']['antenna']['status'],'blocked');self.assertEqual(r.choose_task()[0],'tab')
    def test_final_dependency_gate(self):
        r=self.runner();r.state={'tasks':{k:{'status':'reviewed'} for k,_ in core.TASKS}};r.state['tasks']['tab']['status']='blocked';r.state['tasks']['cook']['status']='partial';r.state['tasks']['report']['status']='partial';self.assertIsNone(r.choose_task())
    def test_actual_changes_and_registry(self):
        r=self.simulate(2,['change','candidate']);self.assertEqual(r.state['tasks']['antenna']['status'],'reviewed');runs=list(r.logs.iterdir());self.assertTrue(any((x/'registry_check.json').exists() for x in runs))
    def test_candidate_hash_tamper(self):
        r=self.simulate(1,['candidate']);c=r.state['tasks']['antenna']['candidate'];self.assertTrue(team.verified_candidate(self.root,c,core.inventory(self.root)));self.asset.write_bytes(b'changed');self.assertFalse(team.verified_candidate(self.root,c,core.inventory(self.root)))
    def test_legacy_migration(self):
        r=self.runner();core.write_json(r.state_file,{'tasks':{'antenna':{'status':'reviewed','run':'old'}},'cooldowns':{}});r.acquire()
        try:self.assertEqual(r.state['tasks']['antenna']['status'],'partial');self.assertEqual(r.state['tasks']['antenna']['run'],'old');self.assertTrue(list(r.home.glob('state_pre_v3_*')))
        finally:r.lock.unlink()
    def test_lock_exclusive(self):
        r=self.runner();r.acquire()
        try:
            with self.assertRaises(RuntimeError):self.runner().acquire()
        finally:r.lock.unlink()
    def test_stale_recovery(self):
        r=self.runner();core.write_json(r.lock,{'pid':12345,'inflight':False})
        with patch('team.pid_alive',return_value=False),patch('team.competing_processes',return_value=[]):
            self.assertEqual(team.recovery_status(self.root),'stale');team.recover_lock(self.root)
        self.assertFalse(r.lock.exists())
    def test_interrupted_recovery_requires_confirmation(self):
        r=self.runner();core.write_json(r.lock,{'pid':12345,'inflight':True});core.write_json(r.state_file,{'tasks':{},'inflight':{'task':'tab','run':'old','agent':'Kiro'}})
        with patch('team.pid_alive',return_value=False),patch('team.competing_processes',return_value=[]):
            self.assertEqual(team.recovery_status(self.root),'manual');self.assertRaises(RuntimeError,team.recover_lock,self.root);team.recover_lock(self.root,True)
        self.assertEqual(team.load(r.state_file)['tasks']['tab']['status'],'partial')
    def test_strict_manifest_and_fresh_evidence(self):
        r=self.runner();folder=r.logs/'fixture';folder.mkdir();d=self.manifest(folder,'develop','antenna','a');status,_,ev=team.strict_result(self.root,d,'antenna','a','develop',{},{});self.assertEqual(status,'candidate');self.assertEqual(len(ev),3)
        self.assertEqual(team.strict_result(self.root,d,'antenna','a','develop',ev,{})[0],'partial');d['criteria'].pop();self.assertEqual(team.strict_result(self.root,d,'antenna','a','develop',{},{} )[0],'partial')
    def test_review_binds_candidate(self):
        r=self.runner();folder=r.logs/'fixture';folder.mkdir();d=self.manifest(folder,'review','antenna','a',candidate_id='old');self.assertEqual(team.strict_result(self.root,d,'antenna','a','review',{}, {},{'turn':'new'})[0],'partial')
    def test_evidence_path_guard(self):
        r=self.runner();folder=r.logs/'fixture';folder.mkdir();d=self.manifest(folder,'develop','antenna','a');d['criteria'][0]['evidence']=['../../outside.txt'];self.assertEqual(team.strict_result(self.root,d,'antenna','a','develop',{}, {})[0],'partial')
    def test_backup_integrity(self):
        path=self.root/'backups';inv=core.inventory(self.root,path);h=inv['Content/test.uasset'];p=path/h[:2]/h;self.assertEqual(p.read_bytes(),b'original');p.write_bytes(b'corrupt');self.assertRaises(RuntimeError,core.inventory,self.root,path)
    def test_toolbox_graph(self):
        base=self.root/'Resources/BlueprintExports';base.mkdir();p=base/'BP.Test.txt';p.write_text('Begin Object Class=/Script/BlueprintGraph.K2Node_CallFunction\nFunctionReference=(MemberName="Demo")\nLinkedTo=(X)\nEnd Object');self.assertEqual(toolbox.exports(self.root,'test')[0]['path'],'Resources/BlueprintExports/BP.Test.txt');self.assertIn('Demo',toolbox.graph_summary(self.root,p.name)['function_members']);self.assertRaises(ValueError,toolbox.graph_summary,self.root,'../../AGENTS.md')
    def test_registry_bridge_path_guard(self):
        self.assertRaises(ValueError,bridge.inspect_assets,self.root,['/Game/Stock']);with_package='/SwagaCup/Test'
        with patch('bridge.remote',return_value={with_package:True,'editor_node':'mock'}):self.assertEqual(bridge.inspect_assets(self.root,[with_package]),{with_package:True})
    def test_cli_arguments(self):
        for name in agents.SPECS:
            args,stdin=agents.args_for(name,'mock','task');self.assertTrue(args);self.assertTrue(stdin=='task' or 'task' in args)
        self.assertRaises(ValueError,agents.args_for,'OpenCode','mock','task','paid/model');args,stdin=agents.args_for('Kiro','mock','task');self.assertEqual(args[-1],'task');self.assertEqual(stdin,'')
    def test_install_preserves_state(self):
        import install
        r=self.runner();r.state_file.write_text('{"tasks":{"tab":{"status":"partial"}}}',encoding='utf8');r.user_file.write_text('keep user instruction',encoding='utf8');(r.home/'center.py').write_text('old program',encoding='utf8')
        with patch.object(sys,'argv',['install.py','--root',str(self.root)]),patch('install.competing_processes',return_value=[]),patch('install.subprocess.call',return_value=0):
            self.assertEqual(install.main(),0)
        self.assertIn('partial',r.state_file.read_text());self.assertEqual(r.user_file.read_text(),'keep user instruction');self.assertTrue((r.home/'team.py').exists());self.assertEqual(len(list((r.home/'ProgramBackups').rglob('center.py'))),1);self.assertEqual(self.asset.read_bytes(),b'original')
    def test_editor_dirty_stops(self):
        r=self.runner();data={'editor_world':'/SwagaCup/Test','pie':False,'dirty_mod_packages':['/SwagaCup/Unsaved']}
        import subprocess
        with patch('team.subprocess.run',return_value=subprocess.CompletedProcess([],0,json.dumps(data),'')):
            self.assertRaises(RuntimeError,r.probe)
    def test_subprocess_capture(self):
        r=self.runner();r.acquire();folder=r.logs/'test';folder.mkdir();(folder/'prompt.txt').write_text('fixture')
        try:
            with patch('agents.args_for',return_value=([sys.executable,'-c','print("hello fixture",flush=True)'],'')):
                code,tail=r.run_agent('Kiro','unused','fixture',folder/'agent.log')
            self.assertEqual(code,0);self.assertIn('hello fixture',tail);self.assertIn('hello fixture',(folder/'agent.log').read_text())
        finally:r.lock.unlink(missing_ok=True)
    def test_subprocess_timeout(self):
        r=self.runner();r.acquire();r.timeout=.15;r.idle=2;folder=r.logs/'test';folder.mkdir();(folder/'prompt.txt').write_text('fixture')
        try:
            with patch('agents.args_for',return_value=([sys.executable,'-c','import time; time.sleep(5)'],'')):
                code,_=r.run_agent('Kiro','unused','fixture',folder/'agent.log')
            self.assertEqual(code,124);self.assertTrue(r.hold.exists())
        finally:r.lock.unlink(missing_ok=True)

if __name__=='__main__':unittest.main(verbosity=2)
