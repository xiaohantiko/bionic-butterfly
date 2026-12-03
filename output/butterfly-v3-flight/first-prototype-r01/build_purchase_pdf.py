"""Build one purchasing and engineering PDF with unscaled A3 wing patterns."""

import csv
import json
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

from pypdf import PdfReader, PdfWriter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph, Table, TableStyle


HERE = Path(__file__).resolve().parent
V3 = HERE.parent
PDF_DIR = V3.parent / "pdf"
BOARD = V3 / "mainboard-v0.3"
TARGET = PDF_DIR / "butterfly-r02-four-wing-procurement-and-build.pdf"
AUTHOR = "赵栩晗"
DATE = "2026-11-17"
W, H = A4
X, BODY_W = 49, W - 98
INK = colors.HexColor("#142B38")
DIM = colors.HexColor("#425D6B")
BLUE = colors.HexColor("#12677E")
LIGHT = colors.HexColor("#EDF5F6")
LINE = colors.HexColor("#CBDDE2")
WHITE = colors.white
FONT = "Han"
pdfmetrics.registerFont(TTFont(FONT, "/Library/Fonts/Arial Unicode.ttf"))


def style(size=10.4, leading=15.8, ink=INK):
    return ParagraphStyle("han", fontName=FONT, fontSize=size, leading=leading,
                          textColor=ink, wordWrap="CJK", splitLongWords=True)


def para(c, message, top, x=X, width=BODY_W, text_style=None, markup=False):
    value = Paragraph(message if markup else escape(message), text_style or style())
    _, height = value.wrap(width, 800)
    if top - height < 48:
        raise RuntimeError("Paragraph overflow")
    value.drawOn(c, x, top - height)
    return top - height


def text(c, value, x, y, size, ink=INK):
    c.setFont(FONT, size)
    c.setFillColor(ink)
    c.drawString(x, y, value)


def page(c, n, title, subtitle):
    c.setFillColor(BLUE)
    c.rect(X, H - 54, 20, 4, fill=1, stroke=0)
    text(c, "仿生蝴蝶 R02  /  四片分体翼", X + 28, H - 54, 10, DIM)
    text(c, title, X, H - 103, 27)
    bottom = para(c, subtitle, H - 119, text_style=style(10.2, 15, DIM))
    c.setStrokeColor(LINE)
    c.line(X, 53, W - X, 53)
    text(c, f"{AUTHOR}  ·  {DATE}", X, 34, 9, DIM)
    text(c, f"{n}/9", W - X - 25, 34, 9, DIM)
    return bottom - 24


def section(c, title, top):
    text(c, title, X, top - 14, 14, BLUE)
    return top - 25


def link(label, url):
    return f'<link href={quoteattr(url)} color="#12677E"><u>{escape(label)}</u></link>'


def grid(c, rows, widths, top, size=9.4, leading=13.0):
    cells = []
    for i, row in enumerate(rows):
        cells.append([Paragraph(value, style(size, leading, WHITE if i == 0 else INK))
                      for value in row])
    table = Table(cells, colWidths=widths, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), BLUE),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#F0F6F7"), WHITE]),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 0), (-1, -1), .45, LINE),
    ]))
    _, height = table.wrap(BODY_W, 800)
    if top - height < 62:
        raise RuntimeError(f"Table overflow by {round(62 - top + height)} points")
    table.drawOn(c, X, top - height)
    return top - height - 15


def row_money(row):
    if row["时机"] == "测试工具另计":
        return "另计"
    low, high = row["预算元下限"], row["预算元上限"]
    return (low if low == high else f"{low}–{high}") + " 元"


def shop_rows(rows, header):
    out = [header]
    for row in rows:
        entry = (link(row["入口说明"], row["淘宝链接"]) if row["淘宝链接"]
                 else escape(row["入口说明"]))
        if row["补充链接"]:
            entry += "<br/>" + link("规格或报价参考", row["补充链接"])
        out.append([escape(row["项目"]),
                    escape(row["规格"].replace("‑", "-") + "。数量 " + row["数量"]) + "<br/>"
                    + '<font color="#425D6B">' + escape(row["购买条件"]) + "</font>",
                    escape(row_money(row)), entry])
    return out


def set_totals(rows):
    return tuple(sum(int(row[k]) for row in rows) for k in ("预算元下限", "预算元上限"))


