#!/usr/bin/env python3
"""Create original engineering SVG/PNG figures from the current V3 design.

Run with the bundled Codex Python runtime. Outputs only documents/assets/.
No reference photographs, circuit definitions, DOCX or PDF files are modified.
"""
from pathlib import Path
from html import escape
import json
import math
import subprocess
from PIL import Image, ImageFont

DOCS = Path(__file__).resolve().parent.parent
PROJECT = DOCS.parent
ASSETS = DOCS / "assets"
DATA = json.loads((PROJECT / "mainboard/design.json").read_text())
COMP = {c["ref"]: c for c in DATA["components"]}
FONT_FILE = "/Library/Fonts/Arial Unicode.ttf"
INKSCAPE = "/opt/homebrew/bin/inkscape"
FONT_FAMILY = "Arial Unicode MS"
BLUE = "#173E61"
INK = "#172430"
GRAY = "#6F7F8C"
RULE = "#B7C3CD"
W = 1800
assert COMP["U1"]["value"] == "STM32F411CEU6"
assert COMP["U9"]["value"] == "SN74LVC1G06DBVR"
assert COMP["U5"]["value"] == "TPS22810DRVR"
assert not DATA["manufacturing_ready"]
assert "Q1" not in COMP
ASSETS.mkdir(parents=True, exist_ok=True)


