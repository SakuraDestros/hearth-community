"""Local companion data. History, reference notes and approved facts have separate lifetimes."""
from contextlib import closing,contextmanager
from pathlib import Path
from datetime import datetime,timezone
import json
import os
import sqlite3
import tempfile

def now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')

def value(s,n):
    if not isinstance(s,str) or not s.strip() or len(s)>n or '\x00' in s:
        raise ValueError(f'Choose non-empty text of up to {n} characters.')
    return s.strip()

def identifier(i):
    if type(i)!=int or not 0<i<2**53:raise ValueError('Invalid selection.')
    return i

def workspace(d):
    key=d.get('space',0)
    return 0 if type(key)==int and key==0 else identifier(key)

class Records:
    def __init__(self,home):
        home=Path(home)
        home.mkdir(mode=0o700,parents=True,exist_ok=True)
        self.path=home/'community.sqlite3'
        with self.connection(write=True) as db:
            version=db.execute('PRAGMA user_version').fetchone()[0]
            if version not in (0,2):raise ValueError('This library needs a different version of Hearth.')
            db.execute('CREATE TABLE IF NOT EXISTS items (id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT, title TEXT, body TEXT,space INTEGER NOT NULL DEFAULT 0)')
            if 'space' not in {r[1] for r in db.execute('PRAGMA table_info(items)')}:
                db.execute('ALTER TABLE items ADD COLUMN space INTEGER NOT NULL DEFAULT 0')
            db.execute('CREATE TABLE IF NOT EXISTS companions (id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL UNIQUE COLLATE NOCASE,instructions TEXT NOT NULL,revision INTEGER NOT NULL DEFAULT 1)')
            db.execute('CREATE TABLE IF NOT EXISTS facts (id INTEGER PRIMARY KEY AUTOINCREMENT,space INTEGER NOT NULL REFERENCES companions(id) ON DELETE CASCADE,body TEXT NOT NULL,excerpt TEXT NOT NULL,approved TEXT NOT NULL, UNIQUE(space,body))')
            db.execute('CREATE TABLE IF NOT EXISTS versions (id INTEGER PRIMARY KEY AUTOINCREMENT, fact INTEGER NOT NULL REFERENCES facts(id) ON DELETE CASCADE,body TEXT NOT NULL,approved TEXT NOT NULL)')
            db.execute('PRAGMA user_version=2')

    @contextmanager
    def connection(self,write=False):
        with closing(sqlite3.connect(self.path,timeout=4)) as db,db:
            db.execute('PRAGMA foreign_keys=ON')
            db.execute('PRAGMA secure_delete=ON')
            db.execute('BEGIN IMMEDIATE' if write else 'BEGIN')
            yield db

    @staticmethod
    def check_space(db,key,revision=None):
        if key==0:return None
        row=db.execute('SELECT name,instructions,revision FROM companions WHERE id=?',(identifier(key),)).fetchone()
        if not row:raise ValueError('Companion unavailable. Reopen Hearth.')
        if revision is not None and identifier(revision)!=row[2]:
            raise ValueError('Companion changed. Reopen this workspace before continuing.')
        return row

    def catalog(self):
        with self.connection() as db:
            return [dict(id=k,name=n) for k,n in db.execute('SELECT id,name FROM companions ORDER BY name COLLATE NOCASE')]

    def state(self,key,revision=None):
        with self.connection() as db:
            row=self.check_space(db,key,revision)
            if not row:return dict(space=0,revision=0,name='',instructions='',facts=[])
            facts=[dict(id=i,text=t) for i,t in db.execute('SELECT id,body FROM facts WHERE space=? ORDER BY id',(key,))]
            return dict(space=key,revision=row[2],name=row[0],instructions=row[1],facts=facts)

    def companion(self,d):
        key=workspace(d)
        with self.connection(True) as db:
            if key:self.check_space(db,key,identifier(d['revision']))
            if d.get('delete') is True:
                identifier(key)
                if d.get('confirm')!=key:raise ValueError('Confirm deletion.')
                db.execute('DELETE FROM items WHERE space=?',(key,))
                db.execute('DELETE FROM companions WHERE id=?',(key,))
                return 0
            name=value(d['name'],60)
            instructions=value(d['instructions'],4000)
            if key:
                db.execute('UPDATE companions SET name=?,instructions=?,revision=revision+1 WHERE id=?',(name,instructions,key))
            else:
                key=db.execute('INSERT INTO companions(name,instructions) VALUES(?,?)',(name,instructions)).lastrowid
            return key

    def history_for(self,d):
        key=identifier(workspace(d))
        mid=identifier(d['id'])
        with self.connection() as db:
            row=db.execute('SELECT body,excerpt,approved FROM facts WHERE id=? AND space=?',(mid,key)).fetchone()
            if not row:raise ValueError('Memory unavailable.')
            changes=db.execute('SELECT body,approved FROM versions WHERE fact=? ORDER BY id DESC',(mid,)).fetchall()
            return dict(text=row[0],excerpt=row[1],approved=row[2],earlier=changes)

    def remember(self,d):
        key=identifier(workspace(d))
        if d.get('approved') is not True:raise ValueError('Approval required.')
        with self.connection(True) as db:
            self.check_space(db,key,identifier(d['revision']))
            if 'id' in d:
                mid=identifier(d['id'])
                row=db.execute('SELECT body,approved FROM facts WHERE id=? AND space=?',(mid,key)).fetchone()
                if not row:raise ValueError('Memory unavailable.')
                if d.get('delete') is True:
                    db.execute('DELETE FROM facts WHERE id=?',(mid,))
                else:
                    body=value(d['text'],800)
                    if body==row[0]:raise ValueError('No change.')
                    db.execute('INSERT INTO versions(fact,body,approved) VALUES(?,?,?)',(mid,*row))
                    db.execute('UPDATE facts SET body=?,approved=? WHERE id=?',(body,now(),mid))
            else:
                if db.execute('SELECT count(*) FROM facts WHERE space=?',(key,)).fetchone()[0]>=32:
                    raise ValueError('32 active memories. Review or remove an existing one.')
                db.execute('INSERT INTO facts(space,body,excerpt,approved) VALUES(?,?,?,?)',
                           (key,value(d['text'],800),value(d['excerpt'],2000),now()))
            db.execute('UPDATE companions SET revision=revision+1 WHERE id=?',(key,))

    def items(self,key=0):
        with self.connection() as db:
            self.check_space(db,key)
            return [dict(id=i,kind=k,title=t) for i,k,t in db.execute(
                'SELECT id,kind,title FROM items WHERE space=? ORDER BY id DESC',(key,))]

    def insert(self,d,data,title):
        key=workspace(d)
        with self.connection(True) as db:
            self.check_space(db,key,identifier(d['revision']) if key else None)
            db.execute('INSERT INTO items(kind,title,body,space) VALUES(?,?,?,?)',
                       (d['kind'],title,json.dumps(data),key))
        return self.items(key)

    def delete(self,d):
        key=workspace(d)
        with self.connection(True) as db:
            db.execute('DELETE FROM items WHERE id=? AND space=?',(identifier(d['id']),key))
        return self.items(key)

    def load(self,i,key=0):
        with self.connection() as db:
            row=db.execute('SELECT kind,body FROM items WHERE id=? AND space=?',(identifier(i),key)).fetchone()
            if not row:raise ValueError('Copy unavailable in this workspace.')
            return dict(kind=row[0],data=json.loads(row[1]))

