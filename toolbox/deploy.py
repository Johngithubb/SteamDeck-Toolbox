"""Only update UI assets. Leave Decky, settings, desktop tools and backups alone."""
import hashlib,os,sys,tempfile,subprocess,zipfile,shutil
from pathlib import Path
base=Path.home()/'.local/share/deck-toolbox'
def deploy(src,base=base):
    base=base.resolve()
    if not all((base/n).is_file() for n in ['app.py','askpass','PluginLoader']):
        raise RuntimeError('未找到原工具箱，请用 2.0 完整版安装。')
    if sys.version_info[:2]!=(3,14):
        raise RuntimeError('系统 Python 版本已变化，未修改原工具箱。')
    os.umask(0o077)
    with tempfile.TemporaryDirectory(dir=base) as td:
        d=Path(td)
        for name in ('start','game.py','runtime.whl'):
            shutil.copyfile(src/name,d/name)
        wheel=d/'runtime.whl'
        if hashlib.sha256(wheel.read_bytes()).hexdigest()!='cede42ded455999e678ef7593e6baed6274d0010b66c64f40fd5c44db4951205':
            raise RuntimeError('界面组件校验失败。')
        with zipfile.ZipFile(wheel) as z:z.extractall(d/'runtime')
        shutil.copyfile(base/'app.py',d/'app.py')
        env=dict(os.environ,SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy')
        subprocess.run(['/usr/bin/python3','-I','-B','-c','import sys;sys.path.insert(0,sys.argv[1]);import game as g;g.setup();g.UI().paint();g.pg.quit()',str(d)],env=env,check=True,timeout=35)
        (d/'start').chmod(0o700)
        for item in ('menu','repair'):
            p=d/item
            p.write_text('#!/bin/bash\n[[ ${XDG_CURRENT_DESKTOP:-} == *KDE* ]] || export DECK_GAME_UI=1\nexec /home/deck/.local/share/deck-toolbox/start '+item+'\n')
            p.chmod(0o700)
        old=Path(tempfile.mkdtemp(prefix='before-ui-',dir=base))
        changed=[]
        try:
            for name in ['runtime','game.py','start','menu','repair']:
                p=base/name
                if p.exists():p.rename(old/name)
                changed.append(name)
                (d/name).rename(p)
        except Exception:
            for name in reversed(changed):
                p=base/name
                if p.exists():p.rename(d/name)
                if (old/name).exists():(old/name).rename(p)
            raise
        print('UI 2.0 installed')
if __name__=='__main__':deploy(Path(__file__).resolve().parent)
