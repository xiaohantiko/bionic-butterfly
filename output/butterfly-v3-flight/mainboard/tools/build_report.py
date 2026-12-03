#!/usr/bin/env python3
"""Build the five-page Chinese V3 mainboard reading guide from current design.

The artifact operation marker was run once by the coordinating task before authoring.
This script does not run that marker, alter circuit data, or claim EDA/hardware tests.
"""
from pathlib import Path
import json
import math
from xml.sax.saxutils import escape

from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor, Color
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
from reportlab.lib.enums import TA_LEFT, TA_CENTER

BOARD = Path(__file__).resolve().parent.parent
ROOT = BOARD.parents[2]
DEST = ROOT / "output/pdf/butterfly-v3-mainboard.pdf"
DESIGN = json.loads((BOARD / "design.json").read_text())
COMP = {v["ref"]: v for v in DESIGN["components"]}
assert COMP["U1"]["value"] == "STM32F411CEU6"
assert COMP["U9"]["value"] == "SN74LVC1G06DBVR"
assert not DESIGN["manufacturing_ready"]
FONT = "/Library/Fonts/Arial Unicode.ttf"
pdfmetrics.registerFont(TTFont("ArialU", FONT))
pdfmetrics.registerFontFamily("ArialU", normal="ArialU", bold="ArialU", italic="ArialU", boldItalic="ArialU")
W, H = 595.276, 841.89
INK, MUTED = HexColor("#183044"), HexColor("#566C7B")
BLUE, LIGHT = HexColor("#17618A"), HexColor("#EEF5F9")
LINE, PAPER = HexColor("#D7E1E8"), HexColor("#FFFFFF")
AMBER, WARM = HexColor("#936127"), HexColor("#FFF5E6")
DEST.parent.mkdir(parents=True, exist_ok=True)
c = canvas.Canvas(str(DEST), pagesize=(W, H), pageCompression=1)
c.setTitle("蝴蝶 V3 主电路板 - 第一版原理图草案导读")
c.setAuthor("蝴蝶 V3 设计工作区")
c.setSubject("五页中文导读；未布线、未实现飞控固件、未试飞")


def box(x, y, w, h, fill=PAPER, stroke=LINE, radius=5):
    c.setFillColor(fill)
    c.setStrokeColor(stroke)
    c.setLineWidth(0.7)
    c.roundRect(x, H - y - h, w, h, radius, stroke=1, fill=1)


def text(s, x, y, w, size=10.5, leading=None, color=INK, align=TA_LEFT, maxh=200):
    style = ParagraphStyle("p", fontName="ArialU", fontSize=size,
                           leading=leading or size * 1.5, textColor=color,
                           alignment=align, wordWrap="CJK", splitLongWords=True)
    p = Paragraph(s, style)
    aw, ah = p.wrap(w, maxh)
    if ah > maxh + 0.1:
        raise ValueError(f"Paragraph overflow {ah:.1f}>{maxh:.1f}: {s[:80]}")
    p.drawOn(c, x, H - y - ah)
    return ah


def line(points, color=BLUE, width=1.2, arrow=True, dashed=False):
    c.setStrokeColor(color)
    c.setFillColor(color)
    c.setLineWidth(width)
    if dashed:
        c.setDash(3, 3)
    p = c.beginPath()
    p.moveTo(points[0][0], H - points[0][1])
    for x, y in points[1:]:
        p.lineTo(x, H - y)
    c.drawPath(p, stroke=1, fill=0)
    c.setDash()
    if arrow:
        x, y = points[-1]
        a, b = points[-2]
        angle = math.atan2(y - b, x - a)
        verts = [(x, y)]
        for d in (-0.44, 0.44):
            verts.append((x - 6 * math.cos(angle + d), y - 6 * math.sin(angle + d)))
        p = c.beginPath()
        p.moveTo(verts[0][0], H - verts[0][1])
        for xx, yy in verts[1:]:
            p.lineTo(xx, H - yy)
        p.close()
        c.drawPath(p, fill=1, stroke=0)


def node(x, y, w, h, title, detail="", tint=LIGHT, size=11):
    box(x, y, w, h, fill=tint)
    text(escape(title), x + 7, y + 9, w - 14, size=size, color=BLUE, align=TA_CENTER, maxh=32)
    if detail:
        text(detail, x + 7, y + 31, w - 14, size=9, leading=13, color=MUTED,
             align=TA_CENTER, maxh=h - 35)


def note(s, y, h=51, warm=False):
    box(38, y, 519, h, fill=WARM if warm else LIGHT, stroke=WARM if warm else LINE)
    text(s, 50, y + 10, 495, size=10, leading=15, color=AMBER if warm else INK, maxh=h - 17)


