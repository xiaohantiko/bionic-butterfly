"""Build the two Chinese project documents from reviewed Markdown and design data."""
from pathlib import Path
from collections import OrderedDict
from datetime import datetime, timezone
import json
import os
import re

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT

ROOT = Path(__file__).resolve().parents[4]
BASE = ROOT / 'output/butterfly-v3-flight'
WORK = BASE / 'documents'
OUT = ROOT / 'output/docx'
FONT = 'Arial Unicode MS'
WIDTH = 7.0
VERSION = '1.1'
AUTHOR = '赵栩晗'

SOURCES = [
 ('S01', 'ST STM32F411 数据手册 DS10314', 'https://www.st.com/resource/en/datasheet/stm32f411ce.pdf', '封装引脚 电源 VCAP 时钟和电气条件'),
 ('S02', 'ST STM32F411 参考手册 RM0383', 'https://www.st.com/resource/en/reference_manual/dm00119316-stm32f411xce-advanced-armbased-32bit-mcus-stmicroelectronics.pdf', '时钟树 USART SPI 定时器和复位行为'),
 ('S03', 'ST LSM6DSO 数据手册', 'https://www.st.com/resource/en/datasheet/lsm6dso.pdf', 'IMU供电 SPI及辅助接口'),
 ('S04', 'TI TPS62160 系列数据手册', 'https://www.ti.com/lit/ds/symlink/tps62160.pdf', '包含固定5V的TPS62163 降压和布局条件'),
 ('S05', 'TI TLV755P 数据手册', 'https://www.ti.com/lit/ds/symlink/tlv755p.pdf', '3.3V LDO条件'),
 ('S06', 'TI TPS22810 数据手册', 'https://www.ti.com/lit/ds/symlink/tps22810.pdf', '负载开关和额定条件'),
 ('S07', 'TI INA180 数据手册', 'https://www.ti.com/lit/ds/symlink/ina180.pdf', '电流测量增益 共模和输出范围'),
 ('S08', 'TI SN74AHCT1G125 数据手册', 'https://www.ti.com/lit/ds/symlink/sn74ahct1g125.pdf', '5V缓冲器 输入与许可电平'),
 ('S09', 'TI SN74LVC1G06 数据手册', 'https://www.ti.com/lit/ds/symlink/sn74lvc1g06.pdf', '开漏反相器 输出和掉电条件'),
 ('S10', 'ExpressLRS 串口接收机配置说明', 'https://www.expresslrs.org/quick-start/receivers/configuring-fc/', 'CRSF串口协议与飞控连接配置'),
 ('S11', 'Happymodel EP1 EP2 TCXO 接收机厂家页面', 'https://www.happymodel.cn/index.php/2022/11/07/2-4g-elrs-ep1-ep2-ep1dual-tcxo-receiver/', 'EP2候选身份 供电和接口'),
 ('S12', 'Raspberry Pi Pico 2 官方产品页', 'https://www.raspberrypi.com/products/raspberry-pi-pico-2/', '地面控制板身份与硬件资料入口'),
 ('S13', 'MicroPython Pico 2 固件与 mpremote 文档', 'https://micropython.org/download/RPI_PICO2/', '下载Pico 2固件 文件通过mpremote等方法上传'),
 ('S14', 'AirPulse 扑翼平台预印本', 'https://arxiv.org/html/2602.06811v1', '执行器应用和扑翼控制研究 不是本项目实测或厂家额定值'),
 ('S15', 'Festo eMotionButterflies 官方项目', 'https://www.festo.com/us/en/e/about-festo/research-and-development/bionic-learning-network/bionic-flying-objects/emotionbutterflies-id_33454', '仿生翼控制及外部定位的研究参照'),
 ('S16', 'TU Delft DelFly 官方项目', 'https://www.delfly.nl/', '扑翼机构和控制研究参照'),
 ('S17', 'KST X06 V6.0 署名技术规格书', 'https://cdn.shopify.com/s/files/1/0570/1766/3541/files/X06_V6.0_Technical_Specifcation.pdf?v=1700472290', '候选版本 电压 重量 尺寸及速度 输入帧率仍需解释'),
 ('S18', 'Tektronix 电源电压测量探测技术', 'https://www.tek.com/en/documents/application-note/probing-techniques-accurate-voltage-measurements-power-converters-oscillos', '单端探头地参考 浮动节点与差分测量'),
 ('S19', 'SIGLENT SPD3303X 官方规格', 'https://siglentna.com/product/spd3303x/', '双路可调输出及型号条件'),
 ('S20', 'RIGOL DHO800 官方数据手册', 'https://download.rigol.com/cn/Manual/Digital%20Oscilloscope/DHO900%26800/DHO800_DataSheet_CN.pdf', 'DHO804带宽 通道及标准探头配置'),
 ('S21', 'UNI-T UT61E+ 官方产品资料', 'https://meters.uni-trend.com.cn/content/1301.html', '万用表型号及测量功能'),
 ('S22', 'HAKKO FX-888DX 官方规格', 'https://www.hakko.com/english/products/hakko_fx888dx_spec.html', '地区电源版本 FX-8801手柄及焊台规格'),
 ('S23', 'HAKKO FX-888DX 兼容烙铁头', 'https://www.hakko.com/english/products/hakko_fx888dx_tips.html', 'T18-D16及T18-D24兼容关系'),
 ('S24', 'Bambu Studio 官方打印配置', 'https://github.com/bambulab/BambuStudio/tree/master/resources/profiles/BBL', 'H2C打印机 喷嘴和工艺预设 本项目工艺改值另列'),
 ('S25', 'TI SN74AHCT125 数据手册', 'https://www.ti.com/lit/ds/symlink/sn74ahct125.pdf', '地面PDIP14缓冲器及4.5至5.5V工作电源'),
 ('S26', 'Nexperia 74HC HCT132 数据手册', 'https://assets.nexperia.com/documents/data-sheet/74HC_HCT132.pdf', '地面74HCT132D的供电 输入门限与钳位条件'),
]

