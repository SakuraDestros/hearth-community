import http.server,json,threading,unittest,tempfile,http.client
from pathlib import Path
import hearth

class Fixture(http.server.BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def reply(self,d):
        data=json.dumps(d).encode()
        self.send_response(200)
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def do_GET(self):
        if self.path!='/v1/models':return self.send_error(404)
        self.reply(dict(data=[dict(id='local-model')]))
    def do_POST(self):
        if self.path!='/v1/chat/completions':return self.send_error(404)
        body=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        self.server.request_body=body
        self.reply(dict(model=body['model'],choices=[dict(finish_reason='stop',message=dict(content='<think>internal</think>Test reply <img src=x>'))],usage=dict(completion_tokens=8)))

def start(s):
    threading.Thread(target=s.serve_forever,kwargs={'poll_interval':.02},daemon=True).start()
    return s

def settings(port,engine='Tandem'):
    return dict(engine=engine,port=port,model='local-model',temp=.4,cap=512,context=8192,layers=-1,margin=4096)

class Tests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home=Path(tmp.name)
        self.app=start(hearth.App(self.home))
        self.backend=start(http.server.ThreadingHTTPServer(('127.0.0.1',0),Fixture))
        for server in [self.app,self.backend]:
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)
        self.p=settings(self.backend.server_port)
    def test_protocol(self):
        for e in hearth.SERVERS:
            self.p['engine']=e
            args=dict(profile=self.p,key='temporary',history=[],instructions='Concise',message='Hello')
            self.assertEqual(self.app.dispatch('models',args),['local-model'])
            self.assertEqual(self.app.dispatch('chat',args)['text'],'Test reply <img src=x>')
            self.assertEqual(self.backend.request_body['messages'][0]['role'],'system')
            self.assertNotIn('temporary',str(self.backend.request_body))
    def test_storage(self):
        for kind in ['profile','chat']:
            data=dict(kind=kind,profile=dict(self.p,key='tempkey123'),key='tempkey123',title='copy',instructions='excluded123',
                      history=[dict(role='user',content='example'),dict(role='assistant',content='answer')])
            i=self.app.store.save(data)[0]['id']
            saved=hearth.Store(self.home).load(i)
            self.assertNotIn('tempkey123',str(saved))
            self.assertNotIn('excluded123',str(saved))
            self.assertEqual('example' in str(saved),kind=='chat')
            self.assertEqual(self.app.dispatch('delete',dict(id=i)),[])
    def test_scope(self):
        for port in [-1,0,65536,'127.0.0.1',True]:
            with self.assertRaises(ValueError): hearth.profile(dict(self.p,port=port))
        with self.assertRaises(ValueError): hearth.history([{'role':'system','content':'no'},{}])
    def test_boundary(self):
        for field in ['Origin','X-Hearth','Host','Content-Type',None]:
            headers={'Origin':self.app.origin,'X-Hearth':self.app.token,'Host':self.app.host,'Content-Type':'application/json'}
            if field: headers[field]='invalid'
            c=http.client.HTTPConnection('127.0.0.1',self.app.server_port)
            c.request('POST','/init','{}',headers)
            r=c.getresponse()
            self.assertEqual(r.status,403 if field else 200)
            r.read()
            c.close()
    def test_launch(self):
        for e,filename in hearth.LAUNCHERS.items():
            exe=self.home/filename
            exe.touch()
            model=self.home/'a b.gguf'
            model.touch()
            cmd=hearth.command(dict(self.p,engine=e),exe,model)
            self.assertEqual('--moe-cache-margin-mib' in cmd,e=='Tandem')
            self.assertIn(str(model),cmd)
            self.assertIn('127.0.0.1',cmd)
            shard=self.home/'m-00001-of-00002.gguf'
            shard.touch()
            with self.assertRaises(ValueError):hearth.command(dict(self.p,engine=e),exe,shard)
    def test_bad_alias(self):
        with self.assertRaises(ValueError):hearth.profile(dict(self.p,alias='--bad'))

class Isolation(unittest.TestCase):
    def test_stage(self):
        import build
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            build.stage(root)
            self.assertEqual(set(build.INPUTS),{p.name for p in root.iterdir()})
            self.assertFalse(list(root.rglob('*.sqlite*')))
    def test_empty_first_run(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            (root/'other-data').mkdir()
            (root/'other-data'/'conversations.sqlite3').write_bytes(b'do not import')
            store=hearth.Store(root/'separate')
            self.assertEqual(store.items(),[])
            self.assertEqual((root/'other-data'/'conversations.sqlite3').read_bytes(),b'do not import')
if __name__=='__main__':unittest.main()
