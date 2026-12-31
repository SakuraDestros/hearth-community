"""An optional local rehearsal. No model, transcript log or persistent data."""
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import json
import time

MODEL = 'practice-only'

def packet(value):
    return b'data: '+json.dumps(value).encode()+b'\n\n'

class Responder(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def respond(self,data):
        raw=json.dumps(data).encode()
        self.send_response(200)
        self.send_header('Content-Type','application/json')
        self.send_header('Content-Length',str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if self.path!='/v1/models':return self.send_error(404)
        self.respond(dict(data=[dict(id=MODEL)]))

    def do_POST(self):
        if self.path!='/v1/chat/completions':return self.send_error(404)
        try:
            self.connection.settimeout(6)
            size=int(self.headers.get('Content-Length','0'))
            if not 1<=size<=5_000_000:raise ValueError()
            body=json.loads(self.rfile.read(size))
            messages=body['messages']
            if body['model']!=MODEL or not messages:raise ValueError()
            count=sum(x['role']=='assistant' for x in messages)
            extra='present' if messages[0]['role']=='system' else 'absent'
        except (ValueError,KeyError,TypeError,OSError):
            return self.send_error(400)
        pieces=['Practice reply. No model is running here. ',
                f'I received {count} prior exchange(s). ',
                f'System context was {extra}. ',
                'Try saving a copy or starting a new chat.']
        try:
            if not body.get('stream'):
                return self.respond(dict(model=MODEL,choices=[dict(finish_reason='stop',
                    message=dict(role='assistant',content=''.join(pieces)))]))
            self.send_response(200)
            self.send_header('Content-Type','text/event-stream')
            self.end_headers()
            for piece in pieces:
                self.wfile.write(packet(dict(model=MODEL,choices=[dict(delta=dict(content=piece))])))
                self.wfile.flush()
                time.sleep(.32)
            self.wfile.write(packet(dict(model=MODEL,choices=[dict(delta={},finish_reason='stop')]))+b'data: [DONE]\n\n')
        except OSError:
            pass

@contextmanager
def rehearsal():
    with TemporaryDirectory(prefix='hearth-practice-') as tmp, ThreadingHTTPServer(('127.0.0.1',0),Responder) as server:
        thread=Thread(target=server.serve_forever,kwargs={'poll_interval':.03},daemon=True)
        thread.start()
        try:
            yield Path(tmp).resolve(),server.server_port
        finally:
            server.shutdown()
            thread.join(timeout=2)
