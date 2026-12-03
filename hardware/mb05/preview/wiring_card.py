"""Generate one printable wiring key from the final PCB previews."""
from pathlib import Path
import os
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader

here=Path(__file__).resolve().parent
pdfmetrics.registerFont(TTFont('Card',os.environ.get('CJK_FONT','/Library/Fonts/Arial Unicode.ttf')))
doc=Canvas(str(here/'接线与板图.pdf'),pagesize=(842,595),invariant=True)
doc.setTitle('MB0.5 台架板 · 布线与接线');doc.setAuthor('赵栩晗')
def label(x,y,s,size=13,color='#203748'):
    doc.setFillColor(color);doc.setFont('Card',size);doc.drawString(x,y,s)
label(25,551,'MB0.5  |  蝴蝶台架板：实际走线与外部接口',22)
label(26,524,'赵栩晗　/　2026.12.03　/　70 × 56 mm，六层，147 个位号。观察方向：从元件面向下看。',12)
doc.drawImage(ImageReader(str(here/'board-traces.png')),25,196,width=374,height=299)
doc.drawImage(ImageReader(str(here/'placement.png')),431,176,width=376,height=347)
label(26,174,'红：顶层　蓝：第一内层　白点：过孔；预览隐藏覆铜。',10)
for idx,(key,desc) in enumerate([
    ('J11  /  Type-C','5 V 充电输入；有 USB 电源时关闭飞行支路。'),
    ('J1  /  电池','1 P+，2 温感 NTC，3 P−。2 脚不能接电芯中点。'),
    ('J4  /  遥控','1 供电 5 V，2 GND，3 接收机 TX，4 接收机 RX。'),
    ('J7、J8  /  双舵机','J7 左，J8 右；各为 1 GND、2 动力电源、3 PWM。'),
    ('JP2  /  开关','外接保持型开关；断开为关机，闭合请求飞行电源。')]):
    label(29,140-22*idx,key,12,'#105569');label(205,140-22*idx,desc,12)
label(28,21,'接线说明供台架评审。电芯、舵机负载和射频尚未实测。正式封装标记及首板测量优先于颜色或屏幕方向。',10)
doc.save()
