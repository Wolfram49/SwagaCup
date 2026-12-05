import hashlib,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import agents,team,install

class HotfixTests(unittest.TestCase):
    def test_nested_acp_events(self):
        seen={}
        def event(**u):return json.dumps({'type':'sessionUpdate','data':{'update':u}})
        msg=agents.display_line(event(sessionUpdate='tool_call',toolCallId='a',title='Read File',rawInput={'path':'Automation/test.py'}),seen)
        self.assertIn('Automation/test.py',msg)
        self.assertEqual(agents.display_line(event(sessionUpdate='tool_call_update',toolCallId='a',status='failed',rawOutput={'exitCode':1}),seen),'[tool FAILED] Read File | exit=1')
    def test_flat_acp_compat(self):
        self.assertIn('Read',agents.display_line(json.dumps({'update':{'sessionUpdate':'tool_call','title':'Read'}})))
    def test_suppress_thought_and_token_spam(self):
        for typ in ('agent_thought_chunk','agent_message_chunk'):
            self.assertEqual(agents.display_line(json.dumps({'type':'sessionUpdate','data':{'update':{'sessionUpdate':typ,'content':{'text':'chunk'}}}})),'')
    def test_integrity_delta_preserves_guard(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);state=p/'state.json';state.write_text('{}');(p/'old.py').write_text('old');(p/'same.py').write_text('same');(p/'changed.py').write_text('a')
            before={x.name:team.digest(x) for x in p.glob('*.py')};sh=team.digest(state)
            (p/'old.py').unlink();(p/'changed.py').write_text('b');(p/'new.py').write_text('new');state.write_text('{"x":1}')
            self.assertEqual({x['file']:x['status'] for x in team.integrity_changes(p,state,sh,before)},{'state.json':'modified','changed.py':'modified','new.py':'added','old.py':'removed'})
    def test_archive_only_known_hash(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'known.py').write_bytes(b'a');(p/'other.py').write_bytes(b'b')
            with patch.object(install,'KNOWN_INTERRUPTED_FILES',{'known.py':hashlib.sha256(b'a').hexdigest(),'other.py':hashlib.sha256(b'a').hexdigest()}):
                self.assertEqual(install.archive_known_scratch(p,'test'),['known.py'])
            self.assertFalse((p/'known.py').exists());self.assertTrue((p/'other.py').exists());self.assertEqual((p/'ProgramBackups/test/InterruptedKiroScratch/known.py').read_bytes(),b'a')
