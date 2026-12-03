"""Render the Chinese system report from the JSON and CSV evidence beside it."""
import argparse
import csv
import json
import os
import re
import subprocess
from pathlib import Path
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(__doc__)
parser.add_argument('--data', type=Path, default=HERE)
parser.add_argument('--output',type=Path, default=HERE)
args = parser.parse_args()
root, out = args.data, args.output
out.mkdir(exist_ok=True,parents=True)


def source(name):
    return json.loads((root/name).read_text())


e = source('electronics/results.json')
f = source('flight/results.json')
c = source('controls/results.json')
s = source('system/project-checks.json')
k = source('system/coupled-result.json')
radii_before = source('conversion/geometry-before.json')
radii_after = source('conversion/geometry-after.json')
# These two native GUI readings were observed on separate imports with default rules.
first_count, fixed_count = 290, 229
if (root/'easyeda/results.json').exists():
    native = source('easyeda/results.json')
    assert native['baseline']['after_import']['total'] == first_count
    assert native['fixed']['after_import']['total'] == fixed_count


with (root/'system/coupled-panels.csv').open() as stream:
    sample = [row for row in csv.DictReader(stream) if int(row['update_phase_ms'])==0]
g=f['geometry']; loads=f['loaded_motion']; measured=f['measured_hardware_samples']
air=k['cases'][0]; batt=e['MB05_nominal_battery_model']; tests=s['software']['unit_tests']
font='Han'
ttf=os.environ.get('CJK_FONT','/Library/Fonts/Arial Unicode.ttf')
pdfmetrics.registerFont(TTFont(font,ttf))
W,H=620,808
pdf=Canvas(str(out/'report.pdf'),pagesize=(W,H),invariant=True)
pdf.setDateFormatter(lambda *args: "D:20261203225100+08'00'")
pdf.setAuthor('赵栩晗');pdf.setTitle('四翼仿生蝴蝶 | 整项目复测报告')
ink='#163245'; green='#126A60'; red='#A34334'; muted='#4B6572'; blue='#246D99'; light='#C9D8DA'; gold='#956D29'


def label(x,y,txt,size=11,color=ink,family=font,align='left'):
    txt=str(txt); pdf.setFont(family,size);pdf.setFillColor(HexColor(color))
    width=pdfmetrics.stringWidth(txt,family,size)
    start=x if align=='left' else x-width if align=='right' else x-width/2
    assert start>=0 and start+width<=W+.01,(start,width,txt)
    pdf.drawString(start,H-y,txt)


def line(x,y,x1,y1,color=light,w=.7,dash=None):
    pdf.setStrokeColor(HexColor(color));pdf.setLineWidth(w);pdf.setDash(dash or [])
    pdf.line(x,H-y,x1,H-y1);pdf.setDash([])


def box(x,y,w,h,color):
    pdf.setFillColor(HexColor(color));pdf.rect(x,H-y-h,w,h,fill=1,stroke=0)


def para(x,y,txt,width=548,size=11,leading=17,color=ink):
    row=''
    for word in re.findall(r'[A-Za-z0-9_µ/±%.–-]+|.',txt):
        if row and pdfmetrics.stringWidth(row+word,font,size)>width and word not in '，。、；：）%°':
            label(x,y,row.rstrip(),size,color);row=word.lstrip();y+=leading
        else: row+=word
    if row: label(x,y,row,size,color)
    return y


def header(n,subtitle,title):
    box(0,0,W,6,green);label(36,36,'四翼仿生蝴蝶  /  整项目复测报告',11,green)
    label(584,36,'赵栩晗  ·  2026-12-03',10,muted,align='right')
    line(36,49,584,49);label(36,83,title,23);label(36,105,subtitle,10,muted)
    line(36,763,584,763)
    label(36,783,'R02 四片分体翼   /   MB0.5 台架电路   /   实物样本 0',9,muted)
    label(584,783,f'{n} / 3',10,muted,'Helvetica-Bold',align='right')


def section(y,text):
    box(36,y-11,3,13,green);label(47,y,text,14,green)


