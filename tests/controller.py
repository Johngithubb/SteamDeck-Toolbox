import sys,os,queue,tempfile,time
from pathlib import Path
sys.path.insert(0,sys.argv[1])
os.environ.update(SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy')
import game as g
g.setup()
p=g.pg
u=g.UI()
u.status=('v4.0.0','菜单已注册',g.GREEN,2)
def key(b):u.event(p.event.Event(p.CONTROLLERBUTTONDOWN,button=b))
u.paint()
key(12);assert u.index==1
key(11);assert u.index==0
key(11);assert u.index==4
key(0);assert u.page=='list'
key(1);assert u.page=='home'
key(11);key(0);assert u.page=='list' and len(u.opts)==2
key(1)
u.paint();u.touch((137,181));assert u.index==0
for k in ['info','confirm','password']:
    reply=queue.Queue(1)
    u.events.put((k,'测试',reply));u.update();u.paint()
    if k=='password':
        assert len(u.keys())==45
        key(0);assert u.secret=='1';key(2);assert not u.secret
        key(11);assert u.sel==40;key(14);key(0);assert u.symbol and len(u.keys())==45
        key(12);key(0);assert u.secret=='#'
        key(6);assert reply.get_nowait()=='#' and u.secret==''
    elif k=='confirm':
        key(0);assert reply.get_nowait() is False
    else:key(1);assert reply.get_nowait() is None
u.page='home'
u.submenu('备份',[(str(i),i) for i in range(10)])
for _ in range(7):key(12)
assert u.sel==7 and u.offset==3
u.paint();key(1)
class TestStick:
    def get_numhats(self):return 0
    def get_numaxes(self):return 2
    def get_axis(self,i):return 1 if i else 0
u.controllers={42:TestStick()}
u.index=0;u.stick();assert u.index==1
u.stick();assert u.index==1
u.controllers={}
with tempfile.TemporaryDirectory() as t:
    g.core.D=Path(t)/'test';g.core.BACK=Path(t)/'backup'
    (g.core.D/'plugins').mkdir(parents=True)
    (g.core.D/'plugins/test.txt').write_text('test')
    g.core.msg=lambda s:u.request('info',s)
    g.core.active=lambda:False
    u.refresh=lambda:None
    key(0)
    for i in range(200):
        u.update()
        if u.page=='info':break
        time.sleep(.01)
    assert u.page=='info' and len(u.files())==1,(u.page,u.dialog)
    key(0);time.sleep(.05);u.update();assert u.page=='home'
    key(12);key(0);assert u.page=='list' and len(u.opts)==1
    key(1);key(1);assert u.done
print('PASS: pad A/B/dpad, stick, touch, safe cancel, masked keyboard, list scroll, backup, return, exit')
