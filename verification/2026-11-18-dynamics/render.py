"""Render the archived numerical traces with Pillow and ReportLab. Set CJK_FONT if needed."""
import csv
import json
import math
import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

base = Path(__file__).resolve().parent
font = os.environ.get('CJK_FONT','/Library/Fonts/Arial Unicode.ttf')
def table(path):
    with (base/path).open() as stream:
        return list(csv.DictReader(stream))

series = table('motion/trace.csv')
flight = table('flight/release-trace.csv')
geom = json.loads((base.parents[1]/'output/butterfly-v3-flight/first-prototype-r01/four-wing-r02.json').read_text())['panels']
large, small = [ImageFont.truetype(font, size) for size in (22,16)]
frames = []
for tick in range(0,80,2):
    pic = Image.new('RGB',(820,322),'#f1f6f7')
    draw = ImageDraw.Draw(pic)
    draw.text((20,10),'四翼动态回放  |  一次扑动，按 1/4 速度播放',font=large,fill='#14374c')
    for idx,(case,title) in enumerate([('reference','正常机构模型'),('right_stop','人为加入右侧限位')]):
        row = next(r for r in series if r['case']==case and abs(float(r['time_s'])-(2+tick*.005))<1e-6)
        center=205+idx*410
        draw.text((center-100,49),title,font=small,fill='#14374c')
        for side,sign in [('L',-1),('R',1)]:
            for panel,label,color in [('hind','H','#47bdb7'),('fore','F','#358bcc')]:
                angle=math.radians(float(row[side+label+'_deg']))
                outline=[(center+sign*(7+radius*.60*math.cos(angle)),166+aft*.48-radius*.45*math.sin(angle)) for radius,aft in geom[panel]['outline_outboard_aft_mm']]
                draw.polygon(outline,fill=color,outline='#1a4861')
        draw.rounded_rectangle((center-5,143,center+5,191),radius=5,fill='#19334a')
        draw.text((center-140,265),'右前 %+.1f°    右后 %+.1f°'%(float(row['RF_deg']),float(row['RH_deg'])),font=small,fill='#14374c')
    draw.text((18,297),'蓝：前翼    绿：后翼    |    等效翼片的投影，未计算翼膜局部形变或真实接触。',font=small,fill='#39596c')
    frames.append(pic)
frames[0].save(base/'four-wings.gif',save_all=True,append_images=frames[1:],duration=40,loop=0,optimize=False)

pdfmetrics.registerFont(TTFont('Body',font))
doc=Canvas(str(base/'dynamic-tests.pdf'),pagesize=(595,842),invariant=True)
doc.setAuthor('赵栩晗');doc.setTitle('R02 四翼动态测试')
def text(x,y,s,size=12,color='#213648'):
    doc.setFillColor(color);doc.setFont('Body',size);doc.drawString(x,y,s)
def graph(rows, keys, top, height, bounds, unit, labels, target=None):
    low,high=bounds;left=72;width=461
    xx=lambda t: left+width*(t-times[0])/(times[-1]-times[0])
    yy=lambda v: top-height+height*(v-low)/(high-low)
    times=[float(r.get('t_s',r.get('time_s'))) for r in rows]
    for val in (low,(high+low)/2,high):
        doc.setStrokeColor('#cedcdf');doc.line(left,yy(val),left+width,yy(val));text(33,yy(val)-3,f'{val:g}',9)
    for key,col in keys:
        path=doc.beginPath()
        for i,(t,r) in enumerate(zip(times,rows)):
            (path.moveTo if i==0 else path.lineTo)(xx(t),yy(float(r[key])))
        doc.setStrokeColor(col);doc.setLineWidth(1.4);doc.drawPath(path)
    if target is not None:
        doc.setDash(4,3);doc.setStrokeColor('#cd5631');doc.line(left,yy(target),left+width,yy(target));doc.setDash()
    text(33,top+12,unit,10);text(left,top-height-17,f'{times[0]:.2f} s',9);text(494,top-height-17,f'{times[-1]:.2f} s',9);text(125,top-height-17,labels,10)