def table(y,headers,rows,x,widths,rowh=27):
    height_header=24
    box(x,y,sum(widths),height_header,'#E8F1F0')
    for idx,h in enumerate(headers):label(x+7+sum(widths[:idx]),y+16,h,9.6,green)
    y+=height_header
    for i,row in enumerate(rows):
        if i%2==1:box(x,y,sum(widths),rowh,'#F5F7F8')
        for idx,v in enumerate(row):
            assert pdfmetrics.stringWidth(str(v),font,10.5)<widths[idx]-9,(v,widths[idx])
            label(x+7+sum(widths[:idx]),y+17,v,10.5)
        y+=rowh
    return y


header(1,'公开工程 b14b20f 起测  ·  实际编译的台架固件、四翼模型和两种 EDA 工程','双 A06 方案未通过持续平飞筛查')
box(36,124,548,72,'#F8EFEB')
label(49,143,'当前不能送厂或实飞',13,red)
para(49,161,f'六层台架板在 KiCad 原生复测为 0 项。嘉立创专业版默认规则首检 {first_count} 项，修正导入焊盘圆角后，原生复检 {fixed_count} 项。35 g 方案的两组带载模型均未抵消重力，水平净力均朝后。',521,11,16)
section(224,'平飞需要同时承重和维持前进')
label(37,244,'输入工况',10,muted);label(194,244,'平均竖直力（N）',10,muted);label(435,244,'平均净前向力（N）',10,muted)
x0,x1=194,398
def zpos(v):return x0+(x1-x0)*v/.45
def xpos(v):return 435+(573-435)*(v+.08)/.08
for pos,v in [(x0,'0'),(zpos(loads['weight_N']),'35 g 重力')]:label(pos,260,v,8.4,muted)
label(435,260,'后向',8.3,muted);label(573,260,'0',8.3,muted,align='right')
for (y,name,vz,vx) in [(280,'带载翼组 · 2.5 Hz',loads['reference_Fz_N'],loads['reference_net_Fx_N']),(308,'台架固件 → 四翼',air['mean_vertical_N'],air['mean_net_forward_N'])]:
    label(36,y,name,10.5);box(x0,y-11,zpos(vz)-x0,9,green);label(zpos(vz)+4,y-1,f'{vz:.4f}',9.5,green)
    box(xpos(vx),y-11,573-xpos(vx),9,'#C5A59B');label(573,y+9,f'{vx:.4f}',9,red,align='right')
line(zpos(loads['weight_N']),264,zpos(loads['weight_N']),310,gold,1,[3,2]);line(573,264,573,306,muted)
para(36,342,f"35 g 对应 {loads['weight_N']:.4f} N 重力；含 20% 余量时需 {loads['reserve_target_N']:.4f} N。两行分别承受预算重量的 {100*loads['reference_weight_supported_fraction']:.1f}% 和 {100*air['force_weight_ratio']:.1f}%。",548,10.5)
section(383,'从主板位置指令到前、后翼角度')
label(36,405,'模型角度（°）',9,muted)
for x,col,txt in [(316,muted,'输入位置'),(398,blue,'左前翼'),(479,green,'左后翼')]:
    line(x,401,x+15,401,col,2,[3,2] if col==muted else None);label(x+19,405,txt,9)
x0,x1,top,bt=70,571,421,554
def px(v):return x0+(x1-x0)*(v-.06)/(2.8-.06)
def py(v):return bt-(bt-top)*(v+5)/18
for val in [-4,0,4,8,12]:
    yy=py(val);line(x0,yy,x1,yy);label(x0-7,yy+3,str(val),8.7,muted,align='right')
for val in [.5,1.,1.5,2.,2.5]:
    xx=px(val);line(xx,top,xx,bt,'#E1E8E8');label(xx,bt+13,f'{val:.1f}',8.5,muted,align='center')
for col,key in [(muted,'target_L_deg'),(blue,'LF_deg'),(green,'LH_deg')]:
    p=pdf.beginPath()
    for i,r in enumerate(sample):
        pt=(px(float(r['time_ms'])/1000),H-py(float(r[key])))
        if i==0:p.moveTo(*pt)
        else:p.lineTo(*pt)
    pdf.setStrokeColor(HexColor(col));pdf.setLineWidth(1.15);pdf.setDash([4,2] if key=='target_L_deg' else []);pdf.drawPath(p)