def section(s, y):
    text(s, 38, y, 519, size=13, leading=18, color=BLUE, maxh=22)


def table(x, y, widths, rows, row_heights, size=9.5):
    xx, yy = x, y
    for i, row in enumerate(rows):
        h = row_heights[i] if isinstance(row_heights, list) else row_heights
        fill = BLUE if i == 0 else (LIGHT if i % 2 else PAPER)
        c.setFillColor(fill)
        c.rect(x, H - yy - h, sum(widths), h, stroke=0, fill=1)
        xx = x
        for j, cell in enumerate(row):
            text(cell, xx + 8, yy + 7, widths[j] - 16, size=size,
                 leading=size * 1.35, color=PAPER if i == 0 else INK,
                 maxh=h - 11)
            xx += widths[j]
        c.setStrokeColor(LINE)
        c.setLineWidth(0.5)
        c.line(x, H - yy - h, x + sum(widths), H - yy - h)
        yy += h
    return yy


def header(page, label, title, subtitle):
    c.setFillColor(PAPER)
    c.rect(0, 0, W, H, fill=1, stroke=0)
    text("蝴蝶 V3 / 主板设计导读", 38, 27, 365, size=9, color=BLUE, maxh=18)
    text(f"{page:02d} / 05", 471, 27, 86, size=9, color=MUTED, align=2, maxh=18)
    line([(38, 54), (557, 54)], LINE, 0.8, arrow=False)
    text(title, 38, 70, 519, size=24, leading=30, maxh=35)
    text(subtitle, 38, 108, 519, size=10, leading=15, color=MUTED, maxh=32)
    c.bookmarkPage(f"page{page}")
    c.addOutlineEntry(label, f"page{page}", 0, False)


def finish(page):
    line([(38, 788), (557, 788)], LINE, 0.7, arrow=False)
    text("第一版原理图草案，未布线/试飞", 38, 799, 350, size=8.4, color=MUTED, maxh=15)
    text("2026-09-08", 457, 799, 100, size=8.4, color=MUTED, align=2, maxh=15)
    c.showPage()


# Page 1: evidence and intended architecture.
header(1, "视频与整体连接", "先把主电路定义清楚", "参考已有视频的蓝色膜翼与细长腹部板，构建左右独立扑翼的控制链路。")
# Public figure shows the four wing regions and their left/right shared roots.
box(38, 153, 205, 146, fill=LIGHT)
text("机头", 122, 159, 36, size=8.4, color=MUTED, align=TA_CENTER)
for sign in (-1, 1):
    for front in (True, False):
        if front:
            points = [(3, 218), (28, 194), (65, 170), (75, 178),
                      (86, 192), (68, 211), (55, 218), (39, 227), (21, 226), (3, 226)]
            color = HexColor("#8FC8DA")
        else:
            points = [(3, 230), (24, 226), (38, 232), (49, 239),
                      (62, 246), (55, 263), (37, 263), (24, 263), (12, 249), (3, 233)]
            color = HexColor("#B1DEC9")
        path = c.beginPath()
        path.moveTo(140 + sign * points[0][0], H - points[0][1])
        for idx in range(1, len(points), 3):
            coordinates = []
            for x, y in points[idx:idx+3]:
                coordinates.extend((140 + sign*x, H - y))
            path.curveTo(*coordinates)
        path.close()
        c.setStrokeColor(BLUE)
        c.setFillColor(color)
        c.drawPath(path, fill=1, stroke=1)
box(137, 202, 6, 52, fill=BLUE, stroke=BLUE, radius=3)
text("左前翼", 74, 194, 40, size=8.4, color=INK, align=TA_CENTER)
text("右前翼", 165, 194, 40, size=8.4, color=INK, align=TA_CENTER)
text("左后翼", 88, 244, 36, size=8.4, color=INK, align=TA_CENTER)
text("右后翼", 156, 244, 36, size=8.4, color=INK, align=TA_CENTER)
text("俯视方向示意 · 外形未按比例", 48, 274, 185, size=8.4, color=MUTED, align=TA_CENTER)
text("图 1   前翼、后翼与机身的位置", 38, 305, 205, size=8.4, color=MUTED, maxh=15)
text("画面能支持的方向", 263, 150, 294, size=13, color=BLUE, maxh=24)
text("蓝色前后膜翼、双侧翼根装置、细长电路板，以及双摇杆遥控与远景离地片段。", 263, 180, 294,
     size=10.5, leading=17, maxh=60)
