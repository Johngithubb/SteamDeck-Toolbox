import os, sys, time, hashlib, shutil, stat, zipfile, tempfile, subprocess as sp, fcntl
from pathlib import Path
from datetime import datetime
B=Path(__file__).resolve().parent
H=Path.home()
D=H/'homebrew'
S=D/'services'
U='plugin_loader.service'
A=H/'.config/autostart/deck-toolbox.desktop'
BACK=H/'DeckyBackups'
BIN='e8f10df8b2f7e213c70edf64567575bcffffe361518b03b5b023f1e9688560b5'
UNIT='64d6aa626aa45e1659e3137aa3afd72edd840094199d62bb6ff2e73c5ce738b1'
CLI='14b06cdcf23b4bc95a3004da474e0b82dbb043524e9a9bf80b7b251c84696500'
GROUPS=('plugins','settings','data')
def ui(*args):
    p=sp.run(['zenity','--title=Steam Deck 工具箱','--width=640',*args],stdout=sp.PIPE,text=True)
    return p.stdout.strip() if p.returncode==0 else None
def msg(t): ui('--info','--no-markup','--text',str(t))
def yes(t): return ui('--question','--no-markup','--text',t,'--ok-label=继续','--cancel-label=取消') is not None
def call(*args): return sp.run(args,stdout=sp.DEVNULL).returncode==0
def root(*args,**kw):
    try: sp.run(['sudo','-A','--',*args],check=True,**kw)
    except sp.CalledProcessError as exc: raise RuntimeError('管理授权被取消或操作失败，请查看日志。') from None
def checked(p,digest):
    data=p.read_bytes()
    if hashlib.sha256(data).hexdigest()!=digest: raise ValueError('校验失败，已停止 '+p.name)
    return data
def active(): return call('systemctl','is-active','--quiet',U)
def healthy():
    time.sleep(4)
    if not active() or not call('systemctl','is-enabled','--quiet',U): return False
    time.sleep(3)
    return active()
def stamp(): return datetime.now().strftime('%Y%m%d-%H%M%S-%f')
def backup(folder):
    folder.mkdir(parents=True,exist_ok=True)
    dest=folder/('Decky-'+stamp()+'.zip')
    tmp=dest.with_suffix('.part')
    try:
        with zipfile.ZipFile(tmp,'x',zipfile.ZIP_DEFLATED) as z:
            for group in GROUPS:
                base=D/group
                if base.is_symlink(): raise ValueError('无法备份软链接 '+str(base))
                if not base.exists(): continue
                if not base.is_dir(): raise ValueError(str(base))
                def walk(p):
                    if p.is_symlink() or not (p.is_file() or p.is_dir()):
                        raise ValueError('不支持软链接或特殊文件 '+str(p))
                    z.write(p,str(p.relative_to(D)))
                    if p.is_dir():
                        for child in p.iterdir(): walk(child)
                walk(base)
            if not z.namelist(): raise ValueError('没有找到插件、设置或数据目录。')
        with zipfile.ZipFile(tmp) as z:
            if z.testzip(): raise ValueError('文件校验失败')
        tmp.replace(dest)
        return dest
    finally: tmp.unlink(missing_ok=True)
def unpack(src,out):
    with zipfile.ZipFile(src) as z:
        if sum(i.file_size for i in z.infolist())>shutil.disk_usage(out).free-128*1024**2:
            raise ValueError('可用空间不足')
        for i in z.infolist():
            p=Path(i.filename)
            mode=i.external_attr>>16
            if not p.parts or p.parts[0] not in GROUPS or '..' in p.parts or stat.S_IFMT(mode) not in (0,stat.S_IFREG,stat.S_IFDIR) or (len(p.parts)==1 and not i.is_dir()):
                raise ValueError('无效备份路径 '+str(p))
            dst=out/p
            if i.is_dir(): dst.mkdir(parents=True,exist_ok=True)
            else:
                dst.parent.mkdir(parents=True,exist_ok=True)
                with z.open(i) as f, dst.open('xb') as w: shutil.copyfileobj(f,w)
                dst.chmod(0o700 if mode&0o111 else 0o600)
        if not any(out.iterdir()): raise ValueError('空备份')