def check_copies(db):
    """Inspect the staged library only. A deleted parent is a supported case."""
    for key,kind,raw,space in db.execute('SELECT id,kind,body,space FROM items ORDER BY id'):
        item=json.loads(raw)
        if kind in ('note','profile'):continue
        if kind!='chat' or type(item)!=dict:raise ValueError('Invalid saved item.')
        rows=item.get('history')
        if (type(rows)!=list or not rows or len(rows)>200 or len(rows)%2 or
                any(type(m)!=dict or m.get('role')!=('user','assistant')[i%2]
                    or type(m.get('content'))!=str or not m['content'].strip() for i,m in enumerate(rows))):
            raise ValueError('A saved conversation has incomplete exchanges.')
        if 'parent' not in item and 'kept' not in item:continue
        parent,kept=item.get('parent'),item.get('kept')
        if (type(parent)!=int or not 0<parent<key or type(kept)!=list or
            any(type(i)!=int or not 1<=i<=100 for i in kept) or
            sorted(set(kept))!=kept or len(kept)>=len(rows)//2):
            raise ValueError('Invalid branch references.')
        old=db.execute('SELECT space,kind,body FROM items WHERE id=?',(parent,)).fetchone()
        if not old:continue
        if old[:2]!=(space,'chat'):raise ValueError('Branch belongs to another workspace.')
        src=json.loads(old[2])['history']
        if rows[:2*len(kept)]!=[m for i in kept for m in src[i*2-2:i*2]]:
            raise ValueError('Copied exchanges differ from the original.')

def copy_library(source,dest,*,accept_legacy=False):
    """Snapshot a complete library to a fresh filename, or restore it before first launch."""
    source,dest=Path(source).absolute(),Path(dest).absolute()
    if not source.is_file() or source.is_symlink():raise ValueError('Choose a local library file.')
    if dest.exists() or dest.is_symlink():raise ValueError('Choose a new path. Files are never replaced.')
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as folder:
        out=Path(folder)/'community.sqlite3'
        legacy=False
        with closing(sqlite3.connect(source.as_uri()+'?mode=ro',uri=True)) as a, closing(sqlite3.connect(out)) as b:
            a.backup(b)
            if b.execute('PRAGMA integrity_check').fetchone()!=('ok',) or b.execute('PRAGMA foreign_key_check').fetchone():
                raise ValueError('Database integrity check failed.')
            tables={r[0] for r in b.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            version=b.execute('PRAGMA user_version').fetchone()[0]
            if b.execute("SELECT 1 FROM sqlite_master WHERE type IN ('trigger','view')").fetchone():
                raise ValueError('Choose an unmodified Community database.')
            if tables=={'items','sqlite_sequence'} and version==0 and accept_legacy:
                legacy=True
                if [row[1] for row in b.execute('PRAGMA table_info(items)')]!=['id','kind','title','body']:
                    raise ValueError('Unexpected legacy library format.')
                if any(Path(str(source)+ext).exists() for ext in ('-journal','-wal','-shm')):
                    raise ValueError('Close the previous app cleanly before importing.')
            elif tables!={'items','companions','facts','versions','sqlite_sequence'} or version!=2:
                raise ValueError('Choose a Community library or backup.')
        if legacy:Records(folder)  # Upgrade the staged copy only. All legacy items belong to Guest.
        with closing(sqlite3.connect(out)) as b:
            if b.execute('PRAGMA integrity_check').fetchone()!=('ok',) or b.execute('PRAGMA foreign_key_check').fetchone():
                raise ValueError('Database integrity check failed.')
            if b.execute('SELECT 1 FROM items WHERE space!=0 AND space NOT IN (SELECT id FROM companions)').fetchone():
                raise ValueError('A saved copy is missing its workspace.')
            check_copies(b)
            for table,fields in [('items','id,kind,title,body,space'),('companions','id,name,instructions,revision'),
                                 ('facts','id,space,body,excerpt,approved'),('versions','id,fact,body,approved')]:
                b.execute('SELECT '+fields+' FROM '+table+' LIMIT 0')
        # Both operations fail on collision. Windows rename also works on removable drives.
        if os.name=='nt':out.rename(dest)
        else:os.link(out,dest)
