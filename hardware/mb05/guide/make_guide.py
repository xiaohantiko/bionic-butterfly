"""Build a searchable Chinese field guide from the audited component inventory."""
import csv
import os
from collections import defaultdict
from pathlib import Path
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

base=Path(__file__).resolve().parent
pdfmetrics.registerFont(TTFont('Guide',os.environ.get('CJK_FONT','/Library/Fonts/Arial Unicode.ttf')))
pagew,pageh=842,595
pdf=Canvas(str(base/'主板逐件说明与扩展.pdf'),pagesize=(pagew,pageh),invariant=True)
pdf.setTitle('仿生蝴蝶 | 主板逐件说明与扩展')
pdf.setAuthor('赵栩晗')

def txt(x,y,s,size=11,ink='#18364B'):
    pdf.setFillColor(ink);pdf.setFont('Guide',size);pdf.drawString(x,y,s)

def wrap(s,width,size):
    words=[];line=''
    for char in s:
        if line and pdfmetrics.stringWidth(line+char,'Guide',size)>width:
            words.append(line);line=''
        line+=char
    if line:words.append(line)
    return words

def page(tag,title):
    pdf.setFillColor('#EFF5F1');pdf.rect(0,0,pagew,pageh,fill=1,stroke=0)
    pdf.setFillColor('white');pdf.rect(20,38,pagew-40,pageh-52,fill=1,stroke=0)
    txt(38,552,title,21);txt(38,525,tag,10,'#3C696C')
    txt(35,17,'赵栩晗  /  MB0.5 六层台架板  /  2026.12.03',9)
    txt(778,17,f'{pdf.getPageNumber():02d}',10)

def block(x,y,title,body,width):
    txt(x,y,title,14,'#11716C')
    for idx,line in enumerate(wrap(body,width,12)):
        txt(x,y-23-18*idx,line,12)