text("本版选择每侧一组位置驱动。视频不能确认内部传动、芯片型号、尺寸、重量或续航；四瓣翼也不代表四个电机。", 263, 240, 294,
     size=10.2, leading=16.5, color=MUTED, maxh=73)
section("整体连接关系", 335)
node(38, 374, 119, 64, "双摇杆遥控器", "ELRS 2.4 GHz")
node(192, 374, 144, 64, "外接 EP2 接收机", "接收控制 / 返回遥测")
node(378, 374, 179, 64, "U1 · STM32F411", "CRSF 解码 / 轨迹计算")
line([(157, 406), (192, 406)])
text("射频", 158, 381, 33, size=8.5, color=MUTED, align=TA_CENTER, maxh=18)
line([(336, 406), (378, 406)])
text("串口", 339, 381, 36, size=8.5, color=MUTED, align=TA_CENTER, maxh=18)
node(192, 476, 144, 66, "U2 · LSM6DSO", "角速度 / 加速度")
line([(336, 508), (355, 508), (355, 456), (432, 456), (432, 438)])
text("SPI + 中断", 193, 550, 141, size=8.8, color=MUTED, align=TA_CENTER, maxh=18)
node(378, 476, 179, 66, "两路 PWM 接口", "U7/U8 缓冲 + U9 禁能")
line([(493, 438), (493, 476)])
node(346, 587, 98, 66, "左翼位置驱动", "每侧前后翼一组", size=10.2)
node(459, 587, 98, 66, "右翼位置驱动", "执行器型号待定", size=10.2)
line([(467, 542), (467, 565), (395, 565), (395, 587)])
line([(467, 565), (508, 565), (508, 587)])
text("主板还包含 5 V / 3.3 V 电源、独立动力许可、总电流与电池电压采样。动力路径见第 2 页。", 38, 601, 273,
     size=10.1, leading=16, maxh=72)
note("目标是遥控飞行。当前交付电路定义与可编辑原理图；飞控程序、带翼负载和整机飞行仍需逐项验证。", 701, 57, warm=True)
finish(1)

# Page 2: keep actuator power separate from logic.
header(2, "电源树与电压边界", "逻辑与动力分开供电", "5 V 支路用于接收机、逻辑稳压和 PWM 缓冲；本版不把它作为舵机动力输出。")
section("逻辑电源树", 146)
node(38, 180, 131, 66, "2S 电池入口", "BAT_RAW / GND<br/>设计范围 6.0-8.4 V")
node(211, 180, 154, 66, "U3 · TPS62163", "固定 5 V 降压")
node(408, 180, 149, 66, "5 V 支路", "EP2 + U7/U8<br/>并供给 U4")
line([(169, 213), (211, 213)])
line([(365, 213), (408, 213)])
node(211, 280, 154, 62, "U4 · TLV75533", "5 V 转 3.3 V")
node(408, 280, 149, 62, "3.3 V 支路", "MCU / IMU / U9<br/>电流测量")
line([(484, 246), (484, 261), (288, 261), (288, 280)])
line([(365, 312), (408, 312)])
text("电池中点 BAT_MID 只用于分压采样，与 MCU 地不可互换。", 38, 355, 519, size=9.5, color=MUTED, maxh=20)
section("独立动力路径", 397)
node(38, 433, 111, 62, "ACT_IN", "外部匹配电源", tint=WARM)
node(178, 433, 133, 62, "U5 · TPS22810", "动力负载开关", tint=WARM)
node(341, 433, 87, 62, "10 mΩ", "总电流取样", tint=WARM)
node(458, 433, 99, 62, "ACT_V", "两路位置舵机", tint=WARM)
line([(149, 464), (178, 464)], AMBER)
line([(311, 464), (341, 464)], AMBER)
line([(428, 464), (458, 464)], AMBER)
text("ACT_IN 与 BAT_RAW 没有自动连接；最终电压先由执行器和整条动力回路共同限定。", 38, 508, 519,
     size=10, color=AMBER, maxh=37)
table(38, 556, [98, 421], [
    ["电源 / 测量", "当前定义与必须遵守的边界"],
    ["5 V 预算", "接收机 400 mA + 逻辑 100 mA，合计约 500 mA，仅为预留。U3 的 1 A 不是板级实测能力。"],
    ["3.3 V 支路", "LDO 输入不得接 2S 或 ACT_IN。按 100 mA 举例，LDO 损耗约 0.17 W，温升待测。"],
    ["ACT_IN", "具体电压、电流未定。U5 的 2.7-18 V / 3 A 只是器件条件，不能当作本支路额定值。"],
    ["采样边界", "8.4 V 总压分到 2.084 V；4.2 V 中点分到 1.372 V。INA180 总电流换算约 0.5 V/A。"],
], [28, 43, 43, 43, 43], size=9.4)
text("电池离机平衡充电；本板没有充电电路。6.0 V 不是电池保护阈值，电流测量也不等于硬件限流。", 38, 765, 519,
     size=8.8, leading=12.5, color=AMBER, maxh=18)