def node(tag, **attrs):
    e = OxmlElement(tag)
    for k, v in attrs.items():
        e.set(qn('w:'+k), str(v))
    return e

def set_font(style, size, bold=False, color='000000'):
    style.font.name = FONT
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.italic = False
    style.font.color.rgb = RGBColor.from_string(color)
    rpr=style.element.get_or_add_rPr()
    rf=rpr.find(qn('w:rFonts'))
    if rf is None: rf=node('w:rFonts'); rpr.insert(0,rf)
    for k in ('ascii','hAnsi','eastAsia','cs'): rf.set(qn('w:'+k),FONT)
    for attr in ('asciiTheme','hAnsiTheme','eastAsiaTheme','cstheme'):
        rf.attrib.pop(qn('w:'+attr),None)
    for old in list(rpr.findall(qn('w:szCs'))):rpr.remove(old)
    rpr.append(node('w:szCs',val=int(size*2)))
    rpr.append(node('w:lang',val='zh-CN',eastAsia='zh-CN'))

def hyperlink(p, label, target):
    h=OxmlElement('w:hyperlink'); h.set(qn('r:id'),p.part.relate_to(target,RT.HYPERLINK,is_external=True))
    r=OxmlElement('w:r'); rp=OxmlElement('w:rPr')
    rp.append(node('w:color',val='244F70'))
    rf=node('w:rFonts',ascii=FONT,hAnsi=FONT,eastAsia=FONT);rp.append(rf)
    r.append(rp);t=OxmlElement('w:t');t.text=label;r.append(t);h.append(r);p._p.append(h)

def inline(p, text):
    parts=re.split(r'(\[[^\]]+\]\([^\)]+\)|\*\*[^*]+\*\*|`[^`]+`)',text)
    for s in parts:
        if not s:continue
        m=re.fullmatch(r'\[([^\]]+)\]\(([^\)]+)\)',s)
        if m: hyperlink(p,m[1],m[2])
        elif s.startswith('**'): p.add_run(s[2:-2]).bold=True
        elif s.startswith('`'):
            r=p.add_run(s[1:-1]);r.font.name='Consolas';r.font.size=Pt(10)
        else:p.add_run(s)

