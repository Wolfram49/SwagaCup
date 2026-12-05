import unittest
import scheduler as s

class SchedulerTests(unittest.TestCase):
    def setUp(self):self.state={}; self.models={'Codex':'a','OpenCode':'b'}
    def add(self,n,status,t=900,turn=None,role='develop'):
        s.record(self.state,n,'killfeed',role,self.models,t,status,turn)
    def pick(self,names=('Codex','OpenCode'),role='develop'):
        return s.pick(names,self.state,'killfeed',role,self.models)
    def test_cold_start(self):self.assertEqual(self.pick(('OpenCode','Codex')),'Codex')
    def test_retains_winner(self):
        for _ in range(4):self.add('OpenCode','accepted',200)
        for _ in range(8):self.assertEqual(self.pick(),'OpenCode')
    def test_failure_not_rewarded_for_speed(self):
        for _ in range(4):self.add('Codex','failed',1)
        self.assertEqual(self.pick(),'OpenCode')
    def test_faster_accepted_wins(self):
        for _ in range(4):self.add('Codex','accepted',1800);self.add('OpenCode','accepted',120)
        self.assertEqual(self.pick(),'OpenCode')
    def test_model_role_specific(self):
        for _ in range(4):self.add('OpenCode','reviewed',100,role='review')
        self.assertEqual(self.pick(),'Codex');self.assertEqual(self.pick(role='review'),'OpenCode')
        self.models['OpenCode']='new';self.assertEqual(self.pick(role='review'),'Codex')
    def test_eligibility(self):self.add('Codex','accepted');self.assertEqual(self.pick(('OpenCode',)),'OpenCode')
    def test_upgrade_not_double_counted(self):
        self.add('Codex','candidate',turn='one');self.add('Codex','accepted',turn='one')
        rows=self.state['routing']['Codex|a'];self.assertEqual(len(rows),1);self.assertEqual(rows[0]['outcome'],'accepted')
    def test_bounded(self):
        for _ in range(90):self.add('Codex','failed')
        self.assertEqual(len(self.state['routing']['Codex|a']),40)
