"""Single-window controller interface. All SDL work stays on the main thread."""
import os,sys,queue,threading,subprocess as sp,functools,time,math,fcntl,traceback
from pathlib import Path
base=Path(__file__).resolve().parent
sys.path[:0]=[str(base),str(base/'runtime')]
os.environ['PYGAME_HIDE_SUPPORT_PROMPT']='1'
import app as core
import pygame as pg
from pygame._sdl2 import controller as pads

W,H=1280,800
WHITE='#F4FAFF'; MUTED='#ADC0D2'; BLUE='#70DEFF'; GREEN='#76E3B0'; LINE='#324860'; DARK='#081522'
items=[
('一键恢复','恢复 Decky','检查 Steam 菜单和后台服务。需要重启或修复时，会先请你确认。','检查并恢复','repair'),
('备份插件','创建本地备份','将插件、设置和数据保存到掌机，并校验备份文件。请先退出正在运行的游戏。','立即备份','save'),
('还原备份','从备份还原','按时间选择本机备份。还原前会保留原目录，最后一步需要确认。','选择备份','restore'),
('更新与安装','更新 Decky','可联网更新到官方稳定版，或使用工具箱内置的离线版本。','选择安装方式','install'),
('工具箱设置','设置与帮助','管理桌面登录检查，查看手柄操作和备份位置。','打开设置','settings')]
def setup():
    global screen,canvas,fontfile,clock
    pg.display.init();pg.font.init();pg.joystick.init();pads.init()
    pg.display.set_caption('Decky · Steam Deck 工具箱')
    mode=0 if os.getenv('SDL_VIDEODRIVER')=='dummy' else pg.FULLSCREEN
    screen=pg.display.set_mode((W,H),mode)
    canvas=pg.Surface((W,H));clock=pg.time.Clock()
    fontfile='/System/Library/Fonts/STHeiti Medium.ttc' if sys.platform=='darwin' else sp.check_output(['fc-match','-f','%{file}','sans:lang=zh-cn'],text=True).strip()
    pg.mouse.set_visible(False)
    pg.key.start_text_input()
@functools.lru_cache(None)
def font(size):
    return pg.font.Font(fontfile,size)
def text(s,x,y,size=27,color=WHITE,center=False,limit=1180):
    f=font(size);s=str(s)
    while len(s)>1 and f.size(s)[0]>limit:s=s[:-2]+'…'
    surf=f.render(s,True,color)
    canvas.blit(surf,surf.get_rect(**({'center':(x,y)} if center else {'midleft':(x,y)})))
def paragraph(s,x,y,width,size=26,maxlines=4):
    lines=[];line=''
    for ch in s:
        if ch=='\n' or font(size).size(line+ch)[0]>width:
            lines.append(line);line=''
        if ch!='\n':line+=ch
    lines.append(line)
    for i,line in enumerate(lines[:maxlines]):
        text(line+('…' if i==maxlines-1 and len(lines)>maxlines else ''),x,y+i*(size+12),size,MUTED,limit=width)
def box(rect,c,r=16,w=0):pg.draw.rect(canvas,c,rect,w,border_radius=r)
def circle(x,y,r,c,w=0):pg.draw.circle(canvas,c,(int(x),int(y)),int(r),w)
def stroke(a,b,c,w=3):pg.draw.line(canvas,c,a,b,w)
def icon(k,x,y,c):
    if k in (0,3):
        pg.draw.arc(canvas,c,(x-16,y-16,32,32),.1,5.1,3)
        pg.draw.polygon(canvas,c,[(x+8,y-4),(x+21,y-4),(x+15,y+5)])
        if k==0:stroke((x-6,y),(x+6,y),c);stroke((x,y-6),(x,y+6),c)
        else:stroke((x,y-7),(x,y+7),c);pg.draw.lines(canvas,c,False,[(x-6,y+1),(x,y+7),(x+6,y+1)],3)
    elif k==1:
        box((x-16,y-11,32,27),c,4,3);box((x-19,y-16,38,9),c,3,3);stroke((x-6,y),(x+6,y),c)
    elif k==2:
        circle(x,y,16,c,3);pg.draw.lines(canvas,c,False,[(x,y-10),(x,y),(x+8,y+4)],3)
    else:
        for i in range(3):
            cy=y-12+i*12;stroke((x-17,cy),(x+17,cy),c);circle(x+(-6,8,-2)[i],cy,5,c)