def body(doc,text,style=None):
    p=doc.add_paragraph(style=style);inline(p,text);return p

def table(doc, rows, widths=None, font_size=10.2, keep_together=None):
    n=len(rows[0]); widths=widths or [WIDTH/n]*n
    keep_together=len(rows)<=7 if keep_together is None else keep_together
    if keep_together and doc.paragraphs:
        doc.paragraphs[-1].paragraph_format.keep_with_next=True
    t=doc.add_table(rows=1, cols=n);t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
    for c,w in zip(t.columns,widths):c.width=Inches(w)
    tp=t._tbl.tblPr
    borders=node('w:tblBorders')
    for edge in ('top','left','bottom','right','insideH','insideV'):borders.append(node('w:'+edge,val='single',sz='4',color='D9D9D9'))
    tp.append(borders)
    margins=node('w:tblCellMar')
    for edge,val in [('top',85),('bottom',85),('left',90),('right',90)]:margins.append(node('w:'+edge,w=val,type='dxa'))
    tp.append(margins)
    for i,row in enumerate(rows):
        cells=t.rows[0].cells if i==0 else t.add_row().cells
        tr=t.rows[i]._tr.get_or_add_trPr();tr.append(node('w:cantSplit'))
        if i==0:tr.append(node('w:tblHeader'))
        for j,(c,txt,w) in enumerate(zip(cells,row,widths)):
            c.width=Inches(w);c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            c._tc.get_or_add_tcPr().append(node('w:shd',fill='203E55' if i==0 else ('F0F5F8' if i%2==0 else 'FFFFFF')))
            p=c.paragraphs[0];p.paragraph_format.space_after=Pt(0);p.paragraph_format.space_before=Pt(0)
            p.paragraph_format.line_spacing=1.12
            p.paragraph_format.keep_with_next=keep_together and i<len(rows)-1
            p.alignment=WD_ALIGN_PARAGRAPH.CENTER if (len(txt)<=6 and j==0) or (w<0.8) else WD_ALIGN_PARAGRAPH.LEFT
            inline(p,txt)
            for r in p.runs:
                r.font.size=Pt(font_size);r.font.color.rgb=RGBColor.from_string('FFFFFF' if i==0 else '000000');r.bold=(i==0)
    p=doc.add_paragraph();p.paragraph_format.space_after=Pt(2);p.paragraph_format.space_before=Pt(0);p.paragraph_format.line_spacing=Pt(3);p.add_run().font.size=Pt(3)
    return t

def field(p, instruction):
    r=p.add_run();r._r.append(node('w:fldChar',fldCharType='begin'))
    tx=OxmlElement('w:instrText');tx.set(qn('xml:space'),'preserve');tx.text=' '+instruction+' ';r._r.append(tx)
    r._r.append(node('w:fldChar',fldCharType='end'))