text(34,795,'R02  |  四翼动态测试',23);text(35,765,'赵栩晗    /    2026.11.18    /    数值仿真，无实物试验',12)
text(35,720,'01   带载扑动：升力有波动，周期平均值不足',16)
ref=[r for r in series if r['case']=='reference' and 2<=float(r['time_s'])<=2.8]
maxforce=max(float(r['Fz_N']) for r in ref);minforce=min(float(r['Fz_N']) for r in ref)
graph(ref,[('Fz_N','#137e84')],667,120,(math.floor(minforce*2)/2,max(.5,math.ceil(maxforce*2)/2)),'竖直力 / N','青线：四翼合力     橙虚线：35 g 整机重量',.035*9.80665)
text(35,500,'基准平均 0.1628 N，为重量的 47.4%；乐观参数下为 0.2010 N。')
text(35,479,'9 组工况均未达到竖直力留有 20% 余量且水平净力非负的设计门槛。')
text(35,428,'02   理想扑动：固定机身姿态，释放后高度如何变化？',16)
graph(flight,[('z_m','#358bcc')],377,108,(0,1),'高度 / m','蓝线：1 m 高、初速 2.5 m/s 的理想释放')
text(35,224,'基准算例在 1.987 s 到达零高度，水平位移 4.585 m。')
text(35,203,'此图采用规定翼根行程，与上图的带载机构模型分别求解。')
text(35,182,'36 组相位、初速、气动参数组合均下降到零；未求解姿态稳定或着陆。')
text(35,128,'下一步：单舵机带动右前、右后两片翼，同步记录角度、间隙、力和电流。')
text(35,99,'复现文件：motion/trace.csv、flight/release-trace.csv；完整限制见同目录 README。',10)
text(35,55,'四片翼  /  两侧驱动                                      工程计算记录  1 / 2',10)
doc.showPage()
text(34,795,'电源、续航与失联',23);text(35,765,'MB0.4 原理图候选    /    故障注入与电池算例',12)
text(35,714,'03   极短的舵机供电跌落，会让扑翼自行恢复吗？',16)
fault=[dict(r,t_s=float(r['time_ms'])/1000) for r in table('power/fault-trace-1ms.csv') if r['case']=='brief_rail_dip' and 194<=int(r['time_ms'])<=217]
graph(fault,[('pwm_MB03_same_requests','#db8552'),('pwm_MB04','#137e84')],655,99,(-.1,1.1),'PWM 许可（1 开 / 0 关）','橙：旧设计     青：新设计     重合时仅见青线')
text(35,508,'202 ms 欠压时两版均关断。204 ms 电压恢复时，旧版自行恢复 PWM。')
text(35,485,'新版保持关闭，直到重新解锁；此次回放在 449 ms 恢复。')
text(35,430,'04   电池和接收机：哪些数据仍需测量？',16)
text(35,393,'续航算例：假设 100 mAh、均流 1 A，252 s 达到 30% 剩余容量。')
text(35,367,'电流由模型给定；没有从上页的轴功推算整机续航。')
text(35,328,'充电算例：2S 平衡电芯从 20% 起，以 32.7 mA 恒流再恒压收尾，约 151 min。')
text(35,302,'失衡算例：整包仅 8.328 V 时，一节已到 4.200 V。充电核心尚未定型。')
text(35,263,'失联算例：140 ms 收到最后有效帧，391 ms 关断。真实距离和盲区未知。')
text(35,220,'卡滞算例：右摇臂人为受阻，行程半幅 34.37° 降到 24.61°，峰值扭矩增至 2.09 倍。')
text(35,177,'本轮没有台架、充电或遥控距离实测。保留单侧样件测试，不放行制板或试飞。')
text(35,110,'复现文件：power/power-result.json、power/fault-trace-1ms.csv 和 motion/cases.csv。',10)
text(35,55,'四片翼  /  两侧驱动                                      工程计算记录  2 / 2',10)
doc.save()