def keycap(x,y,key,label):
    circle(x,y,17,WHITE);text(key,x,y,22,DARK,True);text(label,x+29,y,23)
class Cancel(Exception):pass
class UI:
    def __init__(self):
        self.events=queue.Queue();self.controllers={};self.bind()
        self.index=0;self.page='home';self.sel=0;self.dialog='';self.buttons=[]
        self.answer=None;self.job=False;self.done=False;self.status=('…','检查中',MUTED,0)
        self.secret='';self.upper=False;self.symbol=False;self.started=0;self.offset=0
        self.lastdir=None;self.nextrepeat=0;self.lastclick=0
    def bind(self):
        self.controllers.clear()
        for i in range(pg.joystick.get_count()):
            try:
                if pads.is_controller(i):
                    ctl=pads.Controller(i);self.controllers[ctl.id]=ctl
                else:
                    joy=pg.joystick.Joystick(i);self.controllers[joy.get_instance_id()]=joy
            except pg.error:pass
    def refresh(self):
        def read():
            try:
                running=core.active()
                state=core.frontend() if running else 'off'
                name={'registered':'菜单已注册','missing':'菜单未加载','no_hook':'菜单异常','no_cef':'等待 Steam','no_tab':'等待界面','off':'服务未运行'}.get(state,'待确认')
                self.status=(core.version(),name,GREEN if state=='registered' else '#FFCA77',len(self.files()))
            except Exception:self.status=('—','暂时无法检查',MUTED,0)
        threading.Thread(target=read,daemon=True).start()
    def files(self):
        return sorted((p for p in core.BACK.glob('*.zip') if not p.is_symlink() and p.is_file()),key=lambda f:f.stat().st_mtime,reverse=True)
    def request(self,kind,message):
        response=queue.Queue(1);self.events.put((kind,message,response))
        return response.get()
    def root(self,*args,**kw):
        if not core.call('sudo','-n','-v'):
            for i in range(3):
                value=self.request('password','输入掌机管理密码' if i==0 else '密码未通过，请重试')
                if value is None:raise Cancel()
                try:
                    status=sp.run(['sudo','-S','-p','','-v'],input=(value+'\n').encode(),stderr=sp.DEVNULL).returncode
                finally:del value
                if status==0:break
            else:raise RuntimeError('未获管理员授权。请检查 deck 账户密码。')
        if sp.run(['sudo','-n','--',*args],**kw).returncode:
            raise RuntimeError('操作失败，请在桌面模式查看工具箱日志。')
    def run(self,title,fn):
        if self.job:return
        self.job=True;self.busy=title;self.started=time.monotonic();self.page='busy'
        def task():
            try:fn()
            except Cancel:pass
            except Exception as e:
                traceback.print_exc()
                self.request('info','未完成操作。'+str(e)[:190])
            finally:self.events.put(('done','',None))
        threading.Thread(target=task,daemon=True).start()
    def update(self):
        while not self.events.empty():
            kind,s,self.answer=self.events.get()
            self.page=kind;self.dialog=s;self.sel=0
            if kind=='done':
                self.job=False;self.page='home';self.refresh()
            if kind=='password':
                self.secret='';self.upper=self.symbol=False
    def respond(self,value):
        self.secret='';self.page='busy';q=self.answer;self.answer=None;q.put(value)
    def submenu(self,title,opts):
        self.head=title;self.opts=opts;self.sel=self.offset=0;self.page='list'
    def backup(self):
        path=core.backup(core.BACK)
        core.msg('备份已校验并保存。\n'+path.name+'\n大小 %.1f MB'%(path.stat().st_size/1048576))
    def choose(self,k):
        if k=='repair':self.run('正在检查 Decky',core.repair)
        elif k=='save':self.run('正在备份并校验',self.backup)
        elif k=='restore':
            files=self.files()
            opts=[(time.strftime('%Y-%m-%d   %H:%M:%S',time.localtime(f.stat().st_mtime))+'     %.1f MB'%(f.stat().st_size/1048576),f) for f in files]
            if opts:self.submenu('选择备份 · 最新在前',opts)
            else:self.note('暂无备份。请先在「备份插件」中创建本地备份。')
        elif isinstance(k,Path):self.run('正在还原备份',lambda:core.restore(k))
        elif k=='install':self.submenu('更新与安装',[('联网更新官方稳定版','online'),('离线安装 v4.0.0','offline')])
        elif k in ('online','offline'):self.run('正在安装 Decky',core.online if k=='online' else core.offline)
        elif k=='settings':self.submenu('工具箱设置',[('桌面登录检查    '+('已开启' if core.A.exists() else '已关闭'),'toggle'),('备份位置与操作说明','help')])
        elif k=='toggle':self.run('正在更改设置',core.toggle)
        elif k=='help':self.note('方向键或左摇杆选择，A 确认，B 返回。\n管理密码可用屏幕键盘输入，不会保存。\n备份保存在 /home/deck/DeckyBackups。\n另存至 NAS、导入其他 ZIP 请用桌面版。')
    def note(self,s):self.page='note';self.dialog=s;self.sel=0
    def keys(self):
        rows=['1234567890','qwertyuiop','asdfghjkl-','zxcvbnm,./'] if not self.symbol else ['!@#$%^&*()',"""_+=[]{};:'""",'<>?~|\\`"-.','1234567890']
        return list(''.join(rows).upper() if self.upper else ''.join(rows))+['大小写','字母' if self.symbol else '符号','空格','删除','确认']
    def move(self,d):
        n=-1 if d in ('up','left') else 1
        if self.page=='home':self.index=(self.index+n)%len(items)
        elif self.page=='list':
            self.sel=(self.sel+n)%len(self.opts);self.offset=max(0,min(self.sel,max(self.sel-4,self.offset)))
        elif self.page=='confirm':self.sel=1-self.sel
        elif self.page=='password':
            row=min(self.sel//10,4);col=self.sel%10
            if d in ('left','right'):self.sel=row*10+(col+n)%(5 if row==4 else 10)
            else:
                if row==4:col*=2
                row=(row+n)%5;self.sel=row*10+(col//2 if row==4 else col)
    def action(self,a):
        if a in ('up','down','left','right'):return self.move(a)
        if self.page=='busy':return
        if self.page=='home':
            if a=='a':self.choose(items[self.index][4])
            elif a=='b':self.done=True
            elif a=='x':self.refresh()
        elif self.page=='list':
            if a=='a':self.choose(self.opts[self.sel][1])
            elif a=='b':self.page='home'
        elif self.page=='note':
            if a in ('a','b'):self.page='home'
        elif self.page=='info':
            if a in ('a','b'):self.respond(None)
        elif self.page=='confirm':
            if a in ('a','b'):self.respond(a=='a' and self.sel==1)
        elif self.page=='password':
            if a=='b':return self.respond(None)
            k={'x':'删除','y':'大小写','start':'确认'}.get(a)
            if a=='a':k=self.keys()[self.sel]
            if k=='确认' and self.secret:self.respond(self.secret)
            elif k=='删除':self.secret=self.secret[:-1]
            elif k=='大小写':self.upper=not self.upper
            elif k in ('字母','符号'):self.symbol=not self.symbol
            elif k and k!='确认' and len(self.secret)<128:self.secret+=(' ' if k=='空格' else k)
    def button(self,r,label,idx,selected,sz=27):
        box(r,BLUE if selected else '#243B52',13)
        if selected:box(r,WHITE,13,2)
        text(label,r[0]+r[2]//2,r[1]+r[3]//2,sz,DARK if selected else WHITE,True,r[2]-16)
        self.buttons.append((pg.Rect(r),idx))
    def paint(self):
        self.buttons=[];canvas.fill(DARK)
        box((0,0,W,102),'#0E1F30',0);stroke((0,101),(W,101),LINE,1)
        circle(65,50,26,BLUE);circle(65,50,18,DARK);circle(65,50,10,BLUE)
        box((65,22,30,57),'#0E1F30',0);circle(65,50,10,BLUE)
        text('Steam Deck 工具箱',108,51,33);text('2.0',429,54,21,MUTED)
        ver,state,c,count=self.status
        circle(908,51,7,c);text(state,929,51,23,c);text('Decky  '+ver,1074,51,22,MUTED,limit=192)
        if self.page=='home':
            for i,item in enumerate(items):
                y=147+i*111;sel=i==self.index
                r=(48,y,365,94);box(r,'#19415B' if sel else '#102337',16)
                if sel:box(r,BLUE,16,3)
                icon(i,92,y+47,BLUE if sel else MUTED);text(item[0],135,y+48,30,WHITE if sel else MUTED)
                if sel:pg.draw.lines(canvas,BLUE,False,[(372,y+38),(382,y+47),(372,y+56)],3)
                self.buttons.append((pg.Rect(r),i))
            box((440,147,792,538),'#11283E',22);box((440,147,792,538),LINE,22,1)
            cur=items[self.index]
            for rad in (86,114,142):circle(1066,309,rad,'#183850',2)
            circle(1066,309,63,'#1D4963');circle(1066,309,63,BLUE,2);icon(self.index,1066,309,BLUE)
            text('DECKY   /   0'+str(self.index+1),490,211,21,BLUE)
            text(cur[1],488,282,46)
            paragraph(cur[2],490,356,435,27)
            stroke((490,510),(1180,510),LINE,1)
            self.button((490,555,326,80),cur[3],-1,True,29)
            text('本地备份   '+str(count)+' 份',919,596,23,MUTED)
        elif self.page=='list':
            text(self.head,115,163,36);text(f'{self.sel+1} / {len(self.opts)}',1050,163,24,BLUE)
            for j,(label,k) in enumerate(self.opts[self.offset:self.offset+5]):
                i=j+self.offset;self.button((110,214+j*92,1060,78),label,i,i==self.sel)
        elif self.page=='password':
            text(self.dialog,85,154,31)
            text('仅用于本次授权',955,154,22,MUTED)
            box((85,199,1110,74),'#152F45')
            text('● '*min(24,len(self.secret)) if self.secret else 'deck 账户密码',114,237,26,WHITE if self.secret else MUTED)
            for i,key in enumerate(self.keys()):
                step=112 if i<40 else 224
                self.button((85+(i%10)*step,304+i//10*78,step-10,68),key,i,i==self.sel,28)
        else:
            box((124,186,1032,448),'#122B42',24);box((124,186,1032,448),LINE,24,1)
            if self.page=='busy':
                for j in range(10):
                    t=time.monotonic()*4+j*.628;circle(640+44*math.cos(t),317+44*math.sin(t),7,(40+7*j,86+14*j,110+15*j))
                text(self.busy,640,437,36,WHITE,True)
                text('请保持掌机唤醒    '+str(int(time.monotonic()-self.started))+' 秒',640,507,24,MUTED,True)
            else:
                confirm=self.page=='confirm'
                text('确认操作' if confirm else items[self.index][0],188,252,34,BLUE)
                paragraph(self.dialog,188,323,900,26,5)
                if confirm:
                    self.button((188,520,425,73),'取消',0,self.sel==0)
                    self.button((661,520,425,73),'继续',1,self.sel==1)
                else:self.button((188,520,898,73),'返回工具箱',0,True)
        box((0,724,1280,76),'#0E1F30',0);stroke((0,724),(1280,724),LINE,1)
        if self.page=='busy':text('正在执行任务，请勿退出',54,762,23,MUTED)
        else:
            text('方向键 / 左摇杆   移动',55,762,23,MUTED)
            if self.page=='home':keycap(770,762,'X','刷新')
            if self.page=='password':
                keycap(416,762,'Y','大小写');keycap(602,762,'X','删除');text('菜单键   提交',748,762,22)
            keycap(949,762,'B','退出' if self.page=='home' else '返回')
            keycap(1111,762,'A','选择' if self.page=='password' else '确定')
        if screen.get_size()==(W,H):screen.blit(canvas,(0,0))
        else:pg.transform.smoothscale(canvas,screen.get_size(),screen)
        pg.display.flip()
    def touch(self,pos):
        if time.monotonic()-self.lastclick<.16:return
        for r,idx in self.buttons:
            if r.collidepoint(pos):
                self.lastclick=time.monotonic()
                if self.page=='home' and idx>=0:self.index=idx;return
                self.sel=idx;self.action('a');return
        if pos[1]>724:
            if 900<=pos[0]<1070:self.action('b')
            elif pos[0]>=1070:self.action('a')
            elif 735<=pos[0]<885:self.action('start' if self.page=='password' else 'x')
            elif 565<=pos[0]<730:self.action('x')
            elif 380<=pos[0]<560:self.action('y')
    def event(self,e):
        if e.type==pg.QUIT:
            if not self.job:self.done=True
            elif self.page=='password':self.respond(None)
            elif self.page=='confirm':self.respond(False)
        elif e.type in (pg.JOYDEVICEADDED,pg.JOYDEVICEREMOVED):self.bind()
        elif e.type==pg.KEYDOWN:
            mapping={pg.K_UP:'up',pg.K_DOWN:'down',pg.K_LEFT:'left',pg.K_RIGHT:'right',pg.K_ESCAPE:'b',pg.K_BACKSPACE:'x',pg.K_RETURN:'start' if self.page=='password' else 'a',pg.K_KP_ENTER:'start' if self.page=='password' else 'a'}
            if self.page!='password':mapping.update({pg.K_SPACE:'a',pg.K_x:'x',pg.K_BACKSPACE:'b'})
            if e.key in mapping:self.action(mapping[e.key])
        elif e.type==pg.TEXTINPUT and self.page=='password':
            self.secret=(self.secret+''.join(ch for ch in e.text if ch.isprintable()))[:128]
        elif e.type==pg.MOUSEBUTTONUP and e.button==1 and not getattr(e,'touch',False):
            self.touch((e.pos[0]*W/screen.get_width(),e.pos[1]*H/screen.get_height()))
        elif e.type==pg.FINGERUP:self.touch((e.x*W,e.y*H))
        elif e.type==pg.CONTROLLERBUTTONDOWN:
            k={0:'a',1:'b',2:'x',3:'y',6:'start',11:'up',12:'down',13:'left',14:'right'}.get(e.button)
            if k:self.action(k)
        elif e.type==pg.JOYBUTTONDOWN and isinstance(self.controllers.get(e.instance_id),pg.joystick.JoystickType):
            k={0:'a',1:'b',2:'x',3:'y',7:'start'}.get(e.button)
            if k:self.action(k)
    def stick(self):
        d=None
        for joy in self.controllers.values():
            try:
                if isinstance(joy,pads.Controller):
                    x,y=joy.get_axis(0)/32768,joy.get_axis(1)/32768
                else:
                    x,y=joy.get_hat(0) if joy.get_numhats() else (0,0)
                    y=-y
                    if not x and not y and joy.get_numaxes()>=2:x,y=joy.get_axis(0),joy.get_axis(1)
                if max(abs(x),abs(y))>.63:
                    d=('right' if x>0 else 'left') if abs(x)>abs(y) else ('down' if y>0 else 'up')
                    break
            except pg.error:continue
        now=time.monotonic()
        if d and (self.lastdir!=d or now>=self.nextrepeat):
            self.move(d);self.nextrepeat=now+(.36 if self.lastdir!=d else .14)
        self.lastdir=d
    def loop(self,repair):
        core.root=self.root
        core.msg=lambda t:self.request('info',str(t))
        core.yes=lambda t:self.request('confirm',str(t))
        self.refresh()
        if repair:self.choose('repair')
        while not self.done:
            self.update()
            for e in pg.event.get():self.event(e)
            self.stick();self.paint();clock.tick(30)
if __name__=='__main__':
    os.umask(0o077)
    core.BACK.mkdir(exist_ok=True)
    with (base/'lock').open('a') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:sys.exit(0)
        setup()
        try:UI().loop(sys.argv[1:2]==['repair'])
        finally:pg.quit()
