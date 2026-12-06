"""Render the matched-condition desktop power/PWM comparison from four GUI CSVs.

Requires reportlab, a Chinese TrueType font and the companion compare.py module.
python render_comparison.py BEFORE_GUI_DIR AFTER_GUI_DIR OUTPUT.pdf --analysis-dir DIR
"""
import argparse
import bisect
from pathlib import Path
import sys
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument('before', type=Path)
ap.add_argument('after', type=Path)
ap.add_argument('output', type=Path)
ap.add_argument('--analysis-dir', type=Path, default=Path(__file__).resolve().parent)
ap.add_argument('--font', type=Path, default=Path('/System/Library/Fonts/Supplemental/Arial Unicode.ttf'))
args = ap.parse_args()
sys.path.insert(0, str(args.analysis_dir))
from compare import read_gui, measure, at

def load_case(folder):
    power = read_gui(folder/'power-gui.csv','power')
    pwm = read_gui(folder/'pwm-gui.csv','pwm')
    assert power == pwm, 'Desktop exports differ across the two schematic pages'
    return power, measure(power)

before, before_m = load_case(args.before)
after, after_m = load_case(args.after)
pdfmetrics.registerFont(TTFont('Han', str(args.font)))
w,h = A4
c = canvas.Canvas(str(args.output), pagesize=A4, pageCompression=1)
c.setTitle('低电量双舵机同时启动：原版与 R49 修订版嘉立创桌面仿真波形对比')
c.setAuthor('赵栩晗')
c.setSubject('MB0.5 四翼仿生蝴蝶低电量仿真')
ink='#102D39'; muted='#4D6874'; grid='#D3DEE1'
old='#9F4A2D'; new='#00786A'; shade='#F7ECDD'; blue='#24669B'; pale='#EFF5F5'
def label(x,y,data,sz=10.5,color=ink,font='Han',align='left'):
    c.setFillColor(HexColor(color));c.setFont(font,sz)
    {'left':c.drawString,'right':c.drawRightString,'center':c.drawCentredString}[align](x,h-y,data)
def line(x1,y1,x2,y2,color=grid,width=.65,dash=None):
    c.saveState();c.setStrokeColor(HexColor(color));c.setLineWidth(width)
    if dash: c.setDash(dash)
    c.line(x1,h-y1,x2,h-y2);c.restoreState()
def rect(x,y,b,a,color):
    c.setFillColor(HexColor(color));c.rect(x,h-y-a,b,a,fill=1,stroke=0)
def heading(page,title,sub):
    rect(0,0,w,7,new)
    label(39,38,'四翼仿生蝴蝶  /  MB0.5',10,new)
    label(556,38,'嘉立创 EDA 专业版 4.1.126',10,muted,align='right')
    label(39,85,title,24)
    label(40,112,sub,10.5,muted)
    line(40,128,556,128)
    line(40,792,556,792)
    label(40,812,'赵栩晗   ·   2026-12-06',9,muted)
    label(556,812,f'{page} / 2',9,muted,'Helvetica',align='right')
def section(y,txt): label(40,y,txt,15,ink)
def draw_path(points,color,width=1.05,dash=None):
    if not points: return
    c.saveState();c.setStrokeColor(HexColor(color));c.setLineWidth(width)
    if dash:c.setDash(dash)
    path=c.beginPath();path.moveTo(points[0][0],h-points[0][1])
    for x,y in points[1:]: path.lineTo(x,h-y)
    c.drawPath(path);c.restoreState()

