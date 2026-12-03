from pathlib import Path
import json, csv, math
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Flowable, Image
from reportlab.lib.enums import TA_LEFT

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'butterfly-v0-design.pdf'
DATA = json.loads((ROOT/'engineering/design-data.json').read_text())
FONT = '/System/Library/Fonts/Supplemental/Arial Unicode.ttf'
pdfmetrics.registerFont(TTFont('CN', FONT))
INK=colors.HexColor('#183348'); BLUE=colors.HexColor('#337fba'); TEAL=colors.HexColor('#427b78')
PALE=colors.HexColor('#edf3f5'); GRAY=colors.HexColor('#5e707a'); LINE=colors.HexColor('#d3dfe4')
STYLES={
 'title':ParagraphStyle('title',fontName='CN',fontSize=29,leading=40,textColor=INK,spaceAfter=12),
 'h':ParagraphStyle('h',fontName='CN',fontSize=19,leading=28,textColor=INK,spaceAfter=14),
 'sub':ParagraphStyle('sub',fontName='CN',fontSize=12,leading=19,textColor=BLUE,spaceBefore=10,spaceAfter=6),
 'p':ParagraphStyle('p',fontName='CN',fontSize=10,leading=17,textColor=INK,spaceAfter=9),
 'small':ParagraphStyle('small',fontName='CN',fontSize=8,leading=12,textColor=GRAY,spaceAfter=7),
}
def P(s,style='p'): return Paragraph(s,STYLES[style])
def table(rows,widths,header=True):
    data=[[P(str(v),'small') for v in row] for row in rows]
    t=Table(data,colWidths=widths,hAlign='LEFT')
    cmds=[('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),9),('RIGHTPADDING',(0,0),(-1,-1),9),('TOPPADDING',(0,0),(-1,-1),8),('BOTTOMPADDING',(0,0),(-1,-1),5),('LINEBELOW',(0,0),(-1,0),.8,LINE),('LINEBELOW',(0,1),(-1,-1),.3,LINE)]
    if header: cmds.append(('BACKGROUND',(0,0),(-1,0),PALE))
    t.setStyle(TableStyle(cmds)); return t

class Diagram(Flowable):
    def __init__(self,kind,height): Flowable.__init__(self); self.kind=kind; self.width=499; self.height=height
    def draw(self):
        c=self.canv; c.setFont('CN',9); c.setFillColor(INK)
        if self.kind=='butterfly': self.butterfly(c)
        elif self.kind=='section': self.section(c)
        elif self.kind=='board': self.board(c)
        elif self.kind=='controller': self.controller(c)
        elif self.kind=='system': self.system(c)
    def text(self,c,x,y,s,size=9,col=INK): c.setFont('CN',size); c.setFillColor(col); c.drawString(x,y,s)
    def box(self,c,x,y,w,h,s,fill=PALE):
        c.setFillColor(fill);c.setStrokeColor(LINE);c.roundRect(x,y,w,h,5,fill=1,stroke=1);self.text(c,x+9,y+h/2-3,s,8)
    def line(self,c,x1,y1,x2,y2): c.setStrokeColor(GRAY);c.setLineWidth(.7);c.line(x1,y1,x2,y2)
    def butterfly(self,c):
        c.saveState();c.translate(249,158)
        for sg in [-1,1]:
            c.saveState();c.scale(sg,1)
            p=c.beginPath();p.moveTo(9,20);p.curveTo(67,82,152,152,222,132);p.curveTo(240,81,188,25,106,6);p.curveTo(57,-8,27,5,9,20)
            c.setFillColor(colors.HexColor('#69bad5'));c.setStrokeColor(INK);c.setLineWidth(2);c.drawPath(p,fill=1,stroke=1)
            p=c.beginPath();p.moveTo(10,15);p.curveTo(58,2,148,-6,157,-49);p.curveTo(179,-126,84,-143,44,-81);p.curveTo(16,-41,12,-8,10,15)
            c.setFillColor(colors.HexColor('#597fab'));c.drawPath(p,fill=1,stroke=1)
            c.setStrokeColor(colors.HexColor('#376c8a'));c.setLineWidth(.8)
            for end in [(210,124),(183,65),(129,25),(146,-52),(110,-106),(55,-88)]:
                p=c.beginPath();p.moveTo(13,18);p.curveTo(58,15,end[0]*.75,end[1]*.7,*end);c.drawPath(p)
            c.restoreState()
        c.setFillColor(INK);c.ellipse(-14,-38,14,53,fill=1,stroke=0)
        c.setFillColor(colors.HexColor('#778e9b'));c.ellipse(-9,-29,8,43,fill=1,stroke=0)
        c.setFillColor(colors.HexColor('#cfdfdf'));c.ellipse(-12,43,12,62,fill=1,stroke=0)
        c.restoreState()
        self.line(c,27,14,471,14);self.line(c,27,9,27,19);self.line(c,471,9,471,19)
        self.text(c,185,0,'翼展 500 mm / 设计包络',9)
        self.text(c,20,316,'蓝色膜翼 · 无灯带 · 封闭腹部',10)
    def section(self,c):
        self.text(c,0,263,'腹部剖面 / 部件占位，非制造剖面',10)
        c.setStrokeColor(BLUE);c.setLineWidth(1.5)
        p=c.beginPath();p.moveTo(80,91);p.curveTo(35,121,51,200,112,209);p.curveTo(210,237,346,200,412,111);p.curveTo(359,63,143,53,80,91);c.drawPath(p)
        self.box(c,86,140,111,50,'左右执行器（前部）')
        self.box(c,219,98,115,45,'电池 / 独立托架')
        self.box(c,224,169,91,12,'',colors.HexColor('#729c8d'))
        self.line(c,269,183,335,231);self.text(c,336,230,'22 × 14 mm 板',9)
        self.line(c,360,135,419,175);self.text(c,399,191,'薄 PET 罩',9)
        self.line(c,99,208,92,240);self.text(c,10,243,'柔软护鼻',9)
        self.line(c,60,38,414,38);self.text(c,170,20,'机身长 80 mm（暂定）',9)
        self.text(c,0,0,'外宽 26 mm · 外高 28 mm · 电池位置前后微调以恢复重心',9)
    def board(self,c):
        self.text(c,0,270,'飞控功能分区 / 22 × 14 × 0.4 mm 目标',10)
        c.setFillColor(colors.HexColor('#e8f2ec'));c.setStrokeColor(TEAL);c.roundRect(15,63,293,183,6,fill=1,stroke=1)
        self.box(c,28,168,76,65,'射频净空区')
        self.box(c,120,143,87,75,'nRF52832')
        self.box(c,123,84,67,41,'LSM6DSO')
        self.box(c,221,175,73,54,'3.3 V LDO')
        self.box(c,220,100,74,53,'电源开关')
        for x in range(32,108,15): c.setFillColor(colors.HexColor('#baa36f'));c.circle(x,79,3,fill=1,stroke=0)
        self.text(c,340,229,'2 路舵机 PWM',10)
        self.text(c,340,196,'电池总压 + 中点',10)
        self.text(c,340,163,'SWD 调试焊盘',10)
        self.text(c,340,130,'无机载摄像头',10)
        self.text(c,340,97,'无 USB 插座',10)
        for y in [219,186,153]: self.line(c,308,y,330,y)
        self.text(c,15,40,'位置示意，未做走线、射频匹配、ERC/DRC 或样板验证。',9)
        self.text(c,15,18,'控制板预算 1.4 g；V0-A 先保留成熟核心原飞控。',9)
    def controller(self,c):
        c.setFillColor(PALE);c.setStrokeColor(LINE);c.roundRect(80,62,335,181,55,fill=1,stroke=1)
        for x in [166,326]:
            c.setFillColor(INK);c.circle(x,157,38,fill=1,stroke=0)
            c.setFillColor(colors.HexColor('#8fa4ac'));c.circle(x,157,20,fill=1,stroke=0)
        c.setFillColor(colors.HexColor('#b55549'));c.roundRect(245,187,25,17,4,fill=1,stroke=0)
        self.text(c,227,216,'急停锁定',9)
        self.text(c,121,98,'左杆：升降意图',9);self.text(c,289,98,'右杆：左右转向',9)
        self.text(c,150,44,'130 × 85 × 30 mm / 桌面样机尺寸',9)
        self.line(c,111,227,45,264);self.text(c,0,277,'肩键：按住才允许扑翼',9)
        self.text(c,0,14,'杆量传递目标值，飞控闭环生成翼拍；不是摇杆直接驱动两只舵机。',9)
    def system(self,c):
        self.box(c,0,112,112,53,'手柄 / 2.4 GHz')
        self.box(c,171,112,145,53,'飞控 + IMU 姿态反馈')
        self.box(c,375,112,124,53,'左右执行器')
        self.line(c,112,139,171,139);self.line(c,316,139,375,139)
        self.box(c,171,19,145,46,'独立地面相机 / 手机')
        self.text(c,0,187,'控制链路与拍摄链路',10)
        self.text(c,0,79,'控制器配对、序号与超时保护',8)
        self.text(c,339,79,'翼拍参数由实机标定',8)
        self.text(c,182,0,'V0 只拍摄，不自动追猫',8)

story=[]
def add(*items): story.extend(items)
def page(title): add(PageBreak(),P(title,'h'))
add(P('FLUTTER / 01','small'),P('蓝蝶逗猫玩具\n初版工程设计'.replace('\n','<br/>'),'title'))
add(P('先飞稳 · 电路入壳 · 手柄遥控 · 地面拍摄','sub'),Diagram('butterfly',335))
add(table([['设计包络','质量预算','使用方式'],['500 mm 翼展','28.5 g 分配 + 1.5 g 余量','室内、有人看护、无绳遥控']],[166,166,167]))
add(Spacer(1,13),P('交付等级：概念 CAD + 电路架构 + 重量预算 + 验证计划。未制造、未称重、未试飞；飞行能力由同一核心加壳后的实测确认。','small'))
add(P('依据：用户提供的 27.4 秒视频及“先飞稳，摄像头可放地面”的选择。图形为原创外形示意，视频中的型号、真实尺寸和性能未知。','small'))

page('01 / 先冻结飞行核心，再更换电子')
add(P('视频可确认蓝色蝴蝶膜翼、裸露控制板、灯带和双摇杆手柄，并包含室内飞行片段。不能据此识别电机、电池、协议、翼展或有效载荷。'))
add(P('V0-A：优先获得与视频结构接近、已完成自由飞行的双侧独立驱动核心。保留原翼、翼根、执行器、闭环飞控、电池与配套手柄；先加超轻护罩，验证改装后的飞行。','sub'))
add(P('V0-B：在 V0-A 成功后，才用本方案的微型板和专用手柄逐项替代。若原核心开放协议，可先用适配手柄；协议未知时不能假定新手柄能绑定。采购前须取得原核心电压、尺寸、飞重与控制接口。'))
add(Diagram('system',213))
add(table([['项目','本版定义'],['动作','起飞采用经验证的手释放方式；低速前飞和宽转弯。悬停、定高和自动返航均未承诺。'],['外形','50 cm 仅设计量级；所选成熟核心尺寸不同则改壳，不按比例缩翼。'],['参考依据','Festo 官方同类研究样机：50 cm、32 g、双舵机、约 1–2 Hz。其自动定位依赖外部相机系统，不能推导本版能自主飞行。[1]']],[75,424]))

page('02 / 外壳、内部空间与扑翼活动区')
add(Diagram('section',290))
add(P('飞行壳：上下薄 PET 罩，初始厚度 0.12–0.15 mm，预算含软鼻共 1.5 g。翼根开口使用薄柔性挡片遮住内件，运动件全行程不得扫碰。罩壳不承受翼根主载荷。'))
add(P('承力结构：电池和板固定在内部独立支架，电池不靠外罩夹紧；避免锐边接触软包电芯。电池位置围绕原重心微调，不能用添加配重解决布局问题。壳不代表可抗猫咬。'))
add(table([['建模参数','本版值 / 状态'],['机身','80 × 26 × 28 mm；按实际核心重画固定接口和运动净空。'],['电池占位','25 × 16 × 12 mm；只是空间预算，不是电芯采购尺寸。'],['执行器占位','约 18 × 8 × 17 mm / 只；输出轴和安装尺寸待测。'],['主板占位','22 × 14 × 0.4 mm；器件高度与走线空间需装配复核。'],['打印用途','0.6 mm 版本仅地面外观、装配、模具研究；不列为飞行合格件。']],[85,414]))
add(P('CAD 中的翼为外观包络；翼根、被动扭转和传动并未做成可制造机构。不能把整机模型直接打印后当作可飞成品。','small'))

page('03 / 单片机板与供电初稿')
add(Diagram('board',283))
add(P('V0-B 候选：nRF52832 将 MCU 与 2.4 GHz 无线合并，LSM6DSO 提供姿态传感；TPS70933 给逻辑侧 3.3 V，TPS22810 控制舵机总电源。型号能力以原厂资料为准。[2–5]'))
add(P('2S 电池示例满电 8.4 V。舵机电源必须匹配实际核心：仅在执行器明确支持全电池电压时直供；否则增加合适稳压器，并重新计算重量、峰值电流和散热。电池是 2S 不代表舵机能直连 8.4 V。'))
add(table([['网络 / 接口','连接与约束'],['BAT+ / BAT_MID / GND','测总压和中点以估算每节电压；分压、防护及校准必需。拆出电池使用匹配的 2S 平衡充电器。'],['SERVO_L / SERVO_R','两路 PWM，经实测定义频率、脉宽和逻辑电平；电源与数字地采用合理回流路径。'],['SWD / 测试点','生产调试使用焊盘，天线周边避开电池、碳杆和大面积金属。'],['舵机断电','硬件默认关闭。欠压、看门狗和急停需验证真实掉电时序，不能只停止发送 PWM。']],[110,389]))
add(P('完整接口和电气风险见 electronics/electronics-design.md。当前未交付可直接生产的原理图、Gerber 或固件。','small'))

page('04 / 专用手柄与失联行为')
add(Diagram('controller',297))
add(P('手柄采用同系列 nRF52832 专用配对链路。两组摇杆、肩部握持许可键、急停键、状态灯和蜂鸣器。供电可用 2 节 AA 电池及匹配稳压，开发板重量留在手上。'))
add(table([['操作 / 状态','预期行为'],['上电 / 解锁','上电默认停翼；链路有效、传感器健康、摇杆处于安全位置并明确解锁后才允许动作。'],['飞行控制','左杆发送升降意图，右杆发送左右转向意图；摇杆与翼拍映射经实机标定，不能简单用差速代替姿态控制。'],['急停 / 松开许可键','停止扑翼并关闭舵机电源，目标从触发到切电 ≤100 ms，须记录实测。急停后禁止自动重新启动。'],['无线失联','示例 50 Hz 控制包；超过 150 ms 无有效新包即进入停翼状态并锁定。会下落，不是自动降落。'],['IMU / 电池异常','拒绝解锁或按验证过的失效策略停机；无空中自动追逐、无手机直接控飞承诺。']],[105,394]))
add(P('视频手柄只有品牌可辨；品牌相同不等于协议相同。只有确认准确型号、固件及接收协议后，才能判断是否复用。','small'))

page('05 / 每一克都要在整机上复核')
rows=[['部件','预算 / g','称量口径']]+[[x['item'],f"{x['g']:.1f}",x['note']] for x in DATA['mass_budget']]
rows += [['分配合计','28.5','全部为设计分配，没有供应商称重或实测支撑'],['余量','1.5','预留至 30.0 g 目标，不可提前分配给摄像头']]
add(table(rows,[132,57,310]),Spacer(1,14))
add(P('30 g 是项目目标，32 g 是暂停并重做重量评审的界限；两者都不是已知的“可飞载重”。真正的允许飞重由所选核心的测试决定，可能比这些值更低。'))
add(P('同一核心先后称重：新壳、固定、必要适配总净增目标 ≤2 g。拿掉灯带只按实际称得的减重计入；更换 PCB 时减去旧板而不是把新旧两块都加进预算。'))
add(P('电量粗估：2S 90 mAh 约 0.666 Wh；以可用能量 70% 估算，平均 6 / 8 / 10 W 时约 4.7 / 3.5 / 2.8 分钟。仅为能量情景计算，未计得真实电流、放电压降和温度，不能作为续航承诺。','small'))
add(P('在实测数据足够前，V0 的演示验收先设为连续受控飞行 60 秒，而不是宣传长续航。','small'))

page('06 / 逗猫与地面摄像头')
add(P('地面方案：用现有手机或摄像头固定在房间侧面，画面同时覆盖猫和飞行区域。人看着实物操纵；相机只拍摄，不进入 V0 控制回路。'))
add(table([['用户体验','初版实现'],['看不到裸板','电路、电池及线头在腹部罩内，充电和维修时打开罩壳；天线留在非金属罩内。'],['猫看得到、想追','保留蓝色大翼的运动视觉；去灯带，避免为了装饰增加飞重和散落部件。'],['可拍互动视频','地面手机横向固定，先取全景，录像与遥控互相独立；相机支架不计入飞重。'],['猫扑到后','操作者立即停翼。收回检查电池、碳杆与膜翼，不让猫持续叼咬或无人看护玩耍。'],['活动空间','先在人和猫都不进入的清空区域完成飞行验证，再逐步引入有人看护的互动。起初避免在家具间急转或贴猫头飞。']],[105,394]))
add(Spacer(1,12),P('以后加机载摄像头的条件','sub'))
add(P('先明确是录像还是实时图传。再把相机、镜头、图传、天线、供电和安装件整套称重，并计入新增功耗、温升、重心和电磁干扰。需先用等重假负载试飞，再装实际模块。'))
add(P('本版不预装摄像头座和连接器，不为“预留”额外增加飞重。若成熟核心没有足够余量，就继续使用地面相机；若需要自主追踪，单台普通摄像头不能直接提供可靠三维定位和避障。'))
add(P('薄壳和膜翼有助于减重，但不等同于防咬、防吞咽或宠物产品认证。验证期间不在猫身上挂绳，不让电池和碎片被猫接触。','small'))

page('07 / “能飞”的验证门槛')
add(table([['阶段','怎么验证','通过后才做'],['A. 核心基线','记录原翼展、整机质量、重心、供电、控制接口及受控飞行录像。优先取得可复现的已飞行核心。','按真实核心修改模型'],['B. 加壳地面','0.01 g 分辨率称重；全行程检查罩壳、线束与翼根；测射频遮挡、供电峰值、温升与电池压降。','安装飞行薄壳'],['C. 动力台架','使用能区分惯性反力与气动力的台架，测试完整翼拍周期平均力/力矩。姿态、来流与实飞条件保持可比。','评估载重余量'],['D. 独立试飞','空场连续受控飞行 ≥60秒，左右转弯、可控收回/着陆，5次独立飞行无异常；使用最终壳、板和电池称重。','引入手柄替换或逗猫'],['E. 失效验证','近地、隔离环境测急停和失联；触发后停翼、不会自动重启；测最差电量时的控制和电源行为。','有限看护互动'],['F. 自研替换','先只替板/手柄，不同时改翼和执行器；重复 B–E，保存原配置可回退。','继续缩重与外形优化']],[72,307,120]))
add(Spacer(1,11),P('仅作为筛查：若周期平均垂直力在代表性姿态/来流下为 Fz，临时评估 m ≤ Fz / (1.2g)。例如 30 g 重量约 0.294 N，20% 筛查余量对应 0.353 N。系数 1.2 是项目自定余量，不是行业认证门槛。'))
add(P('台架平均力足够仍不能证明姿态稳定、可转弯或可起飞；把电子秤的扑翼瞬间峰值当升力，可能主要量到惯性反力。最终必须以完整装壳自由飞行为准。','small'))
add(P('当前状态：上述实物验证均未执行。任何“保证飞起来”的承诺须在样机通过这些检查后给出。','small'))

page('08 / 交付、采购顺序与资料')
add(P('先采购什么','sub'),P('先取得一个可复现实飞、与视频慢扑结构接近的核心及配套遥控、电池与充电器；再根据实物修正壳和接口。第二批才是薄 PET、称量工具与固定件。V0-B 元件在接口、电压和 PCB 方案评审后采购。'))
add(P('本包没有给出实时采购报价，也没有把研究样机当作可购买商品。执行器重量、堵转电流、满载扑动速度、循环寿命与核心可获得性，是最先需要补齐的数据。'))
add(table([['文件','用途 / 完成度'],['cad/','可编辑 OpenSCAD、STL 占位与壳体。装配概念；不是完整可制造扑翼机构。'],['electronics/','电子方案、接口与供电约束；尚无可生产 PCB。'],['engineering/','机械审查、统一重量数据与 BOM.csv；均需实物复核。'],['reference/','早期翼形与机构观察记录及公开来源说明。'],['tools/build_report.py','可重建此设计说明。']],[115,384]))
add(P('一手资料 / 查阅日期 2026-09-08','sub'))
sources=[
 ('[1] Festo eMotionButterflies 官方技术手册','https://festo.com/PDF_Flip/corp/Festo_eMotionButterflies/en/'),
 ('[2] Nordic Semiconductor nRF52832','https://www.nordicsemi.com/Products/nRF52832'),
 ('[3] STMicroelectronics LSM6DSO','https://www.st.com/en/mems-and-sensors/lsm6dso.html'),
 ('[4] Texas Instruments TPS709','https://www.ti.com/product/TPS709'),
 ('[5] Texas Instruments TPS22810','https://www.ti.com/product/TPS22810')]
for label,url in sources: add(P(f'<link href="{url}" color="#337fba">{label}</link>','small'))
add(P('设计中尺寸、重量分配、阈值和验收次数由本项目提出；外部资料仅用于器件能力和相近平台参考，不证明本设计具备相同性能。','small'))

page('09 / 三维装配参考')
add(Image(str(ROOT/'cad/assembly.png'),width=499,height=363))
add(P('整机外壳闭合状态 / 翼膜外观为概念包络，蓝白花纹不发光。','small'))
t=Table([[Image(str(ROOT/'cad/body_exploded.png'),width=242,height=176),Image(str(ROOT/'cad/controller.png'),width=242,height=176)]],colWidths=[249,250])
t.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),0),('RIGHTPADDING',(0,0),(-1,-1),0)]))
add(t,Spacer(1,8),P('左：机身拆解，薄上壳、主板、执行器和电池、下壳。右：双摇杆手柄外形；按键位置在实装时结合握持调整。','small'))
add(P('可编辑源文件：cad/butterfly_v0.scad。模型已做基础闭边检查，安装固定与扑翼机构仍需按真实核心深化。','small'))

def footer(c,doc):
    c.saveState();c.setFillColor(INK);c.setFont('CN',8);c.drawString(48,807,'FLUTTER / BLUE BUTTERFLY');c.setFillColor(GRAY);c.drawRightString(547,807,'V0.1   /   2026.09.08')
    c.setStrokeColor(LINE);c.line(48,797,547,797);c.line(48,44,547,44);c.setFont('CN',7);c.drawString(48,30,'概念设计与工程预算 · 未完成样机飞行验证');c.drawRightString(547,30,str(doc.page));c.restoreState()
OUT.parent.mkdir(parents=True,exist_ok=True)
SimpleDocTemplate(str(OUT),pagesize=(595.28,841.89),leftMargin=48,rightMargin=48,topMargin=66,bottomMargin=59,title='蓝蝶逗猫玩具 V0.1 初版工程设计',author='Design study').build(story,onFirstPage=footer,onLaterPages=footer)
with (ROOT/'engineering/BOM.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['部件','总预算_g','数量','说明','状态'])
    for x in DATA['mass_budget']:w.writerow([x['item'],x['g'],'见说明',x['note'],'工程分配，非采购或称重结果'])
    w.writerow(['设计余量',1.5,'','总目标30g','待保留'])
print(OUT)