def restore(src):
    if not yes('只恢复自己可信的备份，插件可能以管理员权限运行。将替换包中包含的目录，原目录会保留在 homebrew 下面。'): return
    D.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=D) as tmp:
        stage=Path(tmp)
        unpack(src,stage)
        old=D/('before-'+stamp())
        old.mkdir()
        running=active()
        if running: root('systemctl','stop',U)
        changed=[]
        try:
            for p in list(stage.iterdir()):
                dst=D/p.name
                if dst.is_symlink(): raise ValueError(str(dst))
                if dst.exists(): dst.rename(old/p.name)
                changed.append(dst)
                p.rename(dst)
            if running:
                root('systemctl','start',U)
                if not healthy_active(): raise RuntimeError('服务未启动，正在回退')
        except Exception:
            if running: root('systemctl','stop',U)
            for dst in reversed(changed):
                if dst.exists(): dst.rename(stage/dst.name)
                prev=old/dst.name
                if prev.exists(): prev.rename(dst)
            if running: root('systemctl','start',U)
            raise
    msg('已恢复。原目录保存在 '+str(old))
def healthy_active():
    time.sleep(4)
    return active()
import socket,base64,struct,json,http.client,os,re
from urllib.parse import urlsplit

def frontend():
    c=http.client.HTTPConnection('127.0.0.1',8080,timeout=2)
    try:
        c.request('GET','/json')
        tabs=json.loads(c.getresponse().read(2000000))
    except Exception: return 'no_cef'
    finally: c.close()
    for t in tabs:
        if not t.get('url','').startswith(('https://steamloopback.host/routes/','https://steamloopback.host/index.html')) or t.get('title') not in ('Steam','SharedJSContext','Steam Shared Context presented by Valve™','SP'): continue
        path=urlsplit(t.get('webSocketDebuggerUrl','')).path
        if not re.fullmatch(r'/devtools/page/[A-Za-z0-9-]+',path):continue
        try:
            with socket.create_connection(('127.0.0.1',8080),timeout=2) as s:
                key=base64.b64encode(os.urandom(16)).decode()
                s.sendall((f'GET {path} HTTP/1.1\r\nHost: 127.0.0.1:8080\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n').encode())
                with s.makefile('rb') as r:
                    if b' 101 ' not in r.readline(1024):return 'unknown'
                    for _ in range(32):
                        if r.readline(2048)==b'\r\n':break
                    expression="(()=>{const d=window.DeckyPluginLoader;const h=d?.tabsHook;return !d?'missing':!h?'no_hook':h.qamBrowserViewPatch && h.qamState?._tabs?.length?'registered':'loader_only'})()"
                    msg=json.dumps(dict(id=1,method='Runtime.evaluate',params=dict(expression=expression,returnByValue=True,throwOnSideEffect=True))).encode()
                    mask=os.urandom(4)
                    s.sendall(b'\x81\xfe'+struct.pack('!H',len(msg))+mask+bytes(b^mask[i%4] for i,b in enumerate(msg)))
                    for _ in range(8):
                        head=r.read(2)
                        n=head[1]&127
                        if n==126:n=int.from_bytes(r.read(2),'big')
                        if n>=65536 or n==127:return 'unknown'
                        rep=json.loads(r.read(n))
                        if rep.get('id')==1:
                            value=rep['result']['result'].get('value')
                            return value if value in ('missing','no_hook','registered','loader_only') else 'unknown'
        except Exception:return 'unknown'
    return 'no_tab'

