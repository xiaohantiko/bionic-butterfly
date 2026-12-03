import csv
import json
import os
from pathlib import Path
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

here=Path(__file__).resolve().parent
doc=Canvas(str(here.parents[1]/"hardware/mb05/飞行验证.pdf"),pagesize=(595,842),invariant=True)
pdfmetrics.registerFont(TTFont("CJK",os.environ.get("CJK_FONT","/Library/Fonts/Arial Unicode.ttf")))
doc.setAuthor("赵栩晗");doc.setTitle("四翼驱动匹配与飞行验证")
def text(x,y,s,sz=12,color="#172638"):
    doc.setFillColor(color);doc.setFont("CJK",sz);doc.drawString(x,y,s)
def rule(y):
    doc.setStrokeColor("#c4d1da");doc.line(38,y,556,y)
def start(page,name):
    text(38,795,"四翼驱动匹配与飞行验证",22)
    text(38,765,"赵栩晗  /  2026.12.03  /  数值仿真  /  实物样本数 0",11)
    rule(746);text(38,706,name,17)
    text(38,43,"飞行可行性计算  •  R03                                         工程验证     %s / 2"%page,10)
def lines(y,items):
    for item in items:
        text(38,y,item,11);y-=20
start(1,"01   双舵机：能推得动机翼，并不等于能维持飞行")
lines(668,["使用左前、左后、右前、右后四片实际翼面轮廓。对 576 个气动工况分别求解", 
           "水平净力为零、平均竖直力等于重量的翼角，其中 156 组找到了配平角。", 
           "每组再核算四个传动比：624 项里，0 项通过 A06 的速度和扭矩筛查。"])
text(38,566,"更换舵机、加入回位弹簧后，需求还差多少？",15)
lines(535,["下面采用 7.4 V、相同的参考气动系数。棒长表示在各自最佳工况下，", 
           "舵机的需求/能力比。小于等于 1 是不超额的必要条件。"])
with (here/"alternate-servos.csv").open() as stream:
    alternatives=[row for row in csv.DictReader(stream) if row["polar"]=="reference" and row["V"]=="7.4"]
for pos,row in enumerate(alternatives):
    y=448-pos*43; val=float(row["min_utilization"])
    text(38,y+2,row["servo"],12);doc.setFillColor("#207c8a");doc.rect(170,y,val*67,16,fill=1,stroke=0)
    text(179+val*67,y+2,"%.2f"%val,12)
doc.setStrokeColor("#cc6739");doc.setDash(3,2);doc.line(237,352,237,476);doc.setDash()
text(199,330,"1.00  能力上限",10)
lines(282,["A06、X08H Plus、DS215MG 均使用上公差质量，另留 1.5 g 传动/弹簧配额。", 
           "相应整机质量假设为 36.5 / 40.9 / 65.1 g。实际电池和板重尚未测量。", 
           "即使各自取最有利的气动系数，三种型号的需求/能力仍大于 1。"])
rule(191);text(38,158,"决定：双舵机主板先用于单侧带翼测角、电流和测力。",13)
text(38,128,"数据及方法在私库 verification/2026-12-03-flight/（sweep.csv、alternate-servos.csv）。",10)
doc.showPage()
start(2,"02   曲柄概念：求出平衡解后，还需要多大动力？")
summary=json.loads((here/"summary.json").read_text())
cand=summary["candidate"]
lines(668,["固定机身姿态、规定扭转，假定连续电机经减速机构驱动两侧，每侧仍分前后翼。", 
           "假设 40 g、4.75 Hz、行程 ±55°、前速 2.5 m/s，力平衡计算给出：", 
           "平均竖直力 0.39227 N、水平净力接近 0 N。"])
text(38,572,"固定姿态模型的高度轨迹",15)
with (here/"prescribed-crank-planar-track.csv").open() as stream:
    track=list(csv.DictReader(stream))
for value in (1.8,1.9,2.0):
    y=358+(value-1.8)*720
    doc.setStrokeColor("#cad4dc");doc.line(85,y,539,y)
    text(39,y-4,"%.1f m"%value,10)
for label,color in (("trim","#207c8a"),("speed_minus_10pct","#bd592c"),("initial_sink","#7181b2")):
    path=doc.beginPath()
    for idx,row in enumerate(r for r in track if r["case"]==label):
        (path.moveTo if idx==0 else path.lineTo)(85+float(row["t_s"])*56.75,358+(float(row["z_m"])-1.8)*720)
    doc.setLineWidth(1.8);doc.setStrokeColor(color);doc.drawPath(path)
text(81,337,"0 s",10);text(518,337,"8 s",10)
text(90,312,"从配平释放",11,"#207c8a");text(191,312,"初速低 10%",11,"#bd592c");text(294,312,"初始下沉 0.2 m/s",11,"#566aa0")
text(38,270,"减速比 40:1、假定传动效率 75% 时的电机轴需求",13)
lines(237,[f"约 {cand['motor_rpm']:,.0f} rpm 时输出峰值 {cand['motor_peak_positive_torque_Nm']*1000:.2f} mN·m；平均正轴功 {cand['motor_mean_positive_shaft_W']:.2f} W，峰值 {cand['motor_peak_positive_shaft_W']:.2f} W。", 
           "该架构还缺匹配的电机、驱动器、转向机构及实称质量，不能接到现板的舵机信号针。", 
           "积分仅计算平移；从配平初值保持高度是内部一致性检查，未测试自由姿态稳定。", 
           "下一步：先测单侧带翼实际扭转、根部载荷、两轴力、端电压、电流和温升。"])
rule(130);text(38,101,"数据：crank-duty.csv、prescribed-crank-planar-track.csv、same-hardware-sensitivity.csv。",10)
doc.save()
