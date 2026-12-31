"""Fictional local examples for reviewed branches."""
import http.server
import sqlite3
import unittest
from unittest.mock import patch
import hearth
import test_hearth as fixture
import test_community as other
from records import copy_library

def exchange(q,a):
    return [{'role':'user','content':q},{'role':'assistant','content':a}]

class Branches(unittest.TestCase):
    def setUp(self):
        other.Workspaces.setUp(self)
        rows=exchange('Water the basil on Friday.','Friday it is.')+exchange('Where is the key?','Shelf 47.')
        self.base=dict(self.args,history=rows,chatRevision=1,originProfile=self.p,
                       picks=[1],title='The garden',message='Where is the key and what happens on Friday?')
    def save(self,d):
        return self.call('save',dict(d,kind='chat',profile=d['originProfile']))[0]['id']
    def preview(self,d):
        return self.call('branchPreview',d)
    def send(self,d,preview=None):
        return self.call('chat',dict(d,branchTicket=(preview or self.preview(d))['ticket']))
    def finish(self,d,result):
        return self.call('finishBranch',dict(space=d['space'],revision=d['revision'],receipt=result['branchReceipt']))
    def test_saved_correction_matches_wire_and_restore(self):
        i=self.save(self.base)
        original=self.app.store.load(i,self.alice)
        self.call('remember',self.fact)
        self.call('remember',dict(self.common,revision=2,id=1,text='Bin 83',approved=True))
        d=dict(self.base,sourceId=i,revision=3,instructions='Keep it short.',key='TEMP-KEY')
        r=self.preview(d)
        self.assertFalse(hasattr(self.backend,'request_body'))
        self.assertEqual(r['kept'],[1])
        self.assertIn('Bin 83',str(r['messages']))
        self.assertIn('basil',str(r['messages']))
        self.assertNotIn('47',str(r['messages']))
        result=self.send(d,r)
        self.assertEqual(r['messages'],self.backend.request_body['messages'])
        self.assertEqual(len(self.app.store.items(self.alice)),1)
        child=self.finish(d,result)
        self.assertEqual(len(child['items']),2)
        self.assertEqual(child,self.finish(d,result))
        self.assertEqual(child['history'],d['history'][:2]+exchange(d['message'],result['text']))
        self.assertEqual(self.app.store.load(i,self.alice),original)
        self.assertEqual(self.app.store.state(self.alice)['revision'],3)
        with self.app.store.connection() as db:
            rows=db.execute('SELECT body FROM items').fetchall()
            self.assertNotIn('TEMP-KEY',str(rows))
            self.assertNotIn('Keep it short',str(rows))
        saved=self.home/'backup.sqlite3'
        copy_library(self.app.store.path,saved)
        target=self.home/'new'
        copy_library(saved,target/'community.sqlite3')
        with hearth.App(target) as app:
            data=app.store.load(child['id'],self.alice)['data']
            self.assertEqual(data['parent'],i)
            self.assertEqual(data['kept'],[1])
            self.assertEqual(data['history'],child['history'])
            self.assertEqual(app.store.load(i,self.alice),original)
            self.assertEqual(app.store.state(self.alice)['facts'][0]['text'],'Bin 83')
            self.assertEqual(app.store.items(0),[])
    def test_model_switch_and_guest_fresh(self):
        old=dict(self.p,model='previous-model')
        d=dict(self.base,space=0,revision=0,chatRevision=0,originProfile=old,picks=[])
        preview=self.preview(d)
        self.assertEqual(preview['messages'],[dict(role='user',content=d['message'])])
        result=self.send(d,preview)
        saved=self.finish(d,result)
        self.assertEqual(len(saved['history']),2)
        self.assertEqual(len(saved['items']),2)
        child=self.app.store.load(saved['id'])['data']
        self.assertEqual(child['profile']['model'],self.p['model'])
        self.assertEqual(self.app.store.load(child['parent'])['data']['profile']['model'],old['model'])
        self.assertEqual(self.app.store.items(self.alice),[])
    def test_workspace_and_source_boundary(self):
        i=self.save(self.base)
        for space in [0,self.bob]:
            with self.assertRaises(ValueError):
                self.preview(dict(self.base,sourceId=i,space=space,revision=int(bool(space))))
        for fields in [dict(history=self.base['history'][:2]),dict(chatRevision=0),
                       dict(originProfile=dict(self.p,model='other'))]:
            with self.assertRaises(ValueError):self.preview(dict(self.base,sourceId=i,**fields))
        r=self.preview(self.base)
        self.call('space',dict(space=self.bob))
        with self.assertRaises(ValueError):self.send(self.base,r)
        result=self.send(self.base)
        with self.assertRaises(ValueError):self.finish(dict(self.base,space=self.bob),result)
        self.call('space',dict(space=0))
        with self.assertRaises(ValueError):self.finish(self.base,result)
        self.assertEqual(len(self.app.store.items(self.alice)),1)
    def test_fields_change_invalidates_ticket(self):
        for field in [dict(picks=[]),dict(revision=2),dict(message='changed'),dict(instructions='changed'),
                      dict(title='changed'),dict(profile=dict(self.p,temp=.6)),dict(profile=dict(self.p,model='new')),
                      dict(profile=dict(self.p,context=1024)),dict(streaming=True),dict(history=self.base['history'][:2])]:
            with self.subTest(change=field),self.assertRaises(ValueError):
                self.send(dict(self.base,**field),self.preview(self.base))
        self.assertFalse(hasattr(self.backend,'request_body'))
    def test_changed_fact_during_preview_and_after_reply(self):
        r=self.preview(self.base)
        self.call('remember',self.fact)
        with self.assertRaises(ValueError):self.send(self.base,r)
        self.assertFalse(hasattr(self.backend,'request_body'))
        d=dict(self.base,revision=2)
        result=self.send(d)
        self.call('remember',dict(self.common,id=1,delete=True,approved=True,revision=2))
        with self.assertRaises(ValueError):self.finish(d,result)
        self.assertEqual(self.app.store.items(self.alice),[])
    def test_disappearing_source(self):
        d=dict(self.base,sourceId=self.save(self.base))
        result=self.send(d)
        self.call('delete',dict(self.common,id=d['sourceId']))
        with self.assertRaises(ValueError):self.finish(d,result)
        self.assertFalse(self.app.store.items(self.alice))
    def test_rollback_parent_on_failed_child(self):
        result=self.send(self.base)
        with self.app.store.connection(True) as db:
            db.execute("""CREATE TRIGGER fail_child BEFORE INSERT ON items WHEN NEW.title='The garden'
                          BEGIN SELECT RAISE(ABORT,'fixture'); END""")
        with self.assertRaises(sqlite3.IntegrityError):self.finish(self.base,result)
        self.assertEqual(self.app.store.items(self.alice),[])
    def test_budget_order_and_storage(self):
        rows=sum((exchange(str(i)+' '+('g'*520),'OK') for i in range(1,9)),[])
        d=dict(self.base,history=rows,picks=[8,2,6,4,3],profile=dict(self.p,context=1024,cap=256))
        r=self.preview(d)
        self.assertTrue(r['omitted'] and r['kept'])
        self.assertEqual(r['omitted']+r['kept'],[2,3,4,6,8])
        out=self.finish(d,self.send(d,r))
        self.assertEqual(out['history'][:-2],r['messages'][1:-1])
        self.assertEqual(self.backend.request_body['messages'],r['messages'])
        self.assertEqual(len(out['items']),2)
    def test_invalid_pairs(self):
        for picks in ([0],[False],[1,1],[1,3],['2'],None):
            with self.assertRaises(ValueError):self.preview(dict(self.base,picks=picks))
        for rows in ([],self.base['history'][:-1],list(reversed(self.base['history']))):
            with self.assertRaises(ValueError):self.preview(dict(self.base,history=rows))
        hundred=self.base['history']*50
        self.assertEqual(len(self.preview(dict(self.base,history=hundred,picks=[100]))['kept']),1)
        with self.assertRaises(ValueError):self.preview(dict(self.base,history=hundred,picks=list(range(1,101))))
    def test_stop_in_stream_retry_and_no_unconfirmed_save(self):
        server=fixture.start(http.server.ThreadingHTTPServer(('127.0.0.1',0),other.StreamAPI))
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        d=dict(self.base,streaming=True,profile=fixture.settings(server.server_port),sourceId=self.save(self.base))
        def stream(emit):
            return self.call('stream',dict(d,branchTicket=self.preview(d)['ticket']),emit)
        server.data=other.sample(['begin',' end'])
        def stop(_):raise BrokenPipeError('stopped')
        with self.assertRaises(BrokenPipeError):stream(stop)
        for data in (other.sample(['partial'],done=False),other.sample(['partial'],stop='length'),
                     other.sample(['partial'],model='wrong')):
            server.data=data
            with self.assertRaises(ValueError):stream(lambda _:None)
        server.data=other.sample(['Full',' reply'])
        abandoned=stream(lambda _:None)
        result=stream(lambda _:None)
        with self.assertRaises(ValueError):self.finish(d,abandoned)
        self.assertEqual(len(self.app.store.items(self.alice)),1)
        saved=self.finish(d,result)
        self.assertEqual(saved['history'][-1]['content'],'Full reply')
        self.assertEqual(len(saved['items']),2)
    def test_practice_is_an_independent_launch(self):
        with patch.object(hearth.subprocess,'Popen') as launch:
            launch.return_value.poll.return_value=None
            self.assertTrue(self.call('openPractice',dict(profile=self.p,key='private')))
            command=launch.call_args.args[0]
            self.assertEqual(command[-1],'--practice')
            self.assertNotIn('private',str(command))
            with self.assertRaises(ValueError):self.call('openPractice',{})
            self.assertEqual(launch.call_count,1)