def setup(kind):
    d=Document(); sec=d.sections[0]
    sec.page_width=Inches(8.5);sec.page_height=Inches(11)
    sec.top_margin=Inches(.72);sec.bottom_margin=Inches(.68);sec.left_margin=sec.right_margin=Inches(.75)
    sec.header_distance=sec.footer_distance=Inches(.3)
    styles=d.styles
    for pp in styles.element.iter(qn('w:pBdr')):pp.getparent().remove(pp)
    set_font(styles['Normal'],11)
    styles['Normal'].element.get_or_add_pPr().append(node('w:wordWrap',val='0'))
    f=styles['Normal'].paragraph_format;f.space_after=Pt(7);f.line_spacing=1.23;f.widow_control=True
    for name,sz in [('Title',24),('Subtitle',10.5),('Heading 1',15),('Heading 2',12),('Heading 3',11)]:
        set_font(styles[name],sz,name not in ('Subtitle',))
        pf=styles[name].paragraph_format;pf.space_before=Pt(13 if name.startswith('Heading') else 0);pf.space_after=Pt(7);pf.keep_with_next=True
    for name in ['Caption','Header','Footer']:
        set_font(styles[name],9)
        styles[name].paragraph_format.space_after=Pt(4)
    set_font(styles['Hyperlink'] if 'Hyperlink' in styles else styles.add_style('Hyperlink',2),11,color='244F70')
    hp=sec.header.paragraphs[0];hp.text='仿生扑翼蝴蝶  '+('白皮书' if kind=='whitepaper' else '工程与操作说明');hp.style=styles['Header']
    fp=sec.footer.paragraphs[0];fp.style=styles['Footer'];fp.alignment=WD_ALIGN_PARAGRAPH.RIGHT
    fp.add_run(f'{AUTHOR}   文档 {VERSION}   2026年9月8日     ');field(fp,'PAGE');fp.add_run(' / ');field(fp,'NUMPAGES')
    d.core_properties.author=AUTHOR
    d.core_properties.last_modified_by=AUTHOR
    d.core_properties.version=VERSION
    d.core_properties.created=datetime.now(timezone.utc)
    d.core_properties.modified=d.core_properties.created
    d.core_properties.subject='自研主板与遥控扑翼飞行的研发和样机验证'
    d.core_properties.keywords='仿生蝴蝶 扑翼 自研主板 遥控 工程验证'
    return d

def figure(doc,name,caption,equation=False):
    path=WORK/'assets'/ (('equation-' if equation else '')+name.replace('_','-')+'.png')
    sizes={'wing_loading':1.75,'flapping':5.6,'torque':6.5,'similarity':5.7,'energy':5.9}
    if equation:
        metadata=WORK/'assets/equation-widths.json'
        if metadata.exists():
            for k,v in json.loads(metadata.read_text()).items():sizes[k.replace('-','_')]=v['insert_width_in']
    p=doc.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before=Pt(6);p.paragraph_format.space_after=Pt(4);p.paragraph_format.keep_with_next=True
    s=p.add_run().add_picture(str(path),width=Inches(sizes[name] if equation else 6.95))
    s._inline.docPr.set('descr',caption)
    cp=doc.add_paragraph(caption,style='Caption');cp.alignment=WD_ALIGN_PARAGRAPH.CENTER
    cp.paragraph_format.keep_with_next=False

def week_plan(doc):
    rows=[['日期','共同工作重点','当天应保存的成果'],
      ['9月8日\n周二','补齐测量与焊接工具 核对执行器\nH2C首件切片 成都交期核对','逐项选型表 缺项清单\n预算暂不设上限'],
      ['9月9日\n周三','打印孔槽试件和夹具\n断开动力准备USB控制与接线','实测尺寸 切片设置\n禁能配置和线路核对'],
      ['9月10日\n周四','到货后检查静态电源与禁能\n补齐独立动态验收流程后测波形','实物版本与电平记录\n动态验收缺项或实测记录'],
      ['9月11日\n周五','重复无翼测试 制作编号翼组\n称重并断电检查完整扫掠','翼组质量 轴线和间隙\n允许测试范围'],
      ['9月12日\n周六','通过前序条件后做单翼短测\n同条件至少三次独立记录','每次3至10秒原始视频\n实际运动 电流 温度'],
      ['9月13日\n周日','按真实完成程度验收\n整理失败点并更新下一轮设计','实物状态与完整数据包\n主板和机构修改输入']]
    table(doc,rows,[.9,3.55,2.55])
    body(doc,'以上为条件性排期。关键件到位、首次动态验收入口补齐并验证、前序检查合格后才进入动作试验。交付配置保持禁能，不能为赶日期修改confirmed绕过验收。重复短测应记录间隔与冷却条件；没有带翼通电和测量证据时，周末成果应称为夹具准备、静态逻辑台架或无翼台架。')