def range_label(value):
    return f"{value[0]:,}–{value[1]:,} 元"


def flow_row(c, labels, top):
    gap = 12
    block = (BODY_W - gap * (len(labels) - 1)) / len(labels)
    for i, label in enumerate(labels):
        x = X + i * (block + gap)
        c.setFillColor(LIGHT)
        c.roundRect(x, top - 41, block, 41, 5, fill=1, stroke=0)
        para(c, label, top - 6, x + 6, block - 12, style(8.9, 12.4), markup=True)
        if i < len(labels) - 1:
            c.setStrokeColor(BLUE)
            c.line(x + block + 1, top - 20, x + block + gap - 2, top - 20)
            c.line(x + block + gap - 5, top - 17, x + block + gap - 2, top - 20)
    return top - 55


def wing_preview(c, geometry, x, y):
    """Diagram of the four cutting outlines with the seam visible."""
    for side in (1, -1):
        def xy(pt):
            return x + side * (12 + pt[0]) * .21, y - pt[1] * .21
        for key, panel in geometry["panels"].items():
            shape = c.beginPath()
            points = panel["outline_outboard_aft_mm"]
            shape.moveTo(*xy(points[0]))
            for pt in points[1:]:
                shape.lineTo(*xy(pt))
            shape.close()
            c.setFillColor(colors.HexColor("#B5DFF1" if key == "fore" else "#DBF2F7"))
            c.setStrokeColor(INK)
            c.setLineWidth(.65)
            c.drawPath(shape, fill=1, stroke=1)
            for _, diameter, a, b in panel["rods_mm"]:
                c.setLineWidth(.55 if diameter >= .8 else .26)
                c.setStrokeColor(BLUE)
                c.line(*xy(a), *xy(b))
    c.setFillColor(INK)
    c.roundRect(x - 2, y - 19, 4, 35, 2, fill=1, stroke=0)