def trace(data,name,x0,y0,width,height,lo,hi,t0,t1,color):
    t=data['time'];values=data[name]
    vmin,vmax=t0/1000,t1/1000
    rows=range(max(0,bisect.bisect_right(t,vmin)-1),min(len(t),bisect.bisect_left(t,vmax)+1))
    ids=list(rows)
    # Preserve local extrema and edge order while keeping a compact vector path.
    chunk=max(1,len(ids)//int(width*1.8))
    selected=set()
    for i in range(0,len(ids),chunk):
        q=ids[i:i+chunk]
        selected.update((q[0],q[-1],min(q,key=values.__getitem__),max(q,key=values.__getitem__)))
    pts=[(x0+(1000*t[i]-t0)/(t1-t0)*width,y0+height-(values[i]-lo)/(hi-lo)*height) for i in sorted(selected)]
    c.saveState()
    clip=c.beginPath();clip.rect(x0,h-y0-height,width,height);c.clipPath(clip,stroke=0,fill=0)
    draw_path(pts,color,1.25);c.restoreState()

def small_plot(x,y,d,sig,low,high,yticks,col,ref=None):
    left=x+43;width=193;height=66
    tx=lambda ms:left+width*ms/48
    vy=lambda v:y+height-height*(v-low)/(high-low)
    rect(tx(22),y,tx(31.2)-tx(22),height,shade)
    for tick,s in yticks:
        yy=vy(tick);line(left,yy,left+width,yy);label(left-5,yy+3,s,8,muted,'Helvetica','right')
    for t in [0,12,24,36,48]:
        line(tx(t),y,tx(t),y+height,grid,.42)
        label(tx(t),y+height+13,str(t),8,muted,'Helvetica','center')
    if ref is not None:
        line(left,vy(ref),left+width,vy(ref),muted,.7,[3,2])
    trace(d,sig,left,y,width,height,low,high,0,48,col)

heading(1,'双舵机一起启动，供电与复位怎样变化','电池开路 6.60 V，共同供电路径 0.60 Ω。22 ms 起，每只舵机从 40 mA 升至 1 A。')
section(160,'同一工况下的最低电压')
rect(40,177,516,27,pale)
for x,s in [(49,'板上测点'),(252,'原版  /  R49 127 kΩ'),(414,'修订  /  R49 105 kΩ')]:label(x,195,s,10,ink)
for i,(name,part) in enumerate([('舵机插座电源 ACT_V','act_v'),('主控电源 TP3','rail3'),('复位脚 NRST','nrst')]):
    y=226+28*i
    label(49,y,name,11);label(260,y,f"{before_m['rails'][part]['event_min_V']:.5f} V",12,old,'Helvetica')
    label(424,y,f"{after_m['rails'][part]['event_min_V']:.5f} V",12,new,'Helvetica');line(40,y+10,556,y+10)
section(324,'舵机插座电源与欠压门限')
label(40,347,'两图采用同一纵轴。虚线为各自的典型下降门限，浅色区为同步加载区间。',10,muted)
for x,d,col,version,ref in [(40,before,old,'原版  /  5.405 V',.3945*(1+127/10)),(309,after,new,'修订  /  4.537 V',.3945*(1+105/10))]:
    label(x,372,version,10.5,col)
    small_plot(x,383,d,'act_v',4.3,6.5,[(4.5,'4.5 V'),(5.5,'5.5 V'),(6.5,'6.5 V')],col,ref)
label(546,479,'时间 / ms',8.5,muted,align='right')
section(517,'主控 3.3 V 电源')
label(40,540,'放大纵轴后可以看见约 1 mV 的变化。主控欠压复位判据取 2.88 V。',10,muted)
for x,d,col,version in [(40,before,old,'原版'),(309,after,new,'修订')]:
    label(x,565,version,10.5,col)
    small_plot(x,576,d,'rail3',3.29465,3.29595,[(3.2948,'3.2948 V'),(3.2953,'3.2953 V'),(3.2958,'3.2958 V')],col)
label(546,672,'时间 / ms',8.5,muted,align='right')
rect(40,696,516,68,pale)
for i,s in enumerate(['修订只改检测分压器上臂，R50 保持 10 kΩ。两版插座电源最低均约 4.817 V。',
                      '修订后舵机最低供电高于新的下降门限。主控电源高于 2.88 V，NRST 保持高电平。',
                      '48 ms 内模型未触发欠压复位。实物重启仍需示波器与主控复位记录确认。']):
    label(50,715+18*i,s,10,ink)
c.showPage()

heading(2,'左右插座的三帧控制脉冲','两版均从已解锁状态开始。测试指令在 1、21、41 ms 到来，完整观察窗为 48 ms。')
def lanes(y,span,ticks,short=False):
    t0,t1=span;left=143;right=551;wid=right-left;rh=23
    fx=lambda t:left+(t-t0)/(t1-t0)*wid
    if 22<=t1 and 31.2>=t0:
        lo=max(t0,22);hi=min(31.2,t1);rect(fx(lo),y,fx(hi)-fx(lo),rh*4,shade)
    for tick in ticks:line(fx(tick),y,fx(tick),y+rh*4,grid,.55)
    for i,(title,d,name,col) in enumerate([('原版  J7 左',before,'pwm_l',old),('修订  J7 左',after,'pwm_l',new),
                                            ('原版  J8 右',before,'pwm_r',old),('修订  J8 右',after,'pwm_r',new)]):
        yy=y+i*rh
        label(50,yy+15,title,9.5,col)
        line(left,yy+rh-3,right,yy+rh-3,grid,.48)
        trace(d,name,left,yy+1,wid,rh-4,-.2,4.9,t0,t1,col)
    for tick in ticks:label(fx(tick),y+rh*4+14,f'{tick:g}',8.5,muted,'Helvetica','center')
    label(right,y+rh*4+31,'时间 / ms',8.5,muted,align='right')

section(161,'48 ms 全程')
label(40,183,'每行显示嘉立创导出的一路插座电压波形，纵轴同为约 0 至 4.5 V。',10,muted)
lanes(199,(0,48),[0,10,20,30,40,48])
section(362,'放大第 2 帧')
label(40,385,'22 ms 开始同步加载。原版两路提前返回低电平，修订后各自保持到指令结束。',10,muted)
lanes(401,(20.90,22.68),[21,21.5,22,22.5])
section(558,'插座端脉宽  /  ms')
rect(40,573,516,24,pale)
for x,s in [(48,'插座和工程'),(250,'第 1 帧'),(359,'第 2 帧'),(462,'第 3 帧')]:label(x,590,s,10,ink)
for i,(title,measurements,side,col) in enumerate([('原版  J7 左',before_m,'left',old),('修订  J7 左',after_m,'left',new),('原版  J8 右',before_m,'right',old),('修订  J8 右',after_m,'right',new)]):
    y=616+i*25;label(48,y,title,10,col)
    for x,frame in zip([250,359,462],measurements['channels'][side]['frames']):
        label(x,y,f"{frame['width_us']/1000:.3f}" if frame['present'] else '无输出',11,col,'Helvetica' if frame['present'] else 'Han')
    line(40,y+8,556,y+8)
label(40,729,'以上升、下降穿越 1.65 V 的时间差计宽。修订后左右各 3/3 帧完整通过。',10,ink)
label(40,749,'对照只覆盖这次低电启动、电气模型与测试指令，机械带翼性能需实测。',10,muted)
c.save()
