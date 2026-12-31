"""Check a freshly extracted release without launching a server or opening the data store."""
import hashlib
from pathlib import Path, PurePosixPath
import re
import sys

def verify(folder):
    root=Path(folder).resolve()
    manifest=root/'SHA256SUMS.txt'
    if manifest.is_symlink() or not manifest.is_file():raise ValueError('Missing package inventory.')
    checked=set()
    for line in manifest.read_text(encoding='utf-8').splitlines():
        digest,gap,name=line.partition('  ')
        rel=PurePosixPath(name)
        if (not gap or not re.fullmatch('[0-9a-f]{64}',digest) or not name
            or rel.is_absolute() or '..' in rel.parts or '\\' in name or ':' in name
            or not rel.parts or rel.as_posix()!=name or name.casefold() in checked):
            raise ValueError('Invalid package inventory.')
        path=root.joinpath(*rel.parts)
        if path.resolve()!=path or path.is_symlink() or not path.is_file():
            raise ValueError('Missing or linked package file: '+name)
        with path.open('rb') as f:actual=hashlib.file_digest(f,'sha256').hexdigest()
        if actual!=digest:raise ValueError('Changed package file: '+name)
        checked.add(name.casefold())
    if 'check_package.py' not in checked or not {'integrated.py','hearth.py'} & checked:
        raise ValueError('Incomplete package inventory.')
    return len(checked)

def main():
    try:
        if sys.version_info<(3,11):raise ValueError('Use Python 3.11 or 3.12 with Tk.')
        import sqlite3,tkinter
        n=verify(Path(__file__).parent)
        print('OK. All',n,'listed files match the supplied inventory.')
        print('Python',sys.version.split()[0],'SQLite',sqlite3.sqlite_version,'Tcl',tkinter.Tcl().eval('info patchlevel'))
        print('No app, model or user database opened. This checks extraction, not publisher identity.')
    except (ImportError,OSError,ValueError,RuntimeError) as exc:
        print('Check failed.',exc)
        print('Keep your existing files. Extract the trusted ZIP into a new folder.')
        return 1
    return 0

if __name__=='__main__':sys.exit(main())