def draw_report(c, rows, board, topology, geometry):
    now = [r for r in rows if r["时机"] == "现在下单"]
    post = [r for r in rows if r["时机"] in ("单侧两片带载通过后", "电池及主板定型后")]
    reserve = [r for r in rows if r["时机"] == "一次改版预留"]
    freight = [r for r in rows if r["时机"] == "费用预留"]
    tools = [r for r in rows if r["时机"] == "测试工具另计"]
    round_one = set_totals(now + post + freight)
    full = set_totals(now + post + freight + reserve)
    vendor_refs = [
        ("USB-C 受电规范", "https://www.usb.org/sites/default/files/USB%20Type-C%20Spec%20R2.0%20-%20August%202019.pdf"),
        ("TPS25200 输入保护", "https://www.ti.com/lit/ds/symlink/tps25200.pdf"),
        ("TPS3700 电压检测", "https://www.ti.com/lit/ds/symlink/tps3700.pdf"),
        ("TPS3808 复位监控", "https://www.ti.com/lit/ds/symlink/tps3808.pdf"),
        ("LTC4079 小电流充电", "https://www.analog.com/media/en/technical-documentation/data-sheets/ltc4079.pdf"),
        ("TPS61040 升压候选", "https://www.ti.com/lit/ds/symlink/tps61040.pdf"),
        ("BQ25887 原候选", "https://www.ti.com/lit/ds/symlink/bq25887.pdf"),
        ("CRSF 协议", "https://github.com/tbs-fpv/tbs-crsf-spec/blob/main/crsf.md"),
    ]

    y = page(c, 1, "四翼样机制作总册", "左前翼、左后翼、右前翼、右后翼分开制作。整机遥控、机载 Type-C。按阶段花费 3,000 元预算。")
    c.setFillColor(LIGHT)
    c.roundRect(X, y - 92, BODY_W, 92, 8, fill=1, stroke=0)
    text(c, range_label(round_one), X + 17, y - 38, 28, BLUE)
    text(c, "首轮材料、遥控、整批贴板和物流预算", X + 17, y - 64, 10.5)
    text(c, range_label(full), X + 272, y - 38, 21, BLUE)
    text(c, "含一次改版重打预留", X + 272, y - 64, 10.5)
    y -= 111
    y = grid(c, [
        ["时机", "计划金额", "对应动作"],
        ["现在下单", range_label(set_totals(now)), "先订翼材、第一只 A06、遥控和接收。数量与规格见第 2 页。"],
        ["单侧两片带载通过", range_label(set_totals(post[:1])), "同料号复购第二只 A06，再测四片一起换向和供电。"],
        ["电池与板定型后", range_label(set_totals(post[1:])), "采购机载电池、配套线束和整批自研板。"],
        ["物流与一次重打", "30–70 元 / 300–650 元", "首轮物流已计。改版费按需支出。"],
    ], [103, 122, BODY_W - 225], y)
    y = section(c, "今天先做右前翼和右后翼纸样", y)
    y = para(c, "第 8 页为右侧两片，第 9 页为左侧两片。用 A3 横向纸按实际大小 100% 打印。横纵校准线都应为 50 mm，分别沿两个闭合边界裁开，保留中间的空缝。", y) - 11
    y = para(c, "名义翼展 600 mm，目标飞重 35 g。每侧前、后两片合计含翼根、附件和胶目标 ≤3.2 g。H2C 可先做试配件，两个夹座的翼根孔位按实物舵盘确定。台架和烧录工具在预算外先借用。", y) - 20
    y = section(c, "总册页码", y)
    para(c, "2 当天下单清单  ·  3 暂缓件与台架  ·  4 主板和充电设计<br/>5 装配和验证  ·  6 碳杆裁切  ·  7 翼型气动复核  ·  8–9 实际尺寸 A3 翼图", y,
         text_style=style(10, 17, DIM), markup=True)
    c.showPage()

    y = page(c, 2, "现在下单", "请按对应规格购买。淘宝入口分商品、店铺询货和搜索。实时价格、库存和成都配送以 App 结算页为准。")
    header = ["部件", "规格、数量与购买条件", "预算", "可点入口"]
    widths = [75, BODY_W - 75 - 67 - 89, 67, 89]
    y = grid(c, shop_rows(now, header), widths, y, 9.0, 12.3)
    para(c, "第一只舵机先核对包装上的 BR0023.0262。翼膜先取得 12 μm、无背胶和裁切尺寸的确认。原厂价格折算仅作预算参考。", y,
         text_style=style(9.3, 14, DIM))
    c.showPage()

    y = page(c, 3, "测试后再买", "第二只舵机和机载电池的采购时机不同。主板预算已计入 Type-C 口、充电管理和电池保护，不重复计费。")
    y = grid(c, shop_rows(post, header), widths, y, 9.1, 12.8)
    y = section(c, "台架借用或另计", y)
    y = grid(c, shop_rows(tools, header), widths, y, 9.0, 12.5)
    para(c, "请先确认能借到测峰值电流的工具和限流电源。若只有万用表，可先做尺寸、重量及胶接小样。飞行供电定型需要启动和换向的瞬态记录。", y,
         text_style=style(9.4, 14.0, DIM))
    c.showPage()

    y = page(c, 4, "自研主板与 Type-C", "已生成 MB0.3 原理图评审稿。这轮完成 USB 输入保护和硬件禁能，充电功率级与电池、动力支路继续定型。")
    y = flow_row(c, ["5 V Type-C<br/>CC1、CC2 各 5.1 kΩ", "TPS25200<br/>输入保护与限流",
                        "约 9.5 V 升压<br/>候选 TPS61040", "LTC4079 评估<br/>受保护 2S 电池"], y)
    y = flow_row(c, ["插座 VBUS<br/>TPS3700 比较器", "3.3 V 监控<br/>TPS3808 延时",
                        "异步清零<br/>拔线后等新解锁", "两路门控<br/>舵机电源与 PWM"], y)
    usb = board["usb_det_rise_v"]
    act = board["act_pg_rise_v"]
    limits = board["efuse_static_limit_mA_min_typ_max_estimate"]
    y = grid(c, [
        ["检查", "本轮结果"],
        ["插口与动力检测", f"容差筛查 VBUS 上升 {usb[0]:.2f}–{usb[1]:.2f} V。ACT_V 上升 {act[0]:.2f}–{act[1]:.2f} V 后，才允许已获授权的 PWM。"],
        ["输入限流", f"TPS25200 依公式约 {limits[0]:.0f}–{limits[-1]:.0f} mA 稳态限流。目标整口 ≤500 mA。热插拔浪涌与回灌需要实测。"],
        ["原理图回读", f'{topology["components"]} 元件、{topology["pins"]} 引脚、{topology["namedNets"]} 命名网络。原生导入和 ERC 待做。'],
        ["硬件逻辑模型", f'{board["logic_truth_table_states"]} 组输入组合、{len(board["timing_checkpoints"])} 个时序点通过。插线清除许可，拔线后旧高电平不重启。动力轨单独骤降及恢复还需固件联动验证。'],
    ], [106, BODY_W - 106], y, 9.5, 13.4)
    y = section(c, "充电核心怎么定", y)
    y = para(c, "原 BQ25887 的快充、预充和终止下限为 100、50、50 mA。小电池优先评估可调 10–250 mA 的 LTC4079，约 32.7 mA 只作为电池模拟器试验点。电芯厂商确认后再定恒压、充电电流和终止方式。", y) - 8
    para(c, "待锁定的还有逐节过充、过放、短路、过流、断线和温度保护。采用 C/10 终止时要另做超时与坏电池判断。禁止把 2S 电池直接接到现有独立 ACT_IN。", y,
         text_style=style(9.5, 14.8, DIM))
    c.showPage()

    y = page(c, 5, "制作与验收", "先取得带翼数据，再锁定两侧动力和可充电主板。模型通过、工程首板和自由飞行各有验证项目。")
    y = grid(c, [
        ["顺序", "怎么做", "关口"],
        ["1<br/>单侧两片", "在 A3 图上分别干装右前翼、右后翼。先胶接碳杆和膜的小样。两片做完再一同上单侧摇臂检查。", "右前与右后合计 ≤3.2 g。扫掠时前后翼根、边缘、连杆和机身均保持间隙。"],
        ["2<br/>先无翼，再带翼", "限流台架，从无翼波形和小行程开始。记录同侧两片实际角度、扭转、最低电压、平均及峰值电流和温升。", "现有台架仅到 2 Hz、10 s。扩展并验证后，再逐级到计划中的 2.5 Hz、60 s。"],
        ["3<br/>第二只舵机", "单侧前后翼通过带载后买同版。左右各两片装齐，测同时启动和换向电流、电压跌落，并复称整机。", "测平均承重、净推进、俯仰及转向力矩。35 g 时承重余量筛选线为 0.412 N。"],
        ["4<br/>工程首板", "锁定电池和元件，核对针脚、封装与上掉电行为。完成原生 ERC、布线、DRC 和制造文件审查后才打样。", "厂家首批做 5 片裸板、贴 2 片作为预算。首板到手再做实体电气和充电验收。"],
        ["5<br/>自由飞行", "先短飞，以同一套充电板、电池和遥控系统逐步延长。", "最终目标为 5 次各至少 60 秒，能控制转向、爬升和下降。"],
    ], [68, 227, BODY_W - 295], y, 9.7, 14)
    y = section(c, "已经跑过的遥控与动力仿真", y)
    y = para(c, "用 CRSF 字节回放到虚拟 PWM 和带载模型。22 项混控测试及 27 个回放检查点通过。满转向时较快侧约需 785°/s，达到 A06 在 7.4 V 标称空载速度的约 92%。", y) - 8
    para(c, "仿真用于筛选。实际升力、推进、转向与续航需实测。这一版本仍处于首件材料采购和原理图评审。", y,
         text_style=style(9.6, 14.5, DIM))
    c.showPage()

    y = page(c, 6, "四片翼的碳杆裁切", "长度以 R02 图纸的杆件中心线为准，左右镜像。每个编号每侧一根，粗裁留修边。")
    with (HERE / "four-wing-cuts-r02.csv").open(encoding="utf-8-sig", newline="") as handle:
        cut_data = list(csv.reader(handle))
    y = grid(c, [["翼片", "编号", "直径 mm", "净长 mm", "粗裁长 mm"]]
             + [[escape(value) for value in row[:5]] for row in cut_data[1:]],
             [68, 63, 103, 128, BODY_W - 362], y, 9.0, 10.6)
    y = section(c, "原厂资料", y)
    refs = "<br/>".join("　·　".join(link(label, url) for label, url in vendor_refs[i:i+2])
                        for i in range(0, len(vendor_refs), 2))
    para(c, refs, y, text_style=style(9.3, 16, DIM), markup=True)
    c.showPage()

    cond = geometry["scenarios"]
    tried = len(cond) * geometry["combinations_per_scenario"]
    passed = sum(case["passing_1p2_weight"] for case in cond)
    y = page(c, 7, "四片仿生翼与气动复核", "四片翼各有膜、碳杆与独立夹座。当前裁切图用于制作和测量，35 g 整机仍未通过可飞筛查。")
    left_w = 322
    wing_preview(c, geometry, X + 419, y - 37)
    y = para(c, "斜视蓝蝶参考前后翼层次和翼脉，正视图参考亮蓝色、深边与对称。每侧一根共轴摇臂带动两个独立夹座。前后各有主梁，不用膜、胶带或碳杆封缝。首件先同步拍动，再测两片各自的被动扭转。", y, width=left_w) - 13
    y = max(y - 8, 0)
    y = section(c, "承重、推进和舵机同时筛选", y)
    f = geometry["panels"]["fore"]["single_area_m2"] * 10000
    h = geometry["panels"]["hind"]["single_area_m2"] * 10000
    y = para(c, f"每片前翼 {f:.1f} cm²，每片后翼 {h:.1f} cm²。四翼总面积 {geometry['four_panels_total_area_m2']:.4f} m²，标称平面净缝 4 mm。逐片计算共 {tried:,} 组参数，{passed} 组同时达到承重余量、非负净前向力与估算舵机限制。", y) - 10
    both = "best_with_thrust_and_drive"
    entries = [["模型工况", "平均竖直力", "筛选结果"]]
    for tag, label in (("conservative", "保守"), ("reference", "中间"), ("optimistic", "乐观")):
        row = max((r for r in cond if r["polar"] == tag and r[both]),
                  key=lambda r: r[both]["force_z_N"])
        entries.append([f'{label}假设，来流 {row["prescribed_speed_m_s"]:g} m/s',
                        f'{row[both]["force_z_N"]:.3f} N', "净向前力非负，但未达到 35 g 承重"])
    entries.append(["35 g 飞重目标", "0.343 / 0.412 N", "分列平飞承重与含 20% 余量的筛选线"])
    y = grid(c, entries, [185, 96, BODY_W - 281], y, 9.4, 13.0)
    y = para(c, "旧连体翼的结果仅作比较。本次假定前后翼根同步、两片扭转可不同。模型尚未计入前后翼尾流干扰、实际柔性和整机配平，因此只用于筛选。", y) - 11
    y = section(c, "下一次试验要记录什么", y)
    y = para(c, "每片都标记根部和翼尖。先用手扫掠整段，检查前后翼偏转、回弹和最小间隙。再测同侧前后翼的带载摆幅、扭转和相位。四翼装齐后，在同一来流和姿态下测承重、净推进与俯仰力矩。", y) - 11
    source = "　·　".join([
        link("仿生 AirPulse 实验", "https://arxiv.org/html/2602.06811v1"),
        link("蝴蝶拍翼力实测", "https://pmc.ncbi.nlm.nih.gov/articles/PMC7879755/"),
        link("准定常条带建模", "https://arxiv.org/html/2302.09602v2"),
    ])
    para(c, source, y, text_style=style(9.2, 14.0, DIM), markup=True)
    c.showPage()