pdf.bookmarkPage('map');pdf.addOutlineEntry('板上位置图','map')
page('把 Type-C 对准左下角，然后从板子上边找电池、接收机和舵机。','01    先看位置，再认编号')
pdf.drawImage(str(base/'board-guide.png'),34,51,width=774,height=461,preserveAspectRatio=True,anchor='c')
pdf.showPage()
pdf.bookmarkPage('signals');pdf.addOutlineEntry('从电池到扑翼','signals')
page('看懂三条路径，就能分清「给电」和「发指令」。','02    电怎样进来，命令怎样到翅膀')
block(42,463,'充电    J11 → U11 → U20 → U21 → J1','插入 5 V Type-C，U11 管输入保护，U20 把电压升高，U21 管电流和终止条件。电经过 J1 充进外部 2S 电池包。USB 有电时，硬件关掉飞控和舵机供电。',744)
block(42,354,'开机    J1 → Q1 → U3 / U4；舵机另走 U5','JP2 外接保持型开关。得到许可后，电池供电；U3 输出 5 V，U4 输出 3.3 V。舵机从动力支路取电；U6 配合 R14 量电流。主控把电流转换成数字属于进一步的固件工作。',744)
block(42,246,'遥控    外接 ELRS → J4 → U1 → U7 → J7 / J8','左、右各一只舵机，每只带动同侧前翼和后翼。PWM 是位置指令，不给舵机提供动力。U12 至 U19 监视电压与许可，失效时关断；U2 是惯性传感器，装有传感器并不等于已有稳定飞行控制。',744)
block(42,136,'板上那些小件','R 是电阻，C 是电容，L 是电感，D 是二极管，Q 是晶体管，Y 是晶体，TP 是测试点。红蓝细线是不同铜层；圆形过孔让铜线换层。相交的两种颜色不等于短接。后面的逐号表可搜索具体编号。',744)
pdf.showPage()
pdf.bookmarkPage('extensions');pdf.addOutlineEntry('新增无线、红外与电池位置','extensions')
page('主板已经布线；下列无线和红外零件位于可拆台架扩展上。','03    蓝牙、Wi-Fi、红外和电池放在哪')
block(42,465,'一块 ESP32-C3 可以兼做蓝牙和 Wi-Fi','扩展使用 ESP32-C3-DevKitM-1，提供蓝牙低功耗 BLE 和 2.4 GHz Wi-Fi。主板 J3.1 只发送状态，J3.3 共地，J3.2 空着。扩展由自己的 Micro-USB 供电；J3 没有电源脚，不从电池或主板充电口给扩展板接电。',745)
block(42,353,'红外遥控有两种接法，分别使用','无线扩展接法：38 kHz 红外遥控器控制扩展指示灯。独立动作接法：拆下扩展、断开 J4，在专用固件与维修跳线条件下，接收头连 J3.2，短时驱动台架舵机。手机仍只读状态；J4 仍负责正常飞行遥控。',745)
block(42,243,'电池：J1 接线，板外托盘放电池','元件面向上、Type-C 在左下，J1 左→右：① 受保护 P+，② 包内 10 kΩ 温感，③ P−。第 2 脚不是两节之间的中点。托盘开口朝线束，未指定电池型号；STL 的 45 × 25 mm 是量尺寸用的假件。',745)
block(42,135,'这次验证到哪一步','对原板 147 个位号逐件核对，用实际 ARM 指令回放验证 J3 输出格式。温度、电流、无线距离、遮挡、飞行或物理承载均未实测。扩展设计不改变原台架板几何，也不把台架板变成可飞小板。',745)
pdf.showPage()
rows=list(csv.DictReader((base/'components.csv').open(encoding='utf-8-sig')))
groups=defaultdict(list)
for row in rows:groups[row['功能分区']].append(row)
assert len({r['位号'] for r in rows})==len(rows)==147
for idx,(group,parts) in enumerate(groups.items()):
    pdf.bookmarkPage('group'+str(idx));pdf.addOutlineEntry(group,'group'+str(idx))
    def start(extra=''):
        page('逐件索引  /  用 PDF 搜索位号；逐脚网名、坐标与完整型号另存于 CSV。',group+'    /    '+str(len(parts))+' 个位号'+extra)
        txt(39,495,'位号',10);txt(95,495,'部件或规格',10);txt(320,495,'在这块板上具体做什么',10)
    start();top=479
    for row in parts:
        spec=wrap(row['原图规格或名称'],209,10)
        desc=wrap(row['给初学者的解释'],472,10)
        h=max(len(spec),len(desc))*14+11
        if top-h<55:
            pdf.showPage();start('（续）');top=479
        pdf.setStrokeColor('#DCE6E3');pdf.line(38,top+4,800,top+4)
        txt(39,top-10,row['位号'],11,'#12736C')
        for j,line in enumerate(spec):txt(95,top-9-14*j,line,10)
        for j,line in enumerate(desc):txt(320,top-9-14*j,line,10)
        top-=h
    pdf.showPage()
netrows=list(csv.DictReader((base/'nets.csv').open(encoding='utf-8-sig')))
assert len({row['网络名称'] for row in netrows})==len(netrows)==86
pdf.bookmarkPage('nets');pdf.addOutlineEntry('86 条线路的用途','nets')
chunks=[netrows[index:index+15] for index in range(0,len(netrows),15)]
for number,batch in enumerate(chunks,1):
    page('包括所有网络。端点数为连接的逻辑引脚数；每个端点的名称可在配套 CSV 查询。',f'线路索引    /    {number} of {len(chunks)}')
    txt(40,490,'图上网名',10);txt(180,490,'端点',10);txt(240,490,'这条线做什么',10)
    for index,row in enumerate(batch):
        ypos=467-index*27
        txt(40,ypos,row['网络名称'],10,'#11716C');txt(184,ypos,row['端点数'],10)
        for lineidx,line in enumerate(wrap(row['线路用途'],551,10)):txt(240,ypos-lineidx*12,line,10)
        pdf.setStrokeColor('#DFE8E5');pdf.line(38,ypos+12,802,ypos+12)
    pdf.showPage()
pdf.save()
