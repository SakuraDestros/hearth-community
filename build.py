"""Build only explicitly listed Community sources from a fresh temporary directory."""
import os, shutil, subprocess, sys, tempfile, hashlib, time, venv
from pathlib import Path
BASE=Path(__file__).resolve().parent
INPUTS=('build.py','hearth.py','index.html','test_hearth.py','test_community.py','test_budget.py','branching.py','test_branch.py','review_tools.py','test_review.py','check_package.py','turn_budget.py',
        'records.py','completion.py','practice.py','README.txt','installer.iss','hearth.ico')

def stage(dest):
    for name in INPUTS:
        src=BASE/name
        if src.resolve()!=src or not src.is_file():
            raise ValueError('Missing or linked build input: '+name)
        shutil.copyfile(src,dest/name)

def main():
    if sys.platform!='win32': raise SystemExit('Build this on Windows.')
    if sys.version_info<(3,11): raise SystemExit('Use Python 3.11 or 3.12 on Windows.')
    with tempfile.TemporaryDirectory(prefix='hearth-community-') as folder:
        work=Path(folder)
        stage(work)
        def run(*cmd):
            subprocess.run(list(map(str,cmd)),cwd=work,check=True)
        run(sys.executable,'-B','-m','unittest','-v')
        env=work/'env'
        venv.EnvBuilder(with_pip=True).create(env)
        py=env/'Scripts'/'python.exe'
        run(py,'-I','-m','pip','install','--disable-pip-version-check','PyInstaller>=6.11,<7')
        run(py,'-I','-m','PyInstaller','--clean','--noconfirm','--onefile','--windowed',
            '--name','HearthCommunity','--icon','hearth.ico','--add-data','index.html;.',
            '--distpath','release','hearth.py')
        subprocess.run([str(work/'release'/'HearthCommunity.exe'),'--self-check'],cwd=work,
                       timeout=60,check=True)
        compiler=shutil.which('ISCC.exe')
        for var in ('ProgramFiles(x86)','ProgramFiles','LOCALAPPDATA'):
            base=os.environ.get(var)
            if not base: continue
            for sub in ('Inno Setup 6','Programs/Inno Setup 6'):
                f=Path(base)/sub/'ISCC.exe'
                if f.is_file(): compiler=str(f)
        output=BASE/'builds'/time.strftime('%Y%m%d-%H%M%S')
        output.mkdir(parents=True)
        def publish(name):
            src=work/'release'/name
            shutil.copyfile(src,output/name)
            with (output/'SHA256.txt').open('a',encoding='ascii') as f:
                f.write(hashlib.sha256(src.read_bytes()).hexdigest()+'  '+name+'\n')
            print('Built',output/name,flush=True)
        publish('HearthCommunity.exe')
        if compiler:
            run(compiler,'installer.iss')
            publish('HearthCommunity-Setup.exe')
        else:
            print('Portable EXE only. Install Inno Setup 6 and rebuild to also make Setup.')
        os.startfile(output)
if __name__=='__main__':main()
