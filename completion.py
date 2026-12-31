"""Strict single-choice text responses and bounded Server-Sent Events."""
import json
import re
import time

def visible(raw,final):
    raw=re.sub(r'<think>.*?</think>','',raw,flags=re.S|re.I)
    raw=re.split(r'</think>',raw,flags=re.I)[-1]
    if not final and raw.rfind('<')>raw.rfind('>'):
        raw=raw[:raw.rfind('<')]
    parts=re.split(r'<think>',raw,flags=re.I)
    if final and len(parts)>1:raise ValueError('Unfinished reasoning. Retry with a larger limit.')
    return parts[0].strip()

def parse(raw,model,*,allow_partial=False):
    if not isinstance(raw,dict) or 'error' in raw:raise ValueError('Server did not return a valid answer.')
    if raw.get('model')!=model:raise ValueError('Model missing or changed. Verify the model and reconnect.')
    choices=raw.get('choices')
    if not isinstance(choices,list) or len(choices)!=1 or not isinstance(choices[0],dict):raise ValueError('Expected one answer.')
    choice=choices[0]
    msg=choice.get('message',{})
    partial=allow_partial and choice.get('finish_reason')=='length'
    if (not isinstance(msg,dict) or (not partial and choice.get('finish_reason')!='stop')
        or msg.get('tool_calls') or msg.get('function_call') or msg.get('role','assistant')!='assistant'):
        raise ValueError('Incomplete answer. Check reply limit and server tool settings.')
    text=msg.get('content')
    if not isinstance(text,str) or len(text)>500000 or '\x00' in text:raise ValueError('Expected a text answer.')
    answer=visible(text,True)
    if not answer:raise ValueError('Empty answer. Check reasoning settings.')
    usage=raw.get('usage')
    tokens=usage.get('completion_tokens') if isinstance(usage,dict) else None
    return dict(text=answer,tokens=tokens if type(tokens)==int and 0<tokens<=1000000 else None,model=model,partial=partial)

def collect(response,model,emit):
    size=0
    raw=''
    last=0
    stats={}
    reason=None
    while True:
        line=response.readline(262145)
        size+=len(line)
        if len(line)>262144 or size>16000000:raise ValueError('Stream exceeds the size limit.')
        if not line:raise ValueError('Stream cut short. Retry with streaming off.')
        if not line.startswith(b'data:'):continue
        item=line[5:].strip()
        if item==b'[DONE]':break
        frame=json.loads(item)
        if not isinstance(frame,dict) or 'error' in frame or frame.get('model',model)!=model:raise ValueError('Stream failed or model changed.')
        for key in ('usage','timings'):
            if isinstance(frame.get(key),dict):stats[key]=frame[key]
        choices=frame.get('choices')
        if not choices:continue
        if (frame.get('model')!=model or not isinstance(choices,list) or len(choices)!=1 or reason
            or not isinstance(choices[0],dict) or choices[0].get('index',0)!=0):
            raise ValueError('Unexpected stream identity or extra answer.')
        choice=choices[0]
        delta=choice.get('delta') or {}
        if (not isinstance(delta,dict) or delta.get('role','assistant')!='assistant'
            or delta.get('tool_calls') or delta.get('function_call')):raise ValueError('Only text responses are supported.')
        piece=delta.get('content') or ''
        if not isinstance(piece,str):raise ValueError('Expected a text stream.')
        raw+=piece
        if len(raw)>100000:raise ValueError('Streamed answer too long.')
        reason=choice.get('finish_reason')
        if piece and time.monotonic()-last>.08:
            draft=visible(raw,False)
            if draft:emit(draft)
            last=time.monotonic()
    if not reason:raise ValueError('Stream interrupted. No completion marker.')
    return dict(model=model,choices=[dict(message={'content':raw},finish_reason=reason)],**stats)

def stream(response,model,emit):
    return parse(collect(response,model,emit),model)


class FirstText:
    """Observe only the parser's first nonblank visible draft. Retain no draft content."""
    def __init__(self,emit,clock=time.monotonic):
        self.start=clock()
        self.clock=clock
        self.emit=emit
        self.seconds=None

    def __call__(self,draft):
        if self.seconds is None and draft.strip():
            self.seconds=max(0.0,self.clock()-self.start)
        self.emit(draft)
