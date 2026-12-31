"""Offline regressions. All text, libraries and model responses are disposable."""
from contextlib import closing
from pathlib import Path
from io import BytesIO
import http.client
import http.server
import json
import sqlite3
import tempfile
import unittest
import completion
import hearth
import test_hearth as fixture
from records import copy_library

def turns(text='Evidence from the original user'):
    return [dict(role='user',content=text),dict(role='assistant',content='Fictional answer')]

def sample(parts,model='local-model',stop='stop',done=True):
    frames=[]
    for s in parts+[None]:
        choice=dict(delta={'content':s} if s else {},finish_reason=None if s else stop)
        frames.append(dict(model=model,choices=[choice]))
    frames.append(dict(usage=dict(completion_tokens=8),choices=[]))
    return b''.join(b'data: '+json.dumps(frame).encode()+b'\r\n\r\n' for frame in frames)+(b'data: [DONE]\n\n' if done else b'')

class StreamAPI(fixture.Fixture):
    def do_POST(self):
        body=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        self.server.request_body=body
        data=self.server.data
        self.send_response(200)
        self.send_header('Content-Type','text/event-stream; charset=utf-8')
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)

class Workspaces(unittest.TestCase):
    def setUp(self):
        fixture.Tests.setUp(self)
        self.call=self.app.dispatch
        self.alice=self.call('companion',dict(name='Aster',instructions='Speak in verse'))
        self.bob=self.call('companion',dict(name='Birch',instructions='Be concise'))
        self.common=dict(space=self.alice,revision=1)
        self.args=dict(self.common,profile=self.p,history=[],message='Where?')
        self.fact=dict(self.common,approved=True,turn=0,text='Shelf 47',history=turns())
    def test_review_and_correction(self):
        state=self.call('remember',self.fact)
        key=state['facts'][0]['id']
        self.assertEqual(state['revision'],2)
        change=dict(space=self.alice,id=key,text='Bin 83',approved=True,revision=2)
        updated=self.call('remember',change)
        self.assertEqual(updated['facts'],[dict(id=key,text='Bin 83')])
        old=self.call('fact',change)
        self.assertEqual(old['earlier'][0][0],'Shelf 47')
        self.assertEqual(old['excerpt'],turns()[0]['content'])
        plan=self.call('preview',dict(self.args,revision=3))
        self.assertFalse(hasattr(self.backend,'request_body'))
        self.call('chat',dict(self.args,revision=3))
        self.assertEqual(plan['messages'],self.backend.request_body['messages'])
        prompt=plan['messages'][0]['content']
        self.assertIn('Bin 83',prompt)
        for withheld in ['Shelf 47','Evidence','Fictional answer','Birch']:self.assertNotIn(withheld,prompt)
        self.call('remember',dict(change,revision=3,delete=True))
        with self.assertRaises(ValueError):self.call('fact',change)
        with self.app.store.connection() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM versions').fetchone(),(0,))
    def test_other_and_guest(self):
        self.call('remember',self.fact)
        for space in [self.bob,0]:
            self.call('chat',dict(self.args,space=space))
            for value in ['Shelf 47','Speak in verse','Aster']:
                self.assertNotIn(value,str(self.backend.request_body))
            with self.assertRaises(ValueError):self.call('fact',dict(space=space,id=1))
            self.assertFalse(self.call('space',dict(space=space))['state']['facts'])
        self.assertFalse(self.call('init',{})['state']['space'])
        self.assertEqual(hearth.Store(self.home).state(self.alice)['facts'][0]['text'],'Shelf 47')
    def test_source_boundaries(self):
        for override in [dict(approved=1),dict(approved=False),dict(space=0),dict(turn=-1),dict(turn=1),
                         dict(history=turns('x'*2001)),dict(text=' '*5),dict(revision=None),dict(text='a'*801)]:
            with self.subTest(fields=override.keys()),self.assertRaises(ValueError):
                self.call('remember',dict(self.fact,**override))
        self.assertEqual(self.app.store.state(self.alice)['revision'],1)
        evidence=dict(self.fact,history=turns()+turns('Second'),turn=1,excerpt='External')
        self.call('remember',evidence)
        self.assertEqual(self.call('fact',dict(self.common,id=1))['excerpt'],'Second')
    def test_outdated_state(self):
        self.call('remember',self.fact)
        for op,data in [('preview',self.args),('chat',self.args),('remember',self.fact),
                        ('save',dict(self.common,kind='note',text='old',title='a')),
                        ('companion',dict(self.common,delete=True,confirm=self.alice))]:
            with self.assertRaisesRegex(ValueError,'changed'):self.call(op,data)
        self.assertFalse(hasattr(self.backend,'request_body'))
    def test_saved_copies_scope(self):
        for kind in ['note','chat','profile']:
            data=dict(self.args,kind=kind,title='one',text='note',history=turns(),chatRevision=1,
                      key='SECRET-134',instructions='TEMP-358')
            i=self.call('save',data)[0]['id']
            stored=self.call('load',dict(id=i,space=self.alice))
            self.assertNotIn('SECRET-134',str(stored))
            self.assertNotIn('TEMP-358',str(stored))
            if kind=='chat':self.assertEqual(stored['data']['revision'],1)
            for other in (0,self.bob):
                self.assertFalse(self.call('delete',dict(id=i,space=other)))
                with self.assertRaises(ValueError):self.call('load',dict(id=i,space=other))
        self.assertEqual(len(self.app.store.items(self.alice)),3)
        self.call('remember',self.fact)
        with self.assertRaises(ValueError):self.call('companion',dict(self.common,revision=2,delete=True))
        self.call('companion',dict(self.common,revision=2,delete=True,confirm=self.alice))
        with self.app.store.connection() as db:
            for table in ('items','facts','versions'):
                self.assertEqual(db.execute('SELECT count(*) FROM '+table).fetchone(),(0,))
        self.assertEqual(self.app.store.catalog(),[dict(name='Birch',id=self.bob)])
    def test_full_and_trimmed(self):
        data=dict(self.args,profile=dict(self.p,context=1024,cap=256),history=turns('a'*560)*13)
        plan=self.call('plan',data)
        self.assertGreater(plan['omitted'],0)
        with self.assertRaisesRegex(ValueError,'omitted'):self.call('chat',data)
        self.assertFalse(hasattr(self.backend,'request_body'))
        self.call('chat',dict(data,acceptOmitted=plan['omitted']))
        msgs=self.backend.request_body['messages']
        self.assertEqual(len(msgs),2+2*(13-plan['omitted']))
        self.assertEqual(msgs[0]['role'],'system')
        self.assertEqual(msgs[-1]['content'],'Where?')
        self.assertEqual(len(data['history']),26)
        with self.assertRaises(ValueError):self.call('plan',dict(data,history=turns()*100))
    def test_server_disappeared(self):
        with self.assertRaisesRegex(ValueError,'disappeared'):
            self.call('chat',dict(self.args,profile=dict(self.p,model='different')))
        self.assertFalse(hasattr(self.backend,'request_body'))
    def test_http_stream_and_truncation(self):
        backend=fixture.start(http.server.ThreadingHTTPServer(('127.0.0.1',0),StreamAPI))
        self.addCleanup(backend.server_close)
        self.addCleanup(backend.shutdown)
        for done in (True,False):
            backend.data=sample(['Hello ','world'],done=done)
            with closing(http.client.HTTPConnection('127.0.0.1',self.app.server_port,timeout=4)) as c:
                body=dict(self.args,profile=fixture.settings(backend.server_port))
                c.request('POST','/stream',json.dumps(body),{'Content-Type':'application/json','X-Hearth':self.app.token,'Origin':self.app.origin})
                r=c.getresponse()
                self.assertEqual(r.getheader('Content-Type'),'application/x-ndjson')
                lines=[json.loads(line) for line in r.read().splitlines()]
                self.assertTrue(backend.request_body['stream'])
                self.assertEqual(lines[0],dict(draft='Hello'))
                if done:self.assertEqual(lines[-1]['value']['text'],'Hello world');self.assertGreaterEqual(lines[-1]['value']['first_text_s'],0)
                else:
                    self.assertIn('error',lines[-1])
                    self.assertTrue(all('value' not in l for l in lines))
    def test_restore_no_overwrite(self):
        self.call('remember',self.fact)
        backup=self.home/'saved.sqlite3'
        copy_library(self.app.store.path,backup)
        with self.assertRaises(ValueError):copy_library(self.app.store.path,backup)
        target=self.home/'fresh'
        copy_library(backup,target/'community.sqlite3')
        self.assertEqual(hearth.Store(target).state(self.alice),self.app.store.state(self.alice))
        with self.assertRaises(ValueError):copy_library(backup,self.app.store.path)
        invalid=self.home/'wrong'
        with closing(sqlite3.connect(invalid)) as other:
            other.execute('CREATE TABLE unrelated(id INT)')
        with self.assertRaises(ValueError):copy_library(invalid,target/'wrong')
        self.assertFalse((target/'wrong').exists())
    def test_copy_legacy_only_on_request(self):
        legacy=self.home/'previous'
        with closing(sqlite3.connect(legacy)) as db, db:
            db.execute('CREATE TABLE items (id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT, title TEXT, body TEXT)')
            db.execute('INSERT INTO items (kind,title,body) VALUES (?,?,?)',('note','legacy','"blue"'))
        source=legacy.read_bytes()
        other=self.home/'copy'
        with self.assertRaises(ValueError):copy_library(legacy,other/'community.sqlite3')
        copy_library(legacy,other/'community.sqlite3',accept_legacy=True)
        store=hearth.Store(other)
        self.assertEqual(store.load(1)['data'],'blue')
        self.assertEqual(legacy.read_bytes(),source)
        self.assertFalse(store.catalog())