finish(2)

# Page 3: real pin numbers and precise baud rate.
header(3, "关键引脚与时钟", "关键引脚可以逐项对照", "U1 使用 UFQFPN48 真脚号；U2 使用 LGA-14 真脚号。完整连接见逐元件表和 EDA 工程。")
table(38, 151, [88, 168, 263], [
    ["用途", "U1 物理脚 / MCU 端口", "本版连接"],
    ["接收机串口", "30 / PA9；31 / PA10", "USART1 TX、RX，各经 100 Ω；接收机收发交叉连接。"],
    ["独立日志", "12 / PA2；13 / PA3", "USART2 TX、RX；3.3 V 日志接口。"],
    ["IMU SPI", "14-17 / PA4-PA7", "U2：CS12、SCK13、MISO1、MOSI14；SPI mode 3，初始 5.25 MHz。片选 10 kΩ 上拉。"],
    ["IMU 中断", "29 / PA8", "接 U2 pin 4 / INT1；ID 应读回 0x6C。"],
    ["左右 PWM", "42 / PB6；43 / PB7", "TIM4 CH1 / CH2，同周期、独立脉宽。"],
    ["双路许可", "25 / PB12；26 / PB13", "动力 ACT_PWR_EN、信号 ACT_SIG_EN；各 47 kΩ 下拉。"],
    ["电压与电流", "10 / PA0；11 / PA1<br/>18 / PB0", "总压 ADC0、中点 ADC1、总电流 ADC8。"],
    ["状态与调试", "27 / PB14<br/>34 / PA13；37 / PA14", "5V_PG 输入；SWDIO / SWCLK，另引出 7 / NRST。"],
], [29, 40, 36, 50, 33, 36, 42, 42, 42], size=9.5)
box(38, 509, 519, 123, fill=LIGHT)
text("420000 baud 的实际分频", 51, 523, 488, size=13, color=BLUE, maxh=23)
text("8 MHz 晶体 → PLLM=8、PLLN=336、PLLP=4 → 系统 84 MHz。\nAPB1=42 MHz；APB2=84 MHz；TIM4=84 MHz。".replace("\n", "<br/>"),
     51, 553, 488, size=10, leading=17, maxh=39)
text("USART1：OVER8=0，BRR=0x00C8；84,000,000 ÷ 200 = 420,000。", 51, 597, 488,
     size=10.2, color=BLUE, maxh=22)
text("理想分频误差为 0；实际精度仍受晶体容差影响，尚未测量串口波形。USART2 的 115200 配置：BRR=0x016D，实际约 115068 baud。", 38, 643, 519,
     size=9.5, leading=15, color=MUTED, maxh=42)
note("必须保留：U1 pin 22 / VCAP1 的 4.7 µF；三个 VDD 的逐脚去耦；EP 接地。BOOT0/BOOT1 均 10 kΩ 下拉。晶体型号与 12 pF 负载初值仍待确定。", 697, 64, warm=True)
finish(3)

# Page 4: radio wiring and proposed control states, never firmware claims.
header(4, "遥控与状态设计", "从摇杆指令到左右扑翼", "以下是接线和软件状态的设计说明；本轮没有已运行的飞控程序，也没有完成试飞。")
table(38, 151, [167, 183, 169], [
    ["EP2 接收机端", "主板 J4 端", "作用"],
    ["5 V / GND", "pin 1 / pin 2", "供电；按实购版本核对"],
    ["TX", "pin 3 / CRSF_RX", "接收机发送遥控给主板"],
    ["RX", "pin 4 / CRSF_TX", "主板返回遥测给接收机"],
], [28, 31, 31, 31], size=9.8)
text("CRSF：非反相、全双工、420000、8N1。发射机和接收机须匹配 ELRS 频段、固件与配置；接收机上电成功不等于已配对。", 38, 287, 519,
     size=10, leading=16, color=MUTED, maxh=40)
