"""Build the current Chinese core-parts list as a compact, editable Word document."""
from pathlib import Path
from datetime import datetime, timezone
import json

from docx import Document
from docx.shared import Mm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / 'output/docx/butterfly-core-parts-v1-0.docx'
AUTHOR = '赵栩晗'
FONT = 'Arial Unicode MS'
INK = '000000'
BLUE = '24455B'
SOURCES = [
    ('S1', 'KST A06 V6.0 原厂产品页和规格书入口', 'https://kstservos.com/collections/new-arrivals/products/a06-v6-0-coreless-metal-gear-micro-servo-2-4kgf-cm-0-06sec-60-for-f3k-gliders'),
    ('S2', 'Mylar A PET 12 至 75 微米原厂数据表', 'https://mylar.com/wp-content/uploads/2025/08/mylar_a_12-75_micron_made_in_usa-1.pdf'),
    ('S3', 'Easy Composites 0.5 毫米碳纤维杆', 'https://www.easycomposites.co.uk/0-5mm-carbon-fibre-rod'),
    ('S4', 'Easy Composites 0.8 毫米碳纤维杆', 'https://www.easycomposites.co.uk/0-8mm-carbon-fibre-rod'),
    ('S5', 'Easy Composites 1.0 毫米碳纤维杆', 'https://www.easycomposites.co.uk/1mm-carbon-fibre-rod'),
    ('S6', 'Henkel LOCTITE 406 原厂产品说明', 'https://next.henkel-adhesives.com/uk/en/products/industrial-adhesives/central-pdp.html/loctite-406/BP000000153530/variation/1919335.html'),
    ('S7', 'ST STM32F411CE 主控产品资料', 'https://www.st.com/en/microcontrollers-microprocessors/stm32f411ce.html'),
    ('S8', 'ST LSM6DSO 姿态传感器产品资料', 'https://www.st.com/en/mems-and-sensors/lsm6dso.html'),
    ('S9', 'Happymodel EP2 TCXO 接收机产品资料', 'https://www.happymodel.cn/index.php/2022/11/07/2-4g-elrs-ep1-ep2-ep1dual-tcxo-receiver/'),
    ('S10', 'TI BQ25887 两节电池升压充电候选', 'https://www.ti.com/product/BQ25887'),
    ('S11', 'AirPulse 论文材料与方法 研究参照', 'https://arxiv.org/html/2602.06811v1'),
]

def element(tag, **attrs):
    e = OxmlElement('w:' + tag)
    for k, v in attrs.items():
        e.set(qn('w:' + k), str(v))
    return e

def font(obj, size, bold=False, color=INK):
    obj.font.name = FONT
    obj.font.size = Pt(size)
    obj.font.bold = bold
    obj.font.italic = False
    obj.font.color.rgb = RGBColor.from_string(color)
    rpr = obj.element.get_or_add_rPr() if hasattr(obj, 'element') else obj._element.get_or_add_rPr()
    rf = rpr.find(qn('w:rFonts'))
    if rf is None:
        rf = element('rFonts')
        rpr.insert(0, rf)
    for key in ('ascii', 'hAnsi', 'eastAsia', 'cs'):
        rf.set(qn('w:' + key), FONT)
    for key in ('asciiTheme', 'hAnsiTheme', 'eastAsiaTheme', 'cstheme'):
        rf.attrib.pop(qn('w:' + key), None)

def p(doc, text='', style=None, bold_lead=None):
    para = doc.add_paragraph(style=style)
    if bold_lead and text.startswith(bold_lead):
        para.add_run(bold_lead).bold = True
        para.add_run(text[len(bold_lead):])
    else:
        para.add_run(text)
    return para

def link(para, label, url):
    h = OxmlElement('w:hyperlink')
    h.set(qn('r:id'), para.part.relate_to(url, RT.HYPERLINK, is_external=True))
    run = OxmlElement('w:r')
    rp = element('rPr')
    rp.append(element('rFonts', ascii=FONT, hAnsi=FONT, eastAsia=FONT))
    rp.append(element('color', val=BLUE))
    rp.append(element('sz', val='19'))
    run.append(rp)
    text = OxmlElement('w:t')
    text.text = label
    run.append(text)
    h.append(run)
    para._p.append(h)