class Responses(unittest.TestCase):
    def test_text_contract(self):
        for why,model,text in [('stop','x',''),('length','x','partial'),('stop','y','wrong'),
                               ('stop','x','<think>hidden'),('stop',None,'missing')]:
            with self.assertRaises(ValueError):
                completion.parse(dict(model=model,choices=[dict(finish_reason=why,message=dict(content=text))]),'x')
    def test_stream_identity_and_end(self):
        for override in [dict(stop=None),dict(model='other'),dict(done=False),dict(stop='length'),dict(stop='tool_calls')]:
            with self.assertRaises(ValueError):
                completion.stream(BytesIO(sample(['some'],**override)),'local-model',lambda s:None)
    def test_stream_filters_and_usage(self):
        drafts=[]
        result=completion.stream(BytesIO(sample(['<thi','nk>extra','</think>answer'])),'local-model',drafts.append)
        self.assertNotIn('extra',str(drafts))
        self.assertEqual(result['text'],'answer')
        self.assertEqual(result['tokens'],8)
    def test_self_check(self):
        hearth.self_check()
        self.assertEqual(hearth.DATA.name,'HearthCommunity-0.4')

class Practice(unittest.TestCase):
    def test_ephemeral_port_and_two_protocols(self):
        import practice
        with practice.rehearsal() as (temp,port),hearth.App(temp,port) as app:
            init=app.dispatch('init',{})
            self.assertTrue(init['practice'])
            self.assertFalse(init['windows'])
            self.assertEqual(init['servers'],{'Custom':port})
            p=dict(fixture.settings(port,'Custom'),model=practice.MODEL)
            req=dict(profile=p,message='hello',history=[])
            self.assertEqual(app.dispatch('models',req),[practice.MODEL])
            self.assertIn('0 prior',app.dispatch('chat',req)['text'])
            drafts=[]
            r=app.dispatch('stream',dict(req,history=turns(),instructions='Help'),drafts.append)
            self.assertTrue(drafts)
            self.assertIn('1 prior',r['text'])
            self.assertIn('present',r['text'])
            for op in ('launch','backup','models','chat'):
                with self.assertRaises(ValueError):app.dispatch(op,dict(req,profile=dict(p,port=1)))
            with self.assertRaises(ValueError):app.dispatch('models',dict(req,key='do not send'))
        self.assertFalse(temp.exists())
    def test_one_in_flight(self):
        with tempfile.TemporaryDirectory() as d,hearth.App(d) as a:
            with a.inference,self.assertRaisesRegex(ValueError,'still running'):
                a.dispatch('chat',dict(profile=fixture.settings(1),message='hi',history=[]))
