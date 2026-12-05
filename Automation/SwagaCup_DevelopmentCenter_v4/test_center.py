import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
import core as center
import bridge

class CoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name)
        for path in ('Content','Automation','Resources'): (self.root/path).mkdir()
        for path in ('AGENTS.md','SwagaCup.uplugin','Resources/ObserverHUD_AutomationRequirements_Reference.md','Automation/squad_editor_ui.py'):
            (self.root/path).write_text('fixture')
        self.asset=self.root/'Content/test.uasset';self.asset.write_bytes(b'original')
    def tearDown(self): self.tmp.cleanup()
    def test_backup_hash_delta(self):
        backups=self.root/'backups'; before=center.inventory(self.root,backups)
        h=before['Content/test.uasset'];self.assertEqual((backups/h[:2]/h).read_bytes(),b'original')
        self.asset.write_bytes(b'changed');after=center.inventory(self.root)
        self.assertEqual(len(center.delta(before,after)),1)
        self.asset.unlink();self.assertIsNone(center.delta(before,center.inventory(self.root))['Content/test.uasset']['after'])
    def test_evidence_gate(self):
        report={'task':'tab','turn':'123','status':'candidate','evidence':['Resources/test.txt'],'tests':[{'name':'native Tab','result':'PASS'}]}
        p=self.root/'Resources/test.txt';p.write_text('new test evidence')
        self.assertEqual(center.verify_report(self.root,report,'tab','123',{}, {})[0],'partial')
        changes={'Content/test.uasset':{'before':'a','after':'b'}}
        self.assertEqual(center.verify_report(self.root,report,'tab','123',changes,{})[0],'candidate')
        self.assertEqual(center.verify_report(self.root,report,'tab','other',changes,{})[0],'partial')
        self.assertEqual(center.verify_report(self.root,report,'tab','123',changes,{'Resources/test.txt':center.digest(p)})[0],'partial')
        report['tests'][0]['result']='NOT_TESTED';self.assertEqual(center.verify_report(self.root,report,'tab','123',changes,{})[0],'partial')
        report['tests'][0]['result']='PASS';report['evidence']=['../outside.txt'];self.assertEqual(center.verify_report(self.root,report,'tab','123',changes,{})[0],'partial')
        q=self.root/'Automation/DevelopmentCenter/result.json';q.parent.mkdir();q.write_text('{}');report['evidence']=['Automation/DevelopmentCenter/result.json'];self.assertEqual(center.verify_report(self.root,report,'tab','123',changes,{})[0],'partial')
    def test_classification(self):
        for msg,expected in [('usage limit','quota'),('503 unavailable','transient'),('invalid api key','auth'),('other','error')]:self.assertEqual(center.classify(1,msg),expected)
    def test_bridge_path_guard(self):
        with self.assertRaises(ValueError):bridge.inspect_widgets(self.root,'/Game/Stock',['Name'])
        with patch('bridge.remote',return_value=[{'name':'NameLabel'}]) as p:
            self.assertEqual(bridge.inspect_widgets(self.root,'/SwagaCup/ObserverHUD/Widgets/WBP_ObserverPlayerRow',['NameLabel'])[0]['name'],'NameLabel')
            self.assertIn("'/SwagaCup/ObserverHUD/Widgets/WBP_ObserverPlayerRow'",p.call_args.args[1])

if __name__=='__main__': unittest.main(verbosity=2)