table(38, 345, [63, 456], [
    ["通道", "控制意图（待按真实机构识别方向和混控）"],
    ["CH1", "左右控制：调整两侧扑翼轨迹，优先验证转向。"],
    ["CH2", "俯仰指令：能否通过中心位置或相位产生有效俯仰力矩待验证。"],
    ["CH3", "油门：形成拍动幅度 / 频率目标，先由台架确定可用范围。"],
    ["CH4", "偏航预留；两路执行器不能据此承诺独立三轴控制。"],
    ["CH5/6", "明确解锁 / 停翼；停翼会失去升力，不等于自动降落。"],
], [27, 29, 36, 36, 30, 31], size=9.5)
section("拟定状态流程", 558)
node(38, 596, 112, 53, "复位 / 禁能", "两根 EN 为低", size=10.7)
node(174, 596, 112, 53, "自检", "IMU / 遥控 / 电压", size=10.7)
node(310, 596, 112, 53, "待解锁", "低油门 + 明确许可", size=10.7)
node(446, 596, 111, 53, "输出轨迹", "持续检查有效帧", size=10.7)
line([(150, 622), (174, 622)])
line([(286, 622), (310, 622)])
line([(422, 622), (446, 622)])
text("信号许可由 U9（SN74LVC1G06DBVR，3.3 V 供电）开漏反相器控制：ACT_SIG_EN 为高时拉低 /OE。/OE 经 1 kΩ 上拉到 5 V；复位默认禁能。动力许可独立控制 U5。", 38, 664, 519,
     size=9.8, leading=16, maxh=49)
note("失联判断只由有效的新通道帧续期；遥测和链路状态帧不续期。100 ms 仅为地面验证起点，尚未实现；故障时先禁 PWM，再断动力。", 720, 49, warm=True)
finish(4)

# Page 5: scope, gates, clickable primary sources.
header(5, "文件范围与后续验证", "以整机试验验证持续飞行", "持续飞行是待验证的整机目标；电路、空气动力学、重量与驱动必须一起验证。")
table(38, 151, [167, 352], [
    ["交付文件", "范围"],
    ["嘉立创 EDA 专业版工程", "独立导入的 .epro2 原理图草案；自包含符号。候选封装未绑定，不可直接转 PCB 下单。"],
    ["connections.md / design.json", "逐元件物理脚号、网络、候选封装及结构化电路定义；两者可相互核对。"],
    ["research / validation.json", "原厂引脚审查、文件一致性和算术检查；不替代原生 ERC、PCB DRC 或实物测试。"],
], [29, 46, 43, 43], size=9.7)
note("待验证验收目标：装最终主板和电池，连续飞行 ≥60 秒 × 5 次独立自由飞行；能够转向，并控制爬升与下降。此目标尚未达成。", 327, 56, warm=True)
section("从原理图到持续飞行的四组工作", 397)
items = [
    ("01", "气动与重量", "验证扑翼的升力、阻力、姿态稳定性与机构承力；整机重量和重心必须纳入同一验收。"),
    ("02", "驱动与能量", "两舵机资源未冻结。验证带翼速度/扭矩、功耗与温升；带翼不通过就修改动力板。"),
    ("03", "电路与制造", "锁定料号和封装；落实限流/反接、动力稳压与回灌审查，再布线并完成 ERC/DRC。"),
    ("04", "控制闭环", "实现 CRSF、IMU、混控和失联状态机；先台架后自由飞行，不承诺未验证的悬停或返航。"),
]
for i, (num, title, body) in enumerate(items):
    yy = 433 + i * 41
    text(num, 38, yy, 29, size=15, color=BLUE, maxh=25)
    text(title, 78, yy, 115, size=10.5, color=BLUE, maxh=22)
    text(body, 195, yy, 362, size=9.7, leading=15, maxh=36)
section("原厂与协议来源（可点击）", 605)
sources = DESIGN["sources"]
labels = [
    "ST · STM32F411 数据手册", "ST · RM0383 参考手册",
    "ST · LSM6DSO 数据手册", "TI · TPS6216x 降压",
    "TI · TLV755P 稳压", "TI · TPS22810 开关",
    "TI · INA180 电流检测", "TI · AHCT1G125 缓冲",
    "TI · LVC1G06 开漏反相器", "ExpressLRS · 接收机接线",
    "ExpressLRS · 飞控接口配置", "Happymodel · EP2 TCXO 规格",
]
for i, (label, source) in enumerate(zip(labels, sources)):
    col = i % 2
    row = i // 2
    xx, yy = 38 + col * 270, 637 + row * 21
    text(f'<link href="{escape(source["url"], {chr(34): "&quot;"})}" color="#17618A">{escape(label)}</link>',
         xx, yy, 249, size=9.1, leading=14, maxh=18)
text("本导读未包含 Gerber、装配坐标或试飞成绩。请与当前工作区 README、连接表及原厂资料一起使用。", 38, 766, 519,
     size=8.7, leading=12, color=MUTED, maxh=18)
finish(5)
c.save()
print(DEST)