INSTALLER='#!/bin/bash\nset -euo pipefail\numask 077\nexport PATH=/usr/bin:/bin\ns=/home/deck/homebrew/services\nkit=/home/deck/.local/share/deck-toolbox\nservice=/etc/systemd/system/plugin_loader.service\nunit=plugin_loader.service\n[[ $EUID = 0 && ! -L /home/deck/homebrew && ! -L $s && ! -L $service ]]\n[[ -d $s ]] || install -d -o deck -g deck -m 755 "$s"\ninstall -d -m 700 /var/lib/deck-toolbox\nbak=$(mktemp -d /var/lib/deck-toolbox/before-XXXXXXXX)\ncd "$bak"\ncp "$kit/PluginLoader" new-loader\ncp "$kit/plugin_loader.service" template\necho \'e8f10df8b2f7e213c70edf64567575bcffffe361518b03b5b023f1e9688560b5  new-loader\n64d6aa626aa45e1659e3137aa3afd72edd840094199d62bb6ff2e73c5ce738b1  template\' | sha256sum -c -\nsed \'s|${HOMEBREW_FOLDER}|/home/deck/homebrew|g\' template > new-unit\nprintf \'v4.0.0\\n\' > new-version\nfor f in PluginLoader .loader.version; do\n    [[ ! -L "$s/$f" ]]\n    if [[ -f "$s/$f" ]]; then cp "$s/$f" "$f"; fi\ndone\nif [[ -f $service ]]; then cp "$service" old-unit; fi\necho "backup=$bak"\nrollback(){\n    trap - ERR\n    set +e\n    systemctl stop "$unit"\n    if [[ -f PluginLoader ]]; then install -m 755 PluginLoader "$s/PluginLoader"; else unlink "$s/PluginLoader"; fi\n    if [[ -f .loader.version ]]; then install -m 644 .loader.version "$s/.loader.version"; else unlink "$s/.loader.version"; fi\n    if [[ -f old-unit ]]; then install -m 644 old-unit "$service"; else unlink "$service"; fi\n    systemctl daemon-reload\n    if [[ -f old-unit ]]; then systemctl start "$unit"; fi\n    echo \'Upgrade failed; attempted rollback.\' >&2\n    exit 1\n}\nif systemctl is-active --quiet "$unit"; then systemctl stop "$unit"; fi\ntrap rollback ERR\ninstall -m 755 new-loader "$s/PluginLoader"\ninstall -m 644 new-version "$s/.loader.version"\nif [[ ! -f $service ]]; then install -m 644 new-unit "$service"; fi\nsystemctl daemon-reload\nsystemctl enable "$unit"\nsystemctl restart "$unit"\nsleep 5\nsystemctl is-active --quiet "$unit"\ntrap - ERR\nunlink new-loader\necho \'Decky v4.0.0 service running\'\n'
def version():
    try: return (S/'.loader.version').read_text().strip()
    except OSError: return '未知'
def report(state):
    print(datetime.now().isoformat(),version(),state,file=sys.stderr,flush=True)
    return state
def confirm_frontend():
    state='unknown'
    for _ in range(12):
        time.sleep(2)
        state=frontend()
        if state=='registered' and active(): break
        if state in ('no_cef','no_tab') and _>=4: break
    report(state)
    if state=='registered' and active():
        return msg('已检测到 Steam 中注册的 Decky 菜单（'+version()+'）。请在游戏模式按 … 确认插头。')
    if state in ('no_cef','no_tab'):
        return msg('尚未连接到 Steam 界面。请先保存游戏进度，完全重启 Steam，回到游戏模式检查。')
    if state in ('missing','no_hook') and yes('后台服务已启动，但 Steam 没有加载 Decky 菜单。要检查并安装官方最新稳定版吗？需要联网。'):
        return online(False)
    msg('尚未确认菜单恢复。请重启 Steam 并检查 … 菜单。若仍缺失，查看工具箱日志或检查版本兼容性。')
def ensure_marker():
    steam=H/'.steam/steam'
    mark=steam/'.cef-enable-remote-debugging'
    if steam.is_dir() and not mark.exists():
        mark.touch()
        return True
    return False
def repair():
    if not (S/'PluginLoader').is_file() or not Path('/etc/systemd/system',U).is_file():
        return offline()
    state=report(frontend())
    if state=='registered' and active() and call('systemctl','is-enabled','--quiet',U):
        if not yes('已检测到 Decky 的菜单注册。若 … 中仍没有插头，是否重新启动加载器？'): return
    elif re.fullmatch(r'v?3[.]\d+[.]\d+',version()) and state in ('missing','no_hook','loader_only'):
        if yes('检测到旧版 '+version()+'，Steam 未确认菜单注册。建议安装已校验的官方 v4.0.0。取消将停止操作。'):
            return offline(True)
        return
    elif not yes('将重新启动 Decky 加载器，必要时恢复启动标记。继续吗？'):
        return
    added=ensure_marker()
    root('/bin/bash','-ec','systemctl daemon-reload && systemctl enable plugin_loader.service && systemctl restart plugin_loader.service')
    if not healthy(): return msg('Decky 服务无法稳定启动。请在工具箱选择离线安装，或查看日志。')
    if added: return msg('已恢复 Decky 所需的 Steam 启动标记。请保存进度后重启 Steam。')
    confirm_frontend()
