"""Draw the component-facing side of the frozen bench PCB; no user interface needed."""
import hashlib
import html
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.insert(0, str(BASE / 'layout'))
from build_layout import parse, entries, get, name

source = BASE / 'layout-bench/placement.kicad_pcb'
audit = json.loads((BASE / 'layout-bench/native-audit.json').read_text())
assert hashlib.sha256(source.read_bytes()).hexdigest() == audit['board_sha256']
board = parse(source.read_text())
parts = {name(get(part, 'property')[2]):part for part in entries(board, 'footprint')}
assert len(parts) == 147
rect = get(board, 'gr_rect')
origin_x, origin_y = map(float, get(rect,'start')[1:])
end_x, end_y = map(float, get(rect,'end')[1:])
assert (end_x-origin_x,end_y-origin_y)==(70,56)
scale, left, top = 11.4, 47, 176
def xy(x,y):
    return left+(float(x)-origin_x)*scale, top+(float(y)-origin_y)*scale
def number(value):
    return format(value,'.2f')
elements = ['<svg xmlns="http://www.w3.org/2000/svg" width="1530" height="1115" viewBox="0 0 1530 1115" font-family="PingFang SC, Arial Unicode MS, sans-serif">']
def place(tag, attrs, body=''):
    raw=' '.join(f'{key.replace("_","-")}="{html.escape(str(val),quote=True)}"' for key,val in attrs.items())
    elements.append(f'<{tag} {raw}>{body}</{tag}>')
def box(x,y,w,h,fill,rx=0,**attrs):
    place('rect',dict(x=number(x),y=number(y),width=number(w),height=number(h),rx=rx,fill=fill,**attrs))
def label(x,y,s,size=19,color='#1C3441',bold=False,center=False):
    place('text',dict(x=number(x),y=number(y),fill=color,font_size=size,font_weight='bold' if bold else 'normal',text_anchor='middle' if center else 'start'),html.escape(s))
def line(x,y,ex,ey,color,width=1):
    place('line',dict(x1=number(x),y1=number(y),x2=number(ex),y2=number(ey),stroke=color,stroke_width=width,stroke_linecap='round'))
def dot(x,y,r,fill,stroke='none',sw=0):
    place('circle',dict(cx=number(x),cy=number(y),r=number(r),fill=fill,stroke=stroke,stroke_width=sw))

colors={'P':'#70D6C1','I':'#F3B278','C':'#93B9FC','S':'#D5AFF2'}
box(0,0,1530,1115,'#F4F6F4')
label(46,59,'蝴蝶主板：元件面导览',37,bold=True)
label(48,100,'MB0.5   /   70 × 56 mm 六层台架板   /   根据冻结 PCB 的设计坐标绘制   /   赵栩晗',20,'#48606B')
label(47,135,'01  |  从元件面向下看。将 Type-C 朝下，电池焊盘在左上角。',20,bold=True)
label(907,147,'02  |  板上的部件分别做什么？',21,bold=True)
box(left,top,70*scale,56*scale,'#192E3A',5,stroke='#365567',stroke_width=2)
for track in entries(board,'segment'):
    if name(get(track,'layer')[1])!='F.Cu':continue
    start=xy(*get(track,'start')[1:3]);end=xy(*get(track,'end')[1:3])
    line(*start,*end,'#426372',max(1,float(get(track,'width')[1])*scale*.7))
for via in entries(board,'via'):
    anchor=xy(*get(via,'at')[1:3]);dot(*anchor,1.9,'#8CA1A7')
pads_by_ref={}
for ref,part in parts.items():
    assert name(get(part,'layer')[1])=='F.Cu'
    part_at=get(part,'at')[1:]; assert len(part_at)==2 or float(part_at[2])==0
    px,py=map(float,part_at[:2]); part_pads={}
    for pad in entries(part,'pad'):
        pad_at=get(pad,'at')[1:]; dx,dy=map(float,pad_at[:2])
        sx,sy=xy(px+dx,py+dy)
        w,h=map(float,get(pad,'size')[1:])
        if len(pad_at)>2 and float(pad_at[2])%180==90:w,h=h,w
        w*=scale; h*=scale
        fill='#95AEB5' if name(pad[1]) else '#142932'
        if ref in ('J1','J3','J4','J7','J8','J11','JP2','J2'):fill='#E2BB87' if name(pad[1]) else '#152733'
        box(sx-w/2,sy-h/2,w,h,fill,min(w,h)/5)
        if name(pad[1]) and entries(pad,'net'):part_pads[name(pad[1])]=(px+dx-origin_x,py+dy-origin_y,name(get(pad,'net')[1]))
    pads_by_ref[ref]=part_pads