pdf.setDash([]);label(571,570,'时间（s）',8.8,muted,align='right')
para(36,594,'固件在 ARM 指令模拟器上运行，寄存器脉宽映射为位置输入；翅膀角度来自带载模型。取 7.4 V、固定来流 2.5 m/s、假设 8 µs/°。图示更新相位为 0 ms，两侧对称；均值窗口为 0.8–2.8 s。',548,10.6,16)
section(647,'机构与驱动还差多少')
para(36,670,f"两档网格各扫描 {f['static_screen']['combinations_each_resolution']:,} 组规定翼运动，均无同时满足筛查条件的组合。对达到气动配平的运动再查驱动，{f['drives']['trim_and_ratio_cases']} 个组合无一通过。最有利的 A06 工况在 7.4 V 仍需可用扭矩的 {f['drives']['lowest_A06_torque_utilization_7v4']:.2f} 倍。",548,11,17)
label(36,739,'原始数据    system/coupled-panels.csv   ·   system/coupled-result.json   ·   flight/results.json',9,muted)
pdf.showPage()

header(2,'两份 KiCad 工程均从用户可下载的 ZIP 解压后检查，再重新铺铜复测。','主板、USB 充电与电池负载')
section(137,'两种工程格式的规则检查')
table(151,['工程 / 版本','原理图','PCB 间距等','未连 / 图板关系'],[
    ('KiCad 10.0.8 · 六层台架','ERC 0','0 项','未连 0，图板差异 0'),
    ('KiCad 10.0.8 · 四层机载候选','ERC 0','6 项间距','未连 37，图板差异 0'),
    ('嘉立创专业版 · 六层导入','默认规则',f'首检 {first_count} 项',f'圆角修正后 {fixed_count} 项')],36,[181,99,115,153])
para(36,279,'嘉立创 3.2.186 复检时，61 项焊盘到导线/过孔间距报错已清零。余下 32 项同封装间距、196 项过孔尺寸、1 条网表同步提示。更新预览仅列属性与规则，已接引脚未见换网。',548,10.1,15)
para(36,317,f"修正圆角转换后，{radii_after['checked_numbered_top_rectangular_pads']} 个有编号的顶层矩形焊盘均与源板相符，原有 {radii_before['mismatched_effective_corner_radii']} 个不符。C23.1 的间距由首检 0.094 mm 对应至修正几何 {radii_after['LCEDA_records']['C23.1']['effective_rounded_pad']['gap_mm']:.4f} mm，C47.1 由 0.128 mm 对应至 {radii_after['LCEDA_records']['C47.1']['effective_rounded_pad']['gap_mm']:.4f} mm。",548,10.1,15)
para(36,354,f"六层裸板材估算 {f['mass']['bench_board_material_estimate_g']:.2f} g，原机载板预算 {f['mass']['board_allowance_g']:.0f} g。替换后整机约 {f['mass']['total_with_assumed_bare_bench_board_g']:.2f} g，尚未加台架板元件。",548,10.1,15)
section(387,'Type-C、充电与动力轨')
para(36,409,f"重跑 {e['charge_corners']['conversion_model_cases']} 组开关升压工况。充电的标称设定是 {batt['cc_mA']:.2f} mA、{batt['cv_V']:.3f} V。在 7.4 V 及固定假负载的 USB 开关仿真中，JP2 闭合时插入 USB，BAT_RAW 电压由 7.392 V 降至接近零；拔出后复电。真实热插拔与温升待测。",548,10.8,17)
para(36,475,'舵机负载模型中，开路 6.6 V、等效源阻抗 0.60 Ω、2 A 脉冲时，舵机端仅 5.160 V，低于 5.48 V 名义门限。电池、端子和线束会共同决定实物是否掉压。',548,10.8,17)
section(537,'按本版参数先充电，再给假负载供电')
para(36,559,f"假设 100 mAh 均衡 2S 电池、初始电量 20%。约 {batt['enter_CV_s']/60:.1f} 分进入恒压，{batt['first_below_C_over_10_s']/60:.1f} 分降至设定电流的 1/10。本板采用定时终止，无暂停时标称 {batt['timer_end_s_assuming_no_pauses']/3600:.2f} 小时。",548,10.7,17)
rows=[(f"{v['mean_A']:.2f} ± {v['ripple_peak_A']:.2f} A",f"{v['time_s']:.2f} s",f"{v['time_s']/60:.2f} 分",'剩余电量 30%' if v['stop']=='SOC_30pct' else '包端负载电压 6.00 V') for v in batt['discharge_from_relaxed_charged_pack']]
table(599,['总电流均值 ± 峰值波动','到分析截点','折合时间','最先达到的截点'],rows,36,[175,105,94,174],24)
para(36,717,f"由假设充后电量 {100*batt['end_SOC_assumed_model']:.2f}% 开始，电流按 5 Hz 波动。当前没有电池型号、实测容量和带翼电流，因此这些时长只适用于表中电负载。",548,10,15)
pdf.showPage()