def table(doc, headers, rows, widths, size=10.2, center_cols=()):
    t = doc.add_table(rows=1, cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for column, width in zip(t.columns, widths):
        column.width = Mm(width)
    borders = element('tblBorders')
    for edge in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        borders.append(element(edge, val='single', sz=4, color='D9D9D9'))
    t._tbl.tblPr.append(borders)
    mar = element('tblCellMar')
    for side, value in [('top', 100), ('bottom', 100), ('left', 105), ('right', 105)]:
        mar.append(element(side, w=value, type='dxa'))
    t._tbl.tblPr.append(mar)
    for i, values in enumerate([headers] + rows):
        row = t.rows[0] if i == 0 else t.add_row()
        trpr = row._tr.get_or_add_trPr()
        trpr.append(element('cantSplit'))
        if i == 0:
            trpr.append(element('tblHeader'))
        for j, (cell, text, width) in enumerate(zip(row.cells, values, widths)):
            cell.width = Mm(width)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            cell._tc.get_or_add_tcPr().append(element('shd', fill=BLUE if i == 0 else ('F2F5F7' if i % 2 == 0 else 'FFFFFF')))
            para = cell.paragraphs[0]
            para.paragraph_format.space_before = Pt(0)
            para.paragraph_format.space_after = Pt(0)
            para.paragraph_format.line_spacing = 1.1
            para.paragraph_format.keep_with_next = i == 0
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER if j in center_cols or i == 0 else WD_ALIGN_PARAGRAPH.LEFT
            run = para.add_run(text)
            font(run, size, bold=i == 0, color='FFFFFF' if i == 0 else INK)
    spacer = p(doc)
    spacer.paragraph_format.space_after = Pt(2)
    spacer.paragraph_format.line_spacing = Pt(3)
    return t

def field(para, code):
    run = para.add_run()
    run._r.append(element('fldChar', fldCharType='begin'))
    instr = OxmlElement('w:instrText')
    instr.text = code
    run._r.append(instr)
    run._r.append(element('fldChar', fldCharType='end'))

def build():
    d = Document()
    sec = d.sections[0]
    sec.page_width, sec.page_height = Mm(210), Mm(297)
    sec.left_margin = sec.right_margin = Mm(19)
    sec.top_margin = Mm(19)
    sec.bottom_margin = Mm(18)
    sec.header_distance = sec.footer_distance = Mm(8)
    for border in list(d.styles.element.iter(qn('w:pBdr'))):
        border.getparent().remove(border)
    for name, size, bold in [('Normal', 10.5, False), ('Title', 22, True), ('Subtitle', 10, False), ('Heading 1', 15, True), ('Heading 2', 11.5, True), ('Header', 8.5, False), ('Footer', 8.5, False)]:
        style = d.styles[name]
        font(style, size, bold)
        pf = style.paragraph_format
        pf.space_after = Pt(6)
        pf.line_spacing = 1.18
        pf.widow_control = True
        if name.startswith('Heading') or name in ('Title', 'Subtitle'):
            pf.keep_with_next = True
            pf.space_before = Pt(9 if name.startswith('Heading') else 0)
    hp = sec.header.paragraphs[0]
    hp.text = '仿生蝴蝶研发  /  核心部件清单'
    hp.style = d.styles['Header']
    fp = sec.footer.paragraphs[0]
    fp.style = d.styles['Footer']
    fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    fp.add_run('赵栩晗   2026年9月8日   v1.0     ')
    field(fp, 'PAGE')
    fp.add_run(' / ')
    field(fp, 'NUMPAGES')
    cp = d.core_properties
    cp.title = '仿生蝴蝶核心部件清单'
    cp.subject = '核心样品备料 主板设计用料与采购核对'
    cp.author = cp.last_modified_by = AUTHOR
    cp.version = '1.0'
    cp.keywords = '仿生蝴蝶 核心部件 舵机 PET 碳纤维 USB-C'
    cp.created = cp.modified = datetime.now(timezone.utc)

    p(d, '仿生蝴蝶核心部件清单', 'Title')
    p(d, '署名 赵栩晗    版本 1.0    2026年9月8日', 'Subtitle')
    p(d, '本轮先准备扑翼驱动和翼材样品，同步完善自研主板。实验台在核心样件确定后搭建。本清单用于备料和型号核对，尚未下单，成都交期未确认。')
    p(d, '首批驱动与翼材样品', 'Heading 1')
    p(d, '下表是首轮备料量。薄膜、碳杆和胶将用于多次试制，数量不等于一只蝴蝶的成品用量。', bold_lead='下表是首轮备料量。')
    rows = [
        ['扑翼舵机', 'KST A06 V6.0\n标准安装耳宽压版\nSKU BR0023.0262  [S1]', '2只', '左右机构开发样品\n保留原线、插头和舵盘'],
        ['轻翼膜', 'Mylar A PET\n12 μm = 0.012 mm\n500 × 1000 mm  [S2]', '1张', '透明、无背胶\n无离型硅涂层'],
        ['对照翼膜', 'Mylar A PET\n23 μm = 0.023 mm\n500 × 1000 mm  [S2]', '1张', '与薄膜样料对照\n比较加工性和柔性'],
        ['细碳杆', 'φ0.5 mm × 1000 mm\n参考型号 CFROD-05-1  [S3]', '5根', '细翼脉试制'],
        ['中碳杆', 'φ0.8 mm × 1000 mm\n参考型号 CFROD-08-1  [S4]', '5根', '前缘和轮廓试制'],
        ['粗碳杆', 'φ1.0 mm × 1000 mm\n参考型号 CFROD-1-1  [S5]', '5根', '主梁试制'],
        ['粘接样品', 'LOCTITE 406\n20 g小包装  [S6]', '1瓶', '仅用于粘接小样筛选\n成翼工艺尚未验证'],
    ]
    table(d, ['部件', '准确型号或样料规格', '数量', '用途和要求'], rows, [23, 73, 17, 59], center_cols=(2,))
    p(d, '材料统一要求：两种薄膜均透明、无背胶、无离型硅涂层。碳杆采用单向拉挤、环氧树脂基实心杆。CFROD为Easy Composites参考料号；国内同规格材料记录实际品牌、料号和批次。', bold_lead='材料统一要求：')
    p(d, '驱动状态：A06是机构开发样品，两只标称共14 g，尚未定为最终飞行动力。翼展、翼形、胶量与电池需结合负载和整机质量确定。', bold_lead='驱动状态：')

    d.add_page_break()
    p(d, '主板与机载电源用料', 'Heading 1')
    p(d, '主板继续沿用已选主控和姿态传感器。板上芯片随审核后的贴片装配清单统一配料；以下是核心设计用料摘要，不是完整制造BOM。')
    board = [
        ['主控', 'STM32F411CEU6  [S7]', '1颗/板', '沿用\n遥控解码与控制运算'],
        ['姿态传感', 'LSM6DSOTR  [S8]', '1颗/板', '沿用\n通过SPI连接主控'],
        ['遥控接收', 'ELRS 2.4 GHz\nEP2 TCXO候选  [S9]', '1只/机', '候选\n版本、供电与串口待核对'],
        ['充电接口', '机载USB-C母座\n按5 V纯充电输入评估', '1个/机', '功能要求确定\n插座与保护料号待选'],
        ['充电管理', 'BQ25887候选  [S10]\n配套均衡与温度检测', '待定', '按电池规格决定\n还需完整电池保护'],
        ['机载电池', '普通2S锂聚合物方案候选\n容量和准确型号待定', '1组/机', '按驱动耗电、充电参数\n和整机质量选择'],
        ['动力电源', '驱动供电、开关、保护\n及电流测量支路', '待定', '按实际负载确定额定值\n下一版电路落实'],
    ]
    table(d, ['模块', '型号或设计方向', '单机数量', '当前状态'], board, [24, 65, 24, 59], center_cols=(2,))
    p(d, '充电时的产品行为', 'Heading 2')
    p(d, '电池留在机内，通过Type-C接口充电。充电插座VBUS有效时，硬件同时关闭扑翼动力和PWM输出；拔线后需要重新解锁。充电电流和充电时间待电池型号确定。')
    p(d, '电路版本说明', 'Heading 2')
    p(d, '当前EDA基线为MB0.2，尚未加入充电电路，也没有完整的真实封装、PCB布线和制造文件。ACT_IN仍为独立动力输入；不能把这份清单当作已完成的充电版主板或制造放行文件。')
    p(d, '核心部件推进顺序', 'Heading 2')
    p(d, '先核对驱动和材料的版本与交期，再按真实舵盘和翼材设计翼根、翼廓及翼脉。主板电源与Type-C充电电路同步完善；核心样件具备后，再安排固定装置与无翼、带翼测试。')

    d.add_page_break()
    p(d, '采购核对与来源', 'Heading 1')
    p(d, '下单前核对', 'Heading 2')
    checks = [
        '舵机选A06 V6.0标准安装耳宽压版；核对SKU和实物标签，区分A06 LV、A06H及A06N，保留原配附件。',
        '膜厚分别为0.012和0.023 mm，核对无背胶、无离型硅层；碳杆须为实心碳纤维复合材料，记录实际品牌。',
        '让供货页面或订单明确数量、单价、运费与成都到货时间。本清单未确认价格、库存或本周到货承诺。',
    ]
    for i, text in enumerate(checks, 1):
        p(d, f'{i}. {text}')
    p(d, '选型边界', 'Heading 2')
    p(d, 'A06原厂给出的333 Hz是控制输入帧率，不是扑翼频率。规格中的1520 μs与位置表1500 μs存在中位差异，首次无翼检查需确认。2S充电容差可能超过名义8.4 V，动力供电不能据此直接接电池。')
    p(d, 'PET与碳杆路线参考AirPulse材料研究；原论文使用12.5 μm PET，本轮样料为12与23 μm。材料可备料不代表翼面或胶接已经定型，也不构成能飞和续航的保证。[S11]')
    p(d, '原厂资料与研究参照', 'Heading 2')
    p(d, '资料编号对应前文条目。电子版可点击标题打开；资料核查日期为2026年9月8日。', style='Subtitle')
    for sid, title, url in SOURCES:
        para = d.add_paragraph()
        para.paragraph_format.space_after = Pt(3.5)
        para.paragraph_format.line_spacing = 1.08
        run = para.add_run(f'{sid}  ')
        font(run, 9.5, True)
        link(para, title, url)
    p(d, '版本依据：本清单对应项目当前核心部件决定，主板参照MB0.2及USB-C充电补充要求。旧白皮书与操作说明v1.1保留原版；本次未修改EDA工程。', bold_lead='版本依据：')
    OUT.parent.mkdir(parents=True, exist_ok=True)
    d.save(OUT)
    print(json.dumps({'docx': str(OUT), 'author': AUTHOR, 'planned_pages': 3, 'tables': len(d.tables), 'sources': len(SOURCES)}, ensure_ascii=False))

if __name__ == '__main__':
    build()