def tag(ref,typ,tx,ty,title):
    part=parts[ref]; ax,ay=xy(*get(part,'at')[1:3]);color=colors[typ]
    width=sum(10 if ord(char)<128 else 17 for char in title)+18
    endx=max(tx,min(ax,tx+width));endy=max(ty-22,min(ay,ty+6))
    line(ax,ay,endx,endy,color,1.8);dot(ax,ay,2.8,'#EFF8F7',color,1)
    box(tx,ty-22,width,28,'#142732',4,stroke=color,stroke_width=1.4)
    label(tx+9,ty-2,title,15,color,True)
for item in [
 ('J1','P',128,175,'J1 电池'),('J2','C',292,175,'J2 调试'),
 ('J4','C',446,175,'J4 接收机'),('J7','I',597,175,'J7 左'),('J8','I',739,175,'J8 右'),
 ('U3','P',63,348,'U3 / U4 稳压'),('U1','C',329,336,'U1 主控'),('U2','C',546,319,'U2 姿态传感'),
 ('J3','S',478,497,'J3 串口'),('JP2','P',262,458,'JP2 开关'),
 ('U6','I',696,358,'U6 测电流'),('U5','I',666,503,'U5 舵机供电'),
 ('U20','P',65,574,'U20 升压'),('U21','P',272,619,'U21 充电'),
 ('U19','I',631,768,'U12–U19 联锁'),('J11','P',77,748,'J11 Type-C')]:tag(*item)

rows=[
 ('P','J1  电池接口','外接受保护的 2S 电池包；板上只有焊盘，没有电芯。'),
 ('P','J11 / U20 / U21  充电路径','Type-C 取 5 V，经升压后由充电芯片控制电流、电压。'),
 ('P','JP2 / U3 / U4  开关与稳压','外接开关请求开机；稳压得到 5 V、3.3 V 两路电源。'),
 ('C','U1 / U2  主控与姿态传感','STM32 处理指令；惯性传感器测加速度和角速度。'),
 ('C','J4  遥控接收机接口','外接 ELRS 接收机，串口上传指令。板上没有天线。'),
 ('I','J7 / J8  左、右翼舵机','每侧一个舵机带两片翼。第三脚是 PWM 控制信号。'),
 ('I','U5 / U6 / U12–U19  动力与联锁','控制动力供电、测电流，并在失去许可时关闭输出。'),
 ('S','J2 / J3  调试与扩展','J2 用于调试主控，J3 原为串口日志。扩展需另接模块。')
]
for i,(typ,title,detail) in enumerate(rows):
    y=181+i*79
    box(907,y+1,7,48,colors[typ],3);label(929,y+18,title,22,bold=True);label(929,y+48,detail,18,'#4B6169')
    line(910,y+64,1480,y+64,'#D4DEDC')
box(46,840,805,218,'#E6F1EB',10)
box(904,840,581,218,'#EBEAF4',10)
label(66,876,'03  |  电池焊盘放大 · J1',23,bold=True)
label(924,876,'04  |  扩展接哪儿？',23,bold=True)
def check_order(ref,expected):
    actual=sorted(pads_by_ref[ref].items(),key=lambda row:row[1][0])
    assert len(set(round(row[1][1],3) for row in actual))==1
    assert [(num,row[2]) for num,row in actual]==expected
check_order('J1',[('1','PACK_P'),('2','PACK_NTC'),('3','GND')])
check_order('J3',[('1','LOG_TX'),('2','LOG_RX'),('3','GND')])
for i,(code,pin,shade) in enumerate([('1','P+ 正极','#A35935'),('2','NTC 温感','#527E6E'),('3','P− 负极','#354C5B')]):
    x=86+i*110
    box(x,905,69,54,shade,7);label(x+34,942,code,25,'white',True,True);label(x+34,988,pin,17,center=True)
label(421,922,'从左往右：1 正、2 温感、3 负。',20,bold=True)
label(421,956,'2 脚接电池的 10 kΩ 温感，不能接电芯中点。',17)
label(69,1031,'方向限定：同左上图，从焊盘所在面看；翻到背面会左右颠倒。',17)
label(924,914,'J3 从左往右：1 板 TX，2 板 RX，3 地。',18,bold=True)
label(924,946,'没有供电脚。连模块时，TX 接对端 RX，并共地。',17)
label(924,984,'蓝牙、Wi-Fi、红外接收头不是这块主板现有器件。',17)
label(924,1015,'扩展后，供电、接口固件和遥控优先级需要另行验证。',17)
label(47,1090,'图例：浅蓝为真实顶层走线的简化显示；浅色矩形为焊盘。隐藏内层、铺铜和部分细节，不作为制板图。',17,'#56707B')
elements.append('</svg>')
(HERE/'board-guide.svg').write_text('\n'.join(elements))
subprocess.run(['rsvg-convert','-o',str(HERE/'board-guide.png'),str(HERE/'board-guide.svg')],check=True)