header(3,'软件与模型已执行；无线距离、实际羽翼运动及飞机姿态仍等待样机数据。','程序复测、显示修正与实物验证')
section(140,'实际执行过的测试')
table(157,['对象','本次覆盖','结果与范围'],[
 ('四套主机软件用例',f"{sum(tests.values())} 项",'31 教学、22 原型、33 台架、38 波形测试'),
 ('数字机械模型',f"{s['mechanical']['blender_checks']} 项",'Blender 装配与动画检查；5 个导出网格闭合'),
 ('STM32 及无线扩展',f"{len(c['raw_crsf_replay'])} 组 ARM，{c['telemetry_frames']} 帧",'重新编译；主板输出与 ESP 解析字段逐帧一致'),
 ('独立红外试动',f"{len(c['ir_motion_replay']['cases'])} 个工况",'兼容 NEC 指令下短时往返；另测故障停机'),
 ('裁切与文档',f"{s['documents']['handbook_pages']} 页手册",'A3 两个方向的 50 mm 标记及四翼轮廓复核')],36,[144,111,293],25)
para(36,330,'四套软件用例共享部分底层逻辑，合计数只代表执行次数。主机模拟了串口、定时器、电源反馈、HTTP 和 BLE 调用；无线收包率、距离和遮挡仍须上机实测。',548,10.7,16)
section(389,'两处状态显示问题已修正并回归')
label(36,417,'01   故障恰与状态采样同时出现',13)
para(36,439,'原遥测固件曾把上一刻的 RUN 许可与当前电压状态拼进同一条消息。修正后，四种同拍故障均报告 run=0，健康对照报告 run=1；舵机控制及联锁逻辑沿用原实现。',548,11,17)
label(36,503,'02   ESP32 旧状态在时钟回绕时短暂重现',13)
para(36,525,'32 位毫秒计时约 49.7 天回绕一次。改用 64 位时间后，断线超过 1 秒的旧样本持续失效，新样本可恢复显示。ESP32-C3 已生成目标镜像，本次没有给实物烧录。',548,11,17)
section(589,'下一份证据来自固定台架')
para(36,613,f"原型翼展 {g['span_mm']} mm，右侧前后翼的图纸平面间距为 {g['minimum_planar_gap_mm']:.2f} mm。人为加入限位时模型右轴峰值力矩约增至 {loads['right_stop_peak_torque_multiple']:.2f} 倍。先称右侧两片翼，测实际角度、动态间隙、电流、温升、力和力矩，再决定第二侧与机载板。",548,11,17)
box(36,678,548,59,'#E9F2F0')
para(49,701,'当前固件一次 RUN 约 3 秒，尚无实飞、实载续航或无线距离实测。暂缓委托厂家贴片。先匹配板厂工艺并复核，后续首板限流分段测量，再接执行器。',518,11,17)
pdf.showPage()
pdf.save()
subprocess.run(['pdftoppm','-f','1','-l','1','-singlefile','-r','140','-png',str(out/'report.pdf'),str(out/'overview')],check=True)