class Figure:
    def __init__(self, height, title, subtitle, desc):
        self.height = height
        self.items = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" viewBox="0 0 {W} {height}" role="img">',
            f'<title>{escape(title)}</title>', f'<desc>{escape(desc)}</desc>',
            '<rect width="100%" height="100%" fill="white"/>',
        ]
        self.text(title, 60, 75, 1680, 48)
        self.text(subtitle, 60, 137, 1680, 32, color=INK)
        self.path([(60, 165), (1740, 165)], color=RULE, width=2)

    def text(self, value, x, baseline, width, size=34, color=INK, center=False, minsize=30):
        chosen = size
        while ImageFont.truetype(FONT_FILE, chosen).getlength(value) > width and chosen > minsize:
            chosen -= 1
        actual = ImageFont.truetype(FONT_FILE, chosen).getlength(value)
        if actual > width + 0.1:
            raise ValueError(f"Text wider than box ({actual:.1f}>{width}): {value}")
        if baseline > self.height - 10:
            raise ValueError(f"Text below canvas: {value}")
        anchor = "middle" if center else "start"
        px = x + width / 2 if center else x
        self.items.append(f'<text x="{px:g}" y="{baseline:g}" font-family="{FONT_FAMILY}" font-size="{chosen}" fill="{color}" text-anchor="{anchor}">{escape(value)}</text>')

    def multiline(self, values, x, baseline, width, size=34, spacing=47, **kwargs):
        for i, value in enumerate(values):
            self.text(value, x, baseline + spacing * i, width, size, **kwargs)

    def rect(self, x, y, width, height, color=BLUE, dashed=False, radius=7):
        dash = ' stroke-dasharray="10 7"' if dashed else ""
        self.items.append(f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="{radius}" fill="white" stroke="{color}" stroke-width="2.6"{dash}/>')

    def node(self, x, y, width, height, title, lines, title_size=37, body_size=32, dashed=False):
        self.rect(x, y, width, height, dashed=dashed)
        self.text(title, x + 20, y + 47, width - 40, title_size, BLUE, center=True)
        body_start, body_spacing = (88, 39) if len(lines) >= 3 else (94, 41)
        self.multiline(lines, x + 20, y + body_start, width - 40, body_size, spacing=body_spacing, center=True)

    def path(self, points, color=BLUE, width=3, dashed=False):
        coords = " ".join(f"{x:g},{y:g}" for x, y in points)
        dash = ' stroke-dasharray="9 7"' if dashed else ""
        self.items.append(f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linejoin="round"{dash}/>')

    def head(self, start, end, color=BLUE):
        a = math.atan2(end[1] - start[1], end[0] - start[0])
        verts = [end]
        for delta in (-0.43, 0.43):
            verts.append((end[0] - 18 * math.cos(a + delta), end[1] - 18 * math.sin(a + delta)))
        coords = " ".join(f"{x:.2f},{y:.2f}" for x, y in verts)
        self.items.append(f'<polygon points="{coords}" fill="{color}"/>')

    def arrow(self, points, both=False, dashed=False):
        self.path(points, dashed=dashed)
        self.head(points[-2], points[-1])
        if both:
            self.head(points[1], points[0])

    def save(self, name):
        path = ASSETS / f"{name}.svg"
        path.write_text("\n".join(self.items + ["</svg>"]), encoding="utf-8")
        png = ASSETS / f"{name}.png"
        subprocess.run([INKSCAPE, str(path), "--export-type=png", f"--export-filename={png}",
                        "--export-width=2400", "--export-background=white", "--export-background-opacity=255"],
                       check=True, capture_output=True, text=True)
        with Image.open(png) as im:
            assert im.width == 2400
            im.save(png, dpi=(350, 350))
            print(f"{name}: SVG {W}×{self.height}; PNG {im.width}×{im.height}; all source text >=30px")


def system():
    f = Figure(1210, "系统连接：遥控、主控与左右翼组",
               "主板原理图草案；两路位置驱动为待验证候选，执行器与飞控程序尚未定型。",
               "无线控制进入EP2，EP2通过双向CRSF UART连接STM32。IMU、SWD和独立日志连接主控；主控经两路候选PWM接口驱动左右翼组。")
    f.node(60, 250, 310, 155, "双摇杆遥控器", ["ELRS 2.4 GHz", "频段与配置须匹配"])
    f.node(440, 250, 310, 155, "外接 EP2 接收机", ["TCXO 版本", "控制接收 / 遥测回传"])
    f.node(870, 250, 455, 155, "U1 自研主板主控", ["STM32F411CEU6", "通道检查 / 姿态与轨迹"])
    f.node(1410, 250, 330, 155, "两路候选位置 PWM", ["U7/U8 电平缓冲", "U9 默认信号禁能"])
    f.arrow([(370, 315), (440, 315)])
    f.text("无线控制", 319, 218, 172, 32, center=True)
    f.arrow([(440, 373), (370, 373)])
    f.text("遥测", 370, 455, 70, 30, center=True)
    f.arrow([(750, 305), (870, 305)])
    f.text("控制：TX → RX", 680, 218, 260, 31, center=True)
    f.arrow([(870, 370), (750, 370)])
    f.text("遥测：RX ← TX", 490, 455, 280, 31, center=True)
    f.arrow([(1325, 329), (1410, 329)])
    f.text("PWM", 1317, 218, 100, 32, center=True)
    f.node(870, 590, 455, 155, "U2 姿态传感器", ["LSM6DSO", "角速度 / 加速度 / 数据就绪"])
    f.arrow([(980, 405), (980, 590)], both=True)
    f.multiline(["SPI 双向", "INT1 向主控上报"], 1015, 485, 305, 32, spacing=46)
    f.node(440, 580, 310, 155, "SWD 调试接口", ["烧录 / 复位 / 调试", "地面调试器连接"])
    f.arrow([(750, 657), (800, 657), (800, 389), (870, 389)], both=True)
    f.node(440, 840, 310, 155, "独立日志接口", ["USART2 / 3.3 V", "不占用接收机串口"])
    f.arrow([(750, 917), (829, 917), (829, 492), (907, 492), (907, 405)], both=True)
    f.node(1410, 590, 330, 155, "左候选位置舵机", ["驱动左前后翼组", "电气参数与负载待验"])
    f.node(1410, 840, 330, 155, "右候选位置舵机", ["驱动右前后翼组", "执行器型号未冻结"])
    f.arrow([(1575, 405), (1575, 590)])
    f.text("左路 PWM", 1594, 520, 146, 32)
    f.arrow([(1480, 405), (1370, 405), (1370, 918), (1410, 918)])
    f.text("右路", 1390, 811, 100, 32)
    f.multiline(["实线箭头：数据方向", "双箭头：双向接口", "翼组由机构承力", "不是 PCB 焊盘承力"],
                60, 634, 318, 31, spacing=52, color=INK)
    f.text("CRSF：420000 baud、非反相、全双工；动力许可与独立电源路径见电源图。", 60, 1090, 1680, 34)
    f.text("当前无已验证飞控固件、PCB 布线或试飞结果；两路执行器不能直接等同独立三轴控制。", 60, 1150, 1680, 32)
    f.save("system-architecture")


def power():
    f = Figure(1450, "电源连接：逻辑与动力使用独立入口",
               "2S 为当前逻辑电源设计假设；5 V 支路不承担舵机动力，ACT_IN 电压必须另行匹配。",
               "2S输入经TPS62163变为5V，供接收机和AHCT缓冲及TLV75533，后者供3.3V器件。ACT_IN独立经过TPS22810及分流器供候选舵机，INA180测总电流。")
    f.text("逻辑电源", 60, 217, 500, 38, BLUE)
    f.node(60, 260, 310, 185, "2S 逻辑入口", ["BAT_RAW / GND", "设计范围 6.0-8.4 V", "不是电池保护阈值"])
    f.node(440, 260, 310, 185, "U3 TPS62163", ["固定 5 V 降压", "输入 / LC / 温升", "仍需实板验证"])
    f.node(870, 260, 370, 185, "5 V 逻辑电源", ["EP2 接收机", "U7/U8 AHCT 缓冲", "并供给 U4"])
    f.arrow([(370, 352), (440, 352)])
    f.arrow([(750, 352), (870, 352)])
    f.node(1340, 260, 400, 185, "5 V 不供舵机动力", ["1 A 是 U3 器件级上限", "500 mA 仅为设计预留", "板级负载能力待验证"], dashed=True)
    f.node(870, 555, 370, 155, "U4 TLV75533", ["5 V → 3.3 V", "逻辑稳压支路"])
    f.node(1340, 555, 400, 185, "3.3 V 逻辑器件", ["STM32 主控 / IMU", "U9 开漏反相器", "INA180 电流检测"])
    f.arrow([(1055, 445), (1055, 555)])
    f.arrow([(1240, 632), (1340, 632)])
    f.multiline(["电池总压与中点分别分压到 ADC。", "BAT_MID 是采样点，不能当作 MCU 地。", "逻辑电源失电时的回灌仍需验证。"],
                60, 568, 737, 32, spacing=51)
    f.path([(60, 802), (1740, 802)], color=RULE, width=2)
    f.text("独立匹配的动力输入", 60, 857, 1120, 38, BLUE)
    f.node(60, 900, 310, 155, "ACT_IN / GND", ["独立外部匹配电源", "具体电压、电流未定"])
    f.node(440, 900, 310, 155, "U5 TPS22810", ["动力负载开关", "上电默认关闭"])
    f.node(870, 900, 230, 155, "10 mΩ 分流器", ["高边测量", "Kelvin 取样"], title_size=35, body_size=30)
    f.node(1330, 900, 410, 155, "左右候选位置舵机", ["ACT_V 供电", "执行器与电压未定型"])
    f.arrow([(370, 977), (440, 977)])
    f.arrow([(750, 977), (870, 977)])
    f.arrow([(1100, 977), (1330, 977)])
    f.node(820, 1155, 410, 155, "U6 INA180A2", ["增益 50，约 0.5 V/A", "测量两路总电流"])
    f.node(1330, 1155, 410, 155, "U1 / PB0 / ADC8", ["读取电流信号", "不是硬件限流器"])
    f.arrow([(805, 977), (805, 1100), (953, 1100), (953, 1155)])
    f.arrow([(1160, 977), (1160, 1100), (1100, 1100), (1100, 1155)])
    f.arrow([(1230, 1232), (1330, 1232)])
    f.text("ADC", 1230, 1180, 100, 32, center=True)
    f.text("所有支路共地；ACT_IN 与 BAT_RAW 没有自动连通，不能根据 U5 的额定值给未知舵机供电。", 60, 1376, 1680, 33)
    f.save("power-architecture")


def roadmap():
    f = Figure(1280, "原型路线：地面验证通过后，再进入自由飞行",
               "本周只安排 9/8-9/13 的单翼地面样机；后续阶段按实测验收推进，不预设完成日期。",
               "路线分为本周单翼USB地面样机、双翼力矩与控制、最终主板电池配置下至少60秒重复5次自由飞行。每阶段未通过不得跳步。")
    stages = [
        (60, "01 单翼 USB 地面样机", "本周 9/8-9/13", [
            "电脑 USB → Pico 2", "单侧候选驱动 + 固定夹具", "无翼中位 / 电气参数", "小幅带翼 / 跟踪与温升", "急停、限位和断连验证"],
         ["进入下一阶段的依据", "驱动参数与带翼动态可复核", "当前夹具不测升力"]),
        (650, "02 双翼力矩与控制", "单翼实测通过后", [
            "完整翼组气动力 / 控制力矩", "整机实际质量 / 重心", "两侧动态 / 电源压降", "能量预算 / 连续工作温升", "姿态闭环 / 遥控失联停机"],
         ["进入下一阶段的依据", "气动、驱动和控制共同达标", "飞行板与电池配置被冻结"]),
        (1240, "03 最终配置自由飞行", "前两阶段实测通过后", [
            "最终主板 + 最终电池", "单次持续 ≥60 秒", "独立重复 5 次", "能够转向、爬升与下降", "保留完整试验记录"],
         ["这是待完成的验收目标", "不是已有试飞成绩", "不得以台架仿真替代"]),
    ]
    for x, title, when, tasks, checks in stages:
        f.rect(x, 230, 500, 695)
        f.text(title, x + 24, 285, 452, 37, BLUE)
        f.text(when, x + 24, 350, 452, 34, BLUE)
        f.path([(x + 24, 384), (x + 476, 384)], color=RULE, width=2)
        f.multiline(tasks, x + 24, 447, 452, 33, spacing=62)
        f.path([(x + 24, 736), (x + 476, 736)], color=RULE, width=2)
        f.multiline(checks, x + 24, 791, 452, 31, spacing=47)
    for start, end in [(560, 650), (1150, 1240)]:
        f.arrow([(start, 584), (end, 584)])
        f.text("通过", start + 7, 544, end - start - 14, 33, BLUE, center=True)
    f.rect(60, 986, 1680, 157)
    f.text("未通过：留在当前阶段，修正后重新测试", 84, 1040, 1632, 40, BLUE)
    f.text("候选位置舵机若不满足带翼动态与效率，必须调整执行器和动力板，不能跳步进入自由飞行。", 84, 1102, 1632, 34)
    f.text("软件测试、参数仿真和原理图文件不能替代升力、角度、电流、温升与飞行的真实测量。", 60, 1217, 1680, 33)
    f.save("prototype-roadmap")


if __name__ == "__main__":
    system()
    power()
    roadmap()