def bom(doc):
    data=json.loads((BASE/'mainboard/design.json').read_text())
    groups=OrderedDict()
    for c in data['components']:
        k=(c['value'],c.get('footprint_candidate','未定'))
        groups.setdefault(k,[]).append(c['ref'])
    translates={
      '2S battery + mid sense':'2S电池与中点测量接口', 'BAT_RAW test':'BAT_RAW测试点','5V test':'5V测试点','3V3 test':'3V3测试点','GND test':'GND测试点',
      'BOOT0 service pads':'BOOT0维护焊盘','8MHz quartz CL=8pF candidate':'8MHz晶体 CL=8pF 候选','SWD + reset':'SWD与复位接口','Independent log UART':'独立日志串口',
      'ELRS receiver - board view':'ELRS接收机接口 主板视角','Future feedback test pads':'预留反馈测试焊盘','Matched actuator power input':'匹配的执行器动力输入','Left position servo':'左位置舵机接口','Right position servo':'右位置舵机接口',
      '2.2uH power inductor':'2.2µH功率电感 型号未定','12pF C0G provisional':'12pF C0G 暂定','100R pulse-rated TBD':'100Ω 脉冲额定待定','10mOhm 1% >=0.25W':'10mΩ 1% ≥0.25W',
    }
    fs={'Direct solder pads; geometry TBD':'直焊焊盘 尺寸待定','UFQFPN-48 7x7mm + EP; EP mapping not yet bound':'UFQFPN48 7×7mm\nEP映射未绑定','WSON-8 DSG 2x2 mm; EP numbering to verify':'WSON8 DSG 2×2mm\nEP编号待核','WSON-6 DRV 2x2 mm + EP':'WSON6 DRV 2×2mm\n+ EP','2016 4-pad candidate; exact part unselected':'2016四焊盘候选\n准确型号未定','TBD':'待定'}
    rows=[['位号','器件或参数','候选封装','数量']]
    for (value,foot),refs in groups.items():
        val=translates.get(value,value).replace('uF','µF').replace('nF','nF')
        rows.append([', '.join(refs),val,fs.get(foot,foot),str(len(refs))])
    table(doc,rows,[1.85,2.7,1.85,.6],10)
    body(doc,f'本表共{len(groups)}组，对应{len(data["components"])}个元件及接口。C、R等通用参数仍需映射为可采购的准确制造料号；上表汇总不替代逐脚连接表、实际封装与降额复核。')

def interfaces(doc):
    data=json.loads((BASE/'mainboard/design.json').read_text())
    notes={'J1':'BAT_MID只测量 不作为地','JP1':'维护时接3V3进入系统引导 不是常态连接','J2':'3V3是目标参考 连接前核对下载器供电方式','J3':'3.3V日志UART TX/RX交叉连接','J4':'EP2 TX接CRSF_RX EP2 RX接CRSF_TX','J5':'3.3V逻辑预留 无供电脚 未集成传感器','J6':'独立匹配动力 与BAT_RAW未自动连接','J7':'执行器电压及5V信号兼容仍待确认','J8':'与左侧同帧周期 脉宽可独立设置'}
    rows=[['接口','引脚顺序','连接约束']]
    for c in data['components']:
        if c['ref'] in notes:
            rows.append([c['ref'],'\n'.join(p['number']+'  '+str(p['net']) for p in c['pins']),notes[c['ref']]])
    table(doc,rows,[.6,2.6,3.8])