def offline(confirmed=False):
    if not confirmed and not yes('安装官方 v4.0.0？将替换加载器并保留插件、配置和旧版文件。若当前版本更新，会降级。'): return
    checked(B/'PluginLoader',BIN)
    checked(B/U,UNIT)
    if D.is_symlink() or S.is_symlink(): raise ValueError('不支持链接安装路径')
    D.mkdir(exist_ok=True)
    added=ensure_marker()
    root('/bin/bash','-c',INSTALLER)
    if not healthy():return msg('未确认服务启动，请查看日志。')
    if added:return msg('请保存进度后重启 Steam，使新的启动标记生效。')
    confirm_frontend()
def online(offer=True):
    if not offer or yes('将运行官方安装器，联网覆盖安装最新稳定版，替换 services 目录。请先备份。'):
        script=checked(B/'install_release.sh',CLI).decode()
        root('timeout','300','bash','-c',script,'install_release.sh')
        if healthy(): confirm_frontend() if offer else msg('已执行更新。请重启 Steam 并检查 … 菜单。')
        else: msg('未确认服务启动。请查看日志。')
def toggle():
    if A.exists():
        A.unlink()
        msg('已关闭桌面登录检查。')
    else:
        A.parent.mkdir(parents=True,exist_ok=True)
        A.write_text('[Desktop Entry]\nName=Decky Check\nType=Application\nExec='+str(B/'start')+' check\n')
        msg('下次进入 KDE 桌面后自动检查。发现异常会询问是否修复。游戏模式可直接启动一键恢复。')
def choose():
    p=ui('--file-selection','--filename='+str(BACK)+'/','--file-filter=*.zip')
    if p: restore(Path(p))
def save():
    p=backup(BACK)
    if yes('已备份并校验：'+str(p)+'\n需要另存到已挂载的 NAS 或移动硬盘吗？'):
        folder=ui('--file-selection','--directory')
        if folder:
            dest=Path(folder)/p.name
            if dest.exists(): raise FileExistsError(str(dest))
            with dest.open('xb') as w,p.open('rb') as f: shutil.copyfileobj(f,w)
            with zipfile.ZipFile(dest) as z:
                if z.testzip(): raise ValueError('副本校验失败')
            msg('副本已保存到 '+str(dest))
def menu():
    jobs={'一键恢复 Decky':repair,'备份插件和设置':save,'从备份恢复':choose,'离线安装 v4.0.0':offline,'联网更新稳定版':online,('关闭' if A.exists() else '开启')+'桌面登录检查':toggle,'打开备份目录':lambda: call('xdg-open',str(BACK)),'查看使用说明':lambda:ui('--text-info','--height=480','--filename='+str(B/'README.txt'))}
    state='运行中' if active() else '未运行'
    pick=ui('--list','--height=530','--text=Decky 服务 · '+state,'--column=请选择操作','--ok-label=运行','--cancel-label=退出',*jobs)
    if pick in jobs: jobs[pick]()
def main(arg):
    os.umask(0o077)
    BACK.mkdir(exist_ok=True)
    if arg=='check': time.sleep(20)
    with (B/'lock').open('w') as lock:
        try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError: return msg('已有工具箱任务在运行。')
        if arg=='check':
            state=report(frontend())
            if (not active() or not (S/'PluginLoader').is_file() or not call('systemctl','is-enabled','--quiet',U) or state in ('missing','no_hook')) and yes('检测到 Decky 服务或菜单加载异常。现在恢复吗？'): repair()
        elif arg=='repair': repair()
        else: menu()
if __name__=='__main__':
    import traceback
    with (B/'last.log').open('a') as log:
        os.dup2(log.fileno(),2)
        print(datetime.now().isoformat(),sys.argv[1:2],file=sys.stderr,flush=True)
        try: main(sys.argv[1] if len(sys.argv)>1 else 'menu')
        except Exception as e:
            traceback.print_exc()
            msg('操作未完成。'+(str(e)[:180] if not isinstance(e,sp.CalledProcessError) else '命令失败或授权取消。')+'\n日志：'+str(B/'last.log'))
