"""Local inspection only. No rewriting, classification, or extra inference."""
import re
import unicodedata

def folded(s):
    return unicodedata.normalize('NFKC',s).casefold()

def markers(text):
    """Exact numbers and neighboring words. Skip fragmentary and very long tokens."""
    prior=''
    for match in re.finditer(r'\w+',folded(text)):
        word=match.group()
        if 2<=len(word)<=16 and any(c.isdecimal() for c in word):
            yield word
        if 4<=len(word)<=25 and word.isalpha():
            if prior:yield prior+' '+word
            prior=word
        else:
            prior=''

def repeats(rows,kept):
    """Match text from whole excluded exchanges, including any removed by budgeting.

    A match is only a prompt to inspect text. Report only strings that also
    appear in the outgoing history. Limit output even for long conversations.
    """
    retained=set(kept)
    if not retained or len(retained)==len(rows)//2:return []
    # Scan only the (bounded) outgoing history into the lookup table.
    include={}
    for i in kept:
        for m in rows[i*2-2:i*2]:
            for term in markers(m['content']):
                include.setdefault(term,(i,m['role']))
    found={}
    for pos,m in enumerate(rows):
        number=pos//2+1
        if number in retained:continue
        for term in markers(m['content']):
            if term in include and term not in found:
                i,role=include[term]
                found[term]=(i,role,number,term)
    return sorted(found.values(),key=lambda r:(not any(c.isdecimal() for c in r[3]),r[0],r[2]))[:6]

def warnings(rows,kept):
    result=[]
    for i,role,number,term in repeats(rows,kept):
        side='reply' if role=='assistant' else 'question'
        result.append(f'Check “{term}” in {side} {i}. It also appears in excluded exchange {number}.')
    return result

def find_text(messages,kept,query):
    """Find a literal substring in the exact planned messages, never in UI annotations."""
    term=folded(query.strip())
    if not term:return 'Enter a word, number or phrase to check.'
    labels=(['system'] if messages[0]['role']=='system' else [])
    for i in kept:labels.extend((f'question {i}',f'reply {i}'))
    labels.append('new message')
    hits=[name for name,m in zip(labels,messages,strict=True) if term in folded(m['content'])]
    if not hits:return 'No exact match in the outgoing messages. Check for paraphrases too.'
    return 'Found in '+', '.join(hits[:8])+(' and more' if len(hits)>8 else '')+'.'

def heading(key,parent,kept,total,dirty=False):
    """Scope-local, independent of prompt text, names or model-generated claims."""
    if not total:return 'New conversation'
    if parent:
        label=f'Branch #{key}' if key else 'Branch'
        label+=f' from #{parent}   ·   {len(kept)} copied   ·   {total-len(kept)} added here'
    else:
        label=f'Copy #{key}' if key else 'Conversation'
        label+=f'   ·   {total} exchange'+('s' if total!=1 else '')
    if dirty:label+='   ·   Unsaved changes'
    return label

def origin(parent,kept,index):
    if not parent:return f'Exchange {index}'
    if index<=len(kept):return f'Copied from #{parent} · exchange {kept[index-1]}'
    return 'First reply in this branch' if index==len(kept)+1 else 'Later in this branch'

def transcript(row):
    rows=row['history']
    n=len(rows)//2
    def block(i):
        label=origin(row['parent'],row['kept'],i)
        q,a=rows[2*i-2:2*i]
        return f'{label}\n\nYOU\n{q["content"]}\n\nREPLY\n{a["content"]}'
    out=f'LAST EXCHANGE   /   {n}\n'+block(n)
    if n>1:out+='\n\nEARLIER EXCHANGES\n\n'+'\n\n'.join(block(i) for i in range(1,n))
    return out