def main():
    with (HERE / "taobao-purchase-r02.csv").open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    board = json.loads((BOARD / "electrical-checks.json").read_text())
    topology = json.loads((BOARD / "eda/native-validation.json").read_text())
    geometry = json.loads((HERE / "four-wing-r02.json").read_text())
    import io
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4, pageCompression=1)
    c.setTitle("仿生蝴蝶 R02 四片独立翼采购与制作总册")
    c.setAuthor(AUTHOR)
    draw_report(c, rows, board, topology, geometry)
    c.save()
    buffer.seek(0)
    writer = PdfWriter()
    base = PdfReader(buffer)
    wing = PdfReader(PDF_DIR / "butterfly-r02-four-wing-templates-a3.pdf")
    if len(base.pages) != 7 or len(wing.pages) != 2:
        raise RuntimeError("Unexpected PDF page counts")
    for page_obj in [*base.pages, *wing.pages]:
        writer.add_page(page_obj)
    writer.add_metadata({"/Title": "仿生蝴蝶 R02 四片独立翼采购与制作总册",
                         "/Author": AUTHOR, "/Subject": "3000元分批采购、MB0.3原理图及翼图"})
    with TARGET.open("wb") as handle:
        writer.write(handle)
    print(TARGET)


if __name__ == "__main__":
    main()