def sources(doc):
    body(doc,'技术参数优先追溯至器件厂家资料和项目官方说明。论文用于研究参照，不作为厂家电气额定值。网页及数据手册可能更新，实际采购与制造前须复核准确修订；本报告没有依据网页推定当地库存或到货日期。')
    for code,title,url,note in SOURCES:
        p=doc.add_paragraph();p.paragraph_format.space_after=Pt(6)
        p.add_run('['+code+'] ').bold=True;hyperlink(p,title,url);p.add_run('。'+note+'。')
        if code=='S13':
            p.add_run(' 配套：');hyperlink(p,'mpremote 1.29 文件上传说明','https://docs.micropython.org/en/v1.29.0/reference/mpremote.html')
    body(doc,'本地证据索引对应本项目文件夹 output/butterfly-v3-flight。以下链接用于在原工作区核对；转发本文时，应同时提供相应工程文件。')
    local=[
     ('L01','主板说明与结构化电路','mainboard/README.md','design.json、validation.json与eda目录中的native-validation.json、app-import-validation.json分别保存设计、回读和导入证据。'),
     ('L02','地面单翼试验台制作包','bench/README.md','parts.md、electronics/wiring.md、firmware、host、validation和cad目录保存接线、程序和既有检查记录。'),
     ('L03','独立执行器候选复核','research/independent-actuator-candidates.md','保存蓝箭和KST候选资料及待确认事项。'),
     ('L04','主控引脚和电源复核','mainboard/research/mcu-pin-review.md','同目录power-pin-review.md补充供电、封装和失电条件复核。'),
     ('L05','本轮主板功能与制造审查','mainboard/research/functional-manufacturing-audit-2026-09-08.md','同目录functional-mcu-audit-2026-09-08.md及functional-power-audit-2026-09-08.md记录时钟、接口与电源边界；仍无实物测试。')]
    for code,title,path,note in local:
        target = Path(os.path.relpath(BASE / path, OUT)).as_posix()
        p=doc.add_paragraph();p.add_run('['+code+'] ').bold=True;hyperlink(p,title,target);p.add_run('。'+path+'。'+note)
    body(doc,'报告中的工程图为本项目原创架构示意，表达当前设计与计划。它们不代表已完成装配、测得气动力或通过自由飞行验收。')

def choose_width(rows):
    h=rows[0]
    if h==['编号','需求','本阶段验收方法','当前状态']:return [.6,1.8,2.75,1.85]
    if len(h)==2:return [2.1,4.9]
    if len(h)==3:
        if h[0] in ['资源','位号']:return [1.0,2.6,3.4]
        if h[0]=='准备项':return [2.65,.9,3.45]
        if h[0]=='阶段':return [1.2,3.4,2.4]
        return [1.6,2.65,2.75]
    if len(h)==4:return [1.65,1.8,2.15,1.4]

def parse(doc,text,kind):
    lines=text.splitlines();i=0
    while i<len(lines):
        line=lines[i].strip()
        if not line:i+=1;continue
        if line.startswith('# '):
            title=line[2:];doc.add_paragraph(title,style='Title');doc.core_properties.title=title
            i+=1;continue
        if line.startswith(('文档版本','署名')):
            body(doc,line,style='Subtitle');i+=1;continue
        if line.startswith('##'):
            level=len(line)-len(line.lstrip('#'))-1
            title=line.lstrip('#').strip()
            doc.add_paragraph(title,style='Heading '+str(level));i+=1;continue
        m=re.fullmatch(r'\{\{(figure|equation):([^|]+)\|(.+)\}\}',line)
        if m:figure(doc,m[2],m[3],m[1]=='equation');i+=1;continue
        callbacks={'{{week_plan}}':week_plan,'{{bom}}':bom,'{{interfaces}}':interfaces,'{{sources}}':sources}
        if line in callbacks:callbacks[line](doc);i+=1;continue
        if line.startswith('|'):
            rows=[]
            while i<len(lines) and lines[i].strip().startswith('|'):
                row=[s.strip() for s in lines[i].strip().strip('|').split('|')]
                if not all(re.fullmatch(r'[:\- ]+',s) for s in row): rows.append(row)
                i+=1
            table(doc,rows,choose_width(rows),keep_together=False if rows[0][0]=='检查阶段' else None);continue
        if line.startswith('```'):
            i+=1;code=[]
            while i<len(lines) and not lines[i].startswith('```'):code.append(lines[i]);i+=1
            p=doc.add_paragraph();p.paragraph_format.space_before=Pt(5);p.paragraph_format.space_after=Pt(9)
            r=p.add_run('\n'.join(code));r.font.name='Consolas';r.font.size=Pt(9.5)
            i+=1;continue
        body(doc,line);i+=1

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    for kind,src,filename in [('whitepaper','whitepaper-content.md','butterfly-whitepaper-v1-1.docx'),('engineering','engineering-report-content.md','butterfly-engineering-operations-v1-1.docx')]:
        d=setup(kind);parse(d,(WORK/'source'/src).read_text(),kind)
        p=OUT/filename;d.save(p);print(str(p))

if __name__=='__main__':main()
