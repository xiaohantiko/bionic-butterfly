"""Build reproducible cut patterns, first-pass engineering screens and procurement sheets."""
from pathlib import Path
import csv
import json
import math
from urllib.parse import quote

from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, A3, landscape
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / 'pdf'
OUT.mkdir(exist_ok=True)
FONT = 'Han'
pdfmetrics.registerFont(TTFont(FONT, '/Library/Fonts/Arial Unicode.ttf'))
INK = colors.HexColor('#142B38')
DIM = colors.HexColor('#415667')
BLUE = colors.HexColor('#155978')
SOFT = colors.HexColor('#EAF4F8')
LINE = colors.HexColor('#C5D5DE')
AUTHOR = '赵栩晗'
DATE = '2026-11-17'
BUDGET_G = 35
AXES_MM = 24
DENSITY = 1.17  # illustrative air density, kg/m^3, not measured at site
# x: distance outboard from axis; y: toward rear. One membrane per side.
OUTLINE = [(0,-4),(30,-64),(71,-112),(124,-144),(169,-150),(209,-138),
           (245,-113),(273,-82),(288,-44),(282,-12),(255,15),(211,27),
           (225,48),(215,72),(185,96),(144,108),(98,108),(55,91),(23,56),(0,14)]
# Segment lengths are net and rounded UP for the buying/cutting sheet.
RODS = [
 ('M1',1.0,(0,5),(279,-44)),
 ('L1',0.8,(0,5),(73,-105)),
 ('L2',0.8,(73,-105),(167,-143)),
 ('L3',0.8,(167,-143),(241,-108)),
 ('L4',0.8,(241,-108),(279,-44)),
 ('H1',0.8,(0,5),(144,100)),
 ('H2',0.8,(144,100),(208,68)),
 ('V1',0.5,(73,-105),(86,-10)),
 ('V2',0.5,(167,-143),(154,-22)),
 ('V3',0.5,(241,-108),(222,-34)),
 ('V4',0.5,(154,-22),(207,26)),
 ('V5',0.5,(86,-10),(91,100)),
]
REFS = {
 'KST A06 原厂': 'https://kstservos.com/collections/new-arrivals/products/a06-v6-0-coreless-metal-gear-micro-servo-2-4kgf-cm-0-06sec-60-for-f3k-gliders',
 'AirPulse 研究原文': 'https://arxiv.org/html/2602.06811v1',
 'Mylar A 膜原厂数据': 'https://mylar.com/wp-content/uploads/2025/08/mylar_a_12-75_micron_made_in_usa-1.pdf',
 '碳杆拉挤件原厂数据': 'https://media.easycomposites.co.uk/datasheets/EC-TDS-Carbon-Fibre-Pultrusions.pdf',
 'RadioMaster Pocket 原厂': 'https://radiomasterrc.com/products/pocket-radio-controller-m2',
 'Happymodel EP2 TCXO 原厂': 'https://www.happymodel.cn/index.php/2022/11/07/2-4g-elrs-ep1-ep2-ep1dual-tcxo-receiver/',
 'CTorque 套件 BB-001 原厂': 'https://ctorque.com/product/rc-bionic-butterfly-gyro-stable-flight-3-light-modes/',
 'CTorque V5 官方装配说明': 'https://ctorque.com/wp-content/uploads/2026/03/User-Manual-for-CTorque-V5-Bionic-Butterfly-20260327.pdf',
 'TI BQ25887 数据表': 'https://www.ti.com/lit/ds/symlink/bq25887.pdf',
}
SHOP = [
 ('现在可买', '主翼薄膜', 'PET Mylar A 聚酯薄膜 12μm 0.012mm 透明 无背胶', '1张 500×1000 mm', '无背胶、无离型硅；首翼用透明；浅蓝替代料须同厚度并过秤。'),
 ('可选', '对照薄膜', 'PET 聚酯薄膜 23μm 0.023mm 透明 无背胶', '1张 500×1000 mm', '仅同翼形对照；先做12 μm。不要买0.12 mm。'),
 ('现在可买', '主梁碳杆', '实心碳纤维圆杆 1.0mm 1米 拉挤 航模', '5根', '实心拉挤环氧复合杆；不是碳管、石墨或玻纤。'),
 ('现在可买', '前缘碳杆', '实心碳纤维圆杆 0.8mm 1米 拉挤 航模', '5根', '同上；到货量直径、称整根。'),
 ('现在可买', '细翼脉杆', '实心碳纤维圆杆 0.5mm 1米 拉挤 航模', '5根', '同上；到货量直径、称整根。'),
 ('现在可买', '胶接小样', '汉高 乐泰 LOCTITE 406 20g 原装', '1瓶', '先做PET/碳杆搭接小样，合格再做成翼；称固化后的胶重。'),
 ('没有再买', '计量', '电子秤 0.01g 200g 校准砝码 电子数显卡尺 150mm', '秤/卡尺各1', '供测重和实物复核。0.01 g是显示分辨率，先校核再用。'),
 ('现在可买', '遥控器', 'RadioMaster Pocket M2 ELRS 2.4G 遥控器 美国手', '1套', '内置ELRS 2.4 GHz，Mode 2；不要CC2500。按手柄手册配2只18650。'),
 ('可先买', '自研机接收机', 'Happymodel EP2 TCXO ELRS 2.4G 接收机 陶瓷天线', '1只', '自研板用5 V供电；若优先买套件，接收机应先让卖家确认或配好。'),
 ('验证支出', '驱动候选', 'KST A06 V6.0 标准安装耳 宽压 BR0023.0262', '1只先试', '仅做W0.1单侧负载验证。保留原舵盘、螺钉和插头；过关再买同版第二只。'),
 ('确认后买', '完整遥控基准', 'CTorque V5 BB-001 遥控仿生蝴蝶 扑翼机 整套', '1套', '按正文核对同版飞控、舵机、成品翼、接收机、指定电池与充电器。'),
 ('暂缓', '自研机载电池与充电板', '', '暂不下单', '需要动态电流、质量预算和电芯数据；不要以通用Type-C模块代替。'),
]
MASS = [
 ('双舵机 A06 候选', 15.4, '7 g/只按原厂+10%上限分配，不含舵盘附件'),
 ('左右完整翼组', 6.4, '每侧3.2 g，含翼根、舵盘/紧固件及胶'),
 ('胸架与电池扣', 2.3, 'H2C先做试配；实称后才确定机载件'),
 ('飞控与机载充电', 3.0, '自研PCBA、USB-C、保护及互锁分配'),
 ('EP2 TCXO', 0.6, '接收机与固定预算；0.44 g为厂家标称'),
 ('电池包', 5.3, '含厂商端子与必要的中点线；未选型'),
 ('额外线材与接头', 1.4, '只计其他线束，避免重复计入'),
 ('总备用', 0.6, '增加任何装饰均须重新核算'),
]

def cross(a,b):
    return a[0]*b[1]-b[0]*a[1]

def metrics():
    pairs = list(zip(OUTLINE, OUTLINE[1:] + OUTLINE[:1]))
    A = sum(cross(a,b) for a,b in pairs)/2
    Qx = sum((a[0]+b[0])*cross(a,b) for a,b in pairs)/6
    Qy = sum((a[1]+b[1])*cross(a,b) for a,b in pairs)/6
    Ix = sum((a[0]**2 + a[0]*b[0] + b[0]**2)*cross(a,b) for a,b in pairs)/12
    area = 2*A*1e-6
    span = (AXES_MM + 2*max(x for x,y in OUTLINE))*1e-3
    r2 = math.sqrt(Ix/A)*1e-3
    lens = {str(d):sum(math.dist(a,b) for _,diam,a,b in RODS if diam==d)/1000 for d in (0.5,0.8,1.0)}
    liquid_grams = lambda extra: sum(1.5*math.pi*(float(d)+extra)**2/4*l for d,l in lens.items())
    wing = {'PET_12_um_area_only_g':A*1e-6*1000/58.779,
            'PET_23_um_area_only_g':A*1e-6*1000/30.667,
            'rod_nominal_g':liquid_grams(0.0),'rod_diameter_plus_0p1_g':liquid_grams(0.1)}
    speeds=[]
    wt=BUDGET_G/1000*9.80665
    for deg,f in [(30,3),(40,2.5),(45,3),(45,4)]:
        wmax=math.radians(deg)*2*math.pi*f
        qS=0.25*DENSITY*area*(wmax*r2)**2
        speeds.append({'half_amplitude_deg':deg,'Hz':f,'peak_deg_s':2*math.pi*f*deg,
                       'peak_acc_rad_s2':wmax*2*math.pi*f,'qS_N_proxy':qS,
                       'required_Cz_at_mg_proxy':wt/qS,'required_Cz_at_1p2mg_proxy':1.2*wt/qS})
    return {'span_m_nominal':span, 'axis_separation_mm_assumed':AXES_MM,
            'single_side_area_mm2':A,'total_area_m2':area,'aspect_ratio':span**2/area,
            'area_centroid_mm_in_flat_pattern':[Qx/A,Qy/A],'area_r2_m':r2,
            'mass_budget_g':sum(v for _,v,_ in MASS),'weight_N':wt,'weight_plus_20pct_N':1.2*wt,
            'wing_loading_N_per_m2':wt/area,'rod_lengths_per_side_m':lens,'per_wing_mass_estimates':wing,
            'air_density_assumed_kg_m3':DENSITY,'waveforms':speeds,'hardware_data':None,
            'assumptions':'Geometry only; Cz is unknown. No force, torque, current or flight measured.'}

def put(c,x,y,s,size=10, color=INK):
    c.setFont(FONT,size)
    c.setFillColor(color)
    c.drawString(x,y,s)

def block(c, x, y, text, width, size=11, lead=16, color=INK):
    st=ParagraphStyle('text',fontName=FONT,fontSize=size,leading=lead,textColor=color,wordWrap='CJK')
    para=Paragraph(text,st)
    _,h=para.wrap(width,1000)
    para.drawOn(c,x,y-h)
    return y-h

def label(c, x,y,text):
    put(c,x,y,text,12,BLUE)
    return y-9

def table(c, x,y,headers,rows,widths,size=9.4):
    for i,row in enumerate([headers,*rows]):
        st=ParagraphStyle('cell',fontName=FONT,fontSize=size,leading=size+4,
                          textColor=colors.white if i==0 else INK,wordWrap='CJK')
        ps=[Paragraph(escape(str(z)),st) for z in row]
        h=max(p.wrap(w-15,800)[1] for p,w in zip(ps,widths))+13
        c.setFillColor(BLUE if i==0 else SOFT if i%2 else colors.white)
        c.rect(x,y-h,sum(widths),h,fill=1,stroke=0)
        c.setStrokeColor(LINE)
        c.setLineWidth(0.35)
        c.line(x,y-h,x+sum(widths),y-h)
        xx=x
        for p,w in zip(ps,widths):
            hh=p.wrap(w-15,h)[1]
            p.drawOn(c, xx+7.5,y-6.5-hh)
            xx+=w
        y-=h
    return y-15

def line_link(c,x,y,title,url,size=9.4):
    put(c,x,y,title,size,BLUE)
    c.linkURL(url,(x,y-2,x+pdfmetrics.stringWidth(title,FONT,size),y+size+1),relative=0)

def render_wing(c, ox,oy, scale, sign=1, labels=False, fill=True):
    tr=lambda xy:(ox+sign*scale*xy[0],oy-scale*xy[1])
    coords=[tr(pt) for pt in OUTLINE]
    path=c.beginPath()
    path.moveTo(*coords[0])
    for pt in coords[1:]:
        path.lineTo(*pt)
    path.close()
    c.setFillColor(SOFT)
    c.setStrokeColor(INK)
    c.setLineWidth(0.95 if labels else 0.7)
    c.drawPath(path,fill=int(fill),stroke=1)
    for rid,d,a,b in RODS:
        u,v=tr(a),tr(b)
        c.setStrokeColor(BLUE if d>=0.8 else colors.HexColor('#608194'))
        c.setLineWidth(1.75 if d==1 else 1.17 if d==0.8 else 0.67)
        c.line(*u,*v)
        if labels:
            put(c,(u[0]+v[0])/2+2,(u[1]+v[1])/2+4,rid,8,INK)
    c.setStrokeColor(colors.HexColor('#91B4C8'))
    c.setDash(5,3)
    c.line(*tr((0,5)),*tr((211,27)))
    c.setDash()
    c.setFillColor(INK)
    for pt in [(0,5),(288,-44)]:
        c.circle(*tr(pt),2.0,fill=1,stroke=0)

def make_cut():
    w,h=landscape(A3)
    out=OUT/'butterfly-r01-wing-templates-a3.pdf'
    c=canvas.Canvas(str(out),pagesize=(w,h),pageCompression=1)
    c.setAuthor(AUTHOR)
    c.setTitle('仿生蝴蝶 R01 左右翼 A3 裁切图')
    for index,(label_name,sign,ox) in enumerate([('右翼',1,23),('左翼',-1,312)],1):
        put(c,16*mm,h-14*mm,f'R01  {label_name}  ·  A3 原尺寸裁切图',19)
        put(c,16*mm,h-23*mm,'俯视，机头朝上  |  打印选实际大小 / 100%，关闭适合页面。实量右侧校准线后再裁。',10.2,DIM)
        render_wing(c,ox*mm,120*mm,mm,sign,True,False)
        x=341*mm
        put(c,x,235*mm,'图线说明',11,BLUE)
        notes=['外实线：净膜裁边','粗蓝：1.0 / 0.8 mm 杆','细蓝：0.5 mm 翼脉','虚线：前后翼视觉分界','一侧整膜，虚线不裁开','根点：扑翼轴参考原点','根部夹持看实物舵盘','刻度内不包含装配余量']
        for i,n in enumerate(notes):
            put(c,x,(225-8*i)*mm,n,9.8)
        put(c,x,151*mm,'机头',9.5,BLUE)
        c.setStrokeColor(BLUE); c.setLineWidth(0.7)
        c.line(x+8*mm,135*mm,x+8*mm,148*mm)
        c.line(x+8*mm,148*mm,x+6*mm,145*mm)
        c.line(x+8*mm,148*mm,x+10*mm,145*mm)
        sx, sy=345*mm,50*mm
        c.setStrokeColor(INK); c.setLineWidth(0.7)
        c.line(sx,sy,sx+50*mm,sy); c.line(sx,sy,sx,sy+50*mm)
        c.line(sx,sy+50*mm,sx+3*mm,sy+50*mm)
        c.line(sx+50*mm,sy,sx+50*mm,sy+3*mm)
        put(c,sx,sy-5*mm,'横纵各50 mm',9.3)
        put(c,16*mm,7*mm,f'结构样翼，未做载荷/飞行验证  ·  {AUTHOR}  ·  {DATE}  ·  {index}/2',9,DIM)
        c.showPage()
    c.save()

def make_svg():
    f=HERE/'wing-pattern-r01.svg'
    pts=' '.join(f'{x},{y}' for x,y in OUTLINE)
    ss=[f'<svg xmlns="http://www.w3.org/2000/svg" width="620mm" height="290mm" viewBox="-310 -165 620 290">']
    for sign in (1,-1):
        ss.append(f'<g transform="scale({sign} 1) translate(12 0)">')
        ss.append(f'<polygon points="{pts}" fill="none" stroke="#142b38" stroke-width=".4"/>')
        for rid,d,a,b in RODS:
            ss.append(f'<line id="{sign}_{rid}" x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" stroke="#155978" stroke-width="{d}"/>')
        ss.append('<line x1="0" y1="5" x2="211" y2="27" stroke="#91b4c8" stroke-dasharray="3 2" stroke-width=".4"/>')
        ss.append('</g>')
    f.write_text('\n'.join(ss+['</svg>','']),encoding='utf-8')

def make_bom():
    with (HERE/'taobao-bom-r01.csv').open('w',encoding='utf-8-sig',newline='') as f:
        wr=csv.writer(f)
        wr.writerow(['采购时机','部件','淘宝关键词','数量','核对条件','淘宝搜索（非商品）'])
        for status,name,q,n,note in SHOP:
            wr.writerow([status,name,q,n,note,'https://s.taobao.com/search?q='+quote(q) if q else ''])
    with (HERE/'rod-cuts-r01.csv').open('w',encoding='utf-8-sig',newline='') as f:
        wr=csv.writer(f); wr.writerow(['编号','直径mm','展向起点mm','纵向起点mm','展向终点mm','纵向终点mm','单段理论长度mm','粗裁长度mm（留修边）','每侧件数','双侧件数'])
        for rid,d,a,b in RODS:
            l=math.dist(a,b)
            wr.writerow([rid,d,*a,*b,round(l,1),math.ceil(l)+2,1,2])

def make_report(m):
    w,h=A4; L=46; TW=w-2*L
    out=OUT/'butterfly-r01-prototype-and-procurement.pdf'
    c=canvas.Canvas(str(out),pagesize=(w,h),pageCompression=1)
    c.setAuthor(AUTHOR)
    c.setTitle('仿生蝴蝶 R01 初版设计与采购')
    lows=[]
    def page(num,title,sub):
        put(c,L,h-36,'仿生蝴蝶研发  /  R01',9,BLUE)
        put(c,L,h-77,title,22)
        return block(c,L,h-92,sub,TW,10,14,DIM)-15
    def end(num,y):
        assert y>=50,(num,y)
        lows.append(y)
        put(c,L,31,f'{AUTHOR}  ·  {DATE}  ·  设计与实测状态分列',9,DIM)
        c.setFont(FONT,9); c.drawRightString(w-L,31,f'{num} / 5')
        c.showPage()
    def P(y,s,size=10.5):
        return block(c,L,y,s,TW,size,15.2)-10

    y=page(1,'仿生蝴蝶初版设计','首轮样翼 W0.1  ·  电控沿用 V3-MB0.2 的接口方向  ·  机载 Type-C 目标保留')
    y=P(y,'先做一架双侧扑翼、手柄遥控、可继续轻量化的工程样机。现在能动手的是单侧翼组裁切和成套遥控样件采购。要交付“正常飞行”，须同时通过重量、带翼动力、气动力和遥控试飞；这份文件是工程初版，无实体实飞数据。')
    center=w/2; oy=y-116
    render_wing(c,center+7,oy,0.72,1)
    render_wing(c,center-7,oy,0.72,-1)
    c.setStrokeColor(INK); c.setFillColor(colors.HexColor('#B0C8D3'))
    c.roundRect(center-4,oy-50,8,75,3,fill=1,stroke=0)
    put(c,L,y+1,'W0.1 展开俯视示意  ·  机头向上  ·  本页不作裁切',8.7,DIM)
    y=oy-93
    y=table(c,L,y,['设计项','R01 起点','当前证据'],[
      ['外形','半透明双瓣翼、细翼脉、窄机身','沿用原视频关键帧的外观；颜色和灯光等试飞后'],
      ['几何',f'参考翼展 {m["span_m_nominal"]*1000:.0f} mm；每侧根尖 288 mm',f'裁切图净面积两侧合计 {m["total_area_m2"]:.4f} m²；轴距24 mm为设计假设'],
      ['飞重与结构','35 g 目标上限；每侧翼组 ≤3.2 g','独立胸架承力，PCB不当承力梁；最终实测称重'],
      ['驱动与遥控','左右独立驱动；2.4 GHz ELRS','先验证同版本套件或单侧 A06；自研飞控待集成'],
      ['机载充电','5 V Type-C，机内电池，插电禁翼','仍为产品要求；MB0.2尚未实现充电原理图和PCB'],
    ],[78,184,TW-262])
    y=label(c,L,y,'第一件先做右翼')
    y=P(y,'按单独的 A3 图以 100% 打印，核对横纵 50 mm 刻度；先用 12 μm PET，一侧整片裁切。按杆件编号粗裁，预留少量修边；先干配、再胶接小样、最后组翼。A3 图纸中的根点是设计参考，翼根夹接和电机孔位按到货实物定，不照图盲打孔。')
    end(1,y)

    y=page(2,'重量和动力计算','数字用于筛选方案；制造公差、气动、供电和带翼轨迹仍需实测。')
    y=table(c,L,y,['机上部件','预算 g','说明'],[[n,f'{g:.1f}',s] for n,g,s in MASS]+[['合计',f'{m["mass_budget_g"]:.1f}','预算，不是已测飞重；非机载夹具不计入']],[155,48,TW-203])
    wm=m['per_wing_mass_estimates']
    y=P(y,f'每侧净膜面积 {m["single_side_area_mm2"]/100:.1f} cm²；12 μm 膜约 {wm["PET_12_um_area_only_g"]:.2f} g，23 μm 约 {wm["PET_23_um_area_only_g"]:.2f} g。杆重按密度 1.50 g/cm³、名义杆径约 {wm["rod_nominal_g"]:.2f} g/侧，各直径加 0.1 mm 后约 {wm["rod_diameter_plus_0p1_g"]:.2f} g/侧；仍须计入胶、翼根、夹持及搭接。')
    wts=m['weight_N']; gate=m['weight_plus_20pct_N']
    y=P(y,f'35 g 重力 {wts:.3f} N；翼载 {m["wing_loading_N_per_m2"]:.2f} N/m²。整翼设计筛选门槛是代表性正常飞行姿态和来流下，全周期平均竖直力减测量误差后 ≥ {gate:.3f} N（1.2倍实测整机重量）。20%为本项目余量要求；还须检查平均前向净力与姿态控制。')
    y=table(c,L,y,['单边幅度与拍频','峰值角速度','角加速度','A06 纸面判断'],[
        [f'±{v["half_amplitude_deg"]}° / {v["Hz"]:g} Hz', f'{v["peak_deg_s"]:.0f} °/s',
         f'{v["peak_acc_rad_s2"]:.0f} rad/s²',j]
        for v,j in zip(m['waveforms'],['逐级接近的研究点','用于带翼验证的研究点','接近7.4 V空载标称','超过8.4 V空载标称'])
    ],[110,91,98,TW-299])
    v=m['waveforms'][1]
    y=P(y,f'正弦翼根角的峰速为 2π×拍频×幅度。A06 在 7.4 V 标称约 857 °/s（空载），333 Hz 是指令帧率。以 ±40°、2.5 Hz 作静气速度筛查，面积均方半径 {m["area_r2_m"]*1000:.0f} mm，气动力尺度 qS 约 {v["qS_N_proxy"]:.3f} N；承重需等效系数 {v["required_Cz_at_mg_proxy"]:.2f}，含余量需 {v["required_Cz_at_1p2mg_proxy"]:.2f}。该系数未知，不能从翼形或静气尺度推出真实升力。')
    y=P(y,'力矩也不能只看舵机标签。按假设单侧3.2 g、质量均方半径0.16 m，±40°、2.5 Hz仅惯性峰值约0.014 N·m；翼的气动阻力矩与摩擦另计。限速、负载电流、温升及翼根疲劳只能靠实物测试闭合。')
    end(2,y)

    y=page(3,'淘宝先买什么','点击表中搜索关键词打开淘宝搜索。型号依据原厂；未核实淘宝现货、店铺、价格或成都交期。')
    rows=[]
    for s,n,q,count,note in SHOP[:10]:
        rows.append([s,n,q,count,note])
    y0=y
    # Click zones are aligned to the same computed row heights as the table.
    widths=[55,65,144,83,TW-347]
    y=table(c,L,y,['时机','项目','搜索关键词','数量','核对点'],rows,widths,8.9)
    z=y0
    st=ParagraphStyle('measure',fontName=FONT,fontSize=8.9,leading=12.9,wordWrap='CJK')
    for i,row in enumerate([['时机','项目','搜索关键词','数量','核对点'],*rows]):
        ht=max(Paragraph(escape(str(v)),st).wrap(wi-15,800)[1] for v,wi in zip(row,widths))+13
        if i>0:
            xx=L+sum(widths[:2])
            c.linkURL('https://s.taobao.com/search?q='+quote(row[2]),(xx,z-ht,xx+widths[2],z),relative=0)
        z-=ht
    y=P(y,'已有打印机，用 H2C 做翼根试配和少量连接件。装配前缺的量具优先补齐；有条件借到示波器、限流电源和电流测量工具，可先借用，不必为了开工先买全套台架。',10)
    y=P(y,'A06不建议一次买两只作为正式飞行动力。确定走自研单侧验证时才买1只；先走套件基准路线则不必重复买A06。机载电池、充电模块、PCB暂缓。接收设备选国内适配版本并确认双方 ELRS 主版本相容。',10)
    end(3,y)

    y=page(4,'套件备选和自研主板','两条路径共用实测数据。原配基准先验证飞行，自研充电版按重量和电气边界替换。')
    y=label(c,L,y,'先飞起来的采购备选')
    y=P(y,'如最优先要拿到能试飞的首架，先询一套 CTorque V5 / BB-001 同版遥控配置。原厂 BB-001 清单含飞控、两舵机、翼布、碳杆、灯带和打印件；遥控器、接收机不含在套件里，电池和充电器也须确认。V5 原厂手册说明支持 ELRS；商品页本身不能证明你买到的同名套件就是 V5。')
    for title in ['CTorque 套件 BB-001 原厂','CTorque V5 官方装配说明']:
        line_link(c,L,y,title,REFS[title]);y-=16
    line_link(c,L,y,'淘宝搜索：CTorque V5 BB-001 遥控仿生蝴蝶', 'https://s.taobao.com/search?q='+quote(SHOP[10][2]));y-=22
    y=label(c,L,y,'可直接发给淘宝卖家的核对文字')
    y=block(c,L,y,'我要可自由飞行的同版双驱仿生蝴蝶。请给确切机型与飞控/固件版本，列出左右舵机、原配翼组、机架、接收机及手柄（注明协议）、电池准确规格和配套充电器。请给相同配置含电池称重、连续无支撑飞行及手柄转向视频，并确认发成都的预计到货日期。机身Type-C若支持，请说明是给机载电池充电还是仅调试；若可选，希望蓝色翼、无灯版本。',TW,10.5,15.3)-14
    y=P(y,'同版全套与连贯实飞证据对齐后才选；不混搭 V5、其它版飞控和随意的1S/2S电池。原装组件先飞出基线再替换，原厂宣传载重不能当本机可加重量认证。基准套件的充电方式按原厂规格，手柄 USB-C 不等于机载 USB-C。')
    y=label(c,L,y,'自研电控的接续路线')
    y=P(y,'Pocket M2 ELRS → EP2 TCXO（合规5 V供电）→ CRSF串口 → STM32F411 + LSM6DSO → 左右两路命令。初版按油门控制整体拍动、转向调左右差动、俯仰通过扑动中位偏置研究。方向、幅度与增益先做离线验证，再做固定测试；接口方案不是现成飞行固件。')
    y=P(y,'动力独立供电，不把 A06 接主板逻辑5 V，更不把 ACT_IN 短接电池。双驱同时启动/换向的峰值、电压跌落、温升和电池质量闭合后，才能定动力支路。普通2S的名义满充8.4 V；不把该数值当供电过冲上限。')
    y=P(y,'续航按电池端实测功率积分核算。例如平均8 W运行60秒需实际可用能量0.133 Wh，尚未计安全余量；8 W是算例。电池还必须在末段和双驱换向时保持电压，不因纸面能量够就选超小电池。')
    y=P(y,'充电保留 CHG0.1 要求：5 V Type-C、与电池匹配的保护/均衡/温度监测、VBUS 有效硬件禁动力及PWM、拔线重新解锁。BQ25887 快充/预充/终止最低设置为100/50/50 mA，不能先买来配未知小电池。MB0.2还不能下厂。')
    end(4,y)

    y=page(5,'实物验收和下一次反馈','从可制作样翼到正常遥控飞行，逐关保留记录。任一关未通过就修改后复测。')
    y=table(c,L,y,['顺序','现场怎么做','继续的条件'],[
      ['1  单侧样翼','到货量实物；对照图纸做一侧和胶接样片；先手动缓扫。','翼组≤3.2 g、无碰擦、没有剥离/松动。镜像件按同一图复做并比较重心与柔性。'],
      ['2  驱动负载','确认准确协议和供电后，从无翼、小幅、单翼到双翼。记录目标/实测轨迹、电压、电流、温升。','拟采用点的幅值偏差≤10%，逐步延长至3次各60 s；看峰值、复位、骨架强度。'],
      ['3  承重与控制','校准测力设备，完整双翼多周期测力，记录姿态、来流和误差。验证转向、俯仰效果与失联禁能。','同工况平均竖直力下界≥1.2倍实称重量；有推进和转向余量，无持续失控趋势。'],
      ['4  完整试飞','先做低风险短段，自有电池、无线手柄、无牵引；逐步延长。','最终目标：独立5次各≥60秒，能转弯、爬升和下降。实际配置与记录对应。'],
      ['5  机内充电','自研飞控和充电正式版上电后，验各节电压、充满/故障、互锁和重新解锁。','完整机载配置复称并复飞；明确是否达到可充电且可持续遥控飞行。'],
    ],[91,194,TW-285],9.2)
    y=P(y,'下一次只需要你提供：淘宝商品规格、卖家给的同版整机/配件重量、成都交期。实物到手再提供舵机/舵盘照片、安装孔与轴尺寸、薄膜厚度及秤读数；据此完成翼根配合、冻结电池范围和下一版主板。若套件证据不足，先买通用材料与手柄，完成样翼原件。')
    y=label(c,L,y,'核查资料')
    reflist=list(REFS)
    for i,title in enumerate(reflist):
        line_link(c,L+(i%2)*249,y-(i//2)*15,title,REFS[title],9.2)
    y-=15*((len(reflist)+1)//2)+6
    y=P(y,'视频依据为此前保留的关键帧，仅用于外观参考。论文 AirPulse 的飞行结果属于原机；此处未套用其升力、功耗或续航。',9.8)
    end(5,y)
    c.save()
    return lows

if __name__=='__main__':
    m=metrics()
    assert m['span_m_nominal']==0.6
    assert math.isclose(m['mass_budget_g'], BUDGET_G)
    assert 0.085<m['total_area_m2']<0.120
    assert all(0 <= x <= 288 for x,y in OUTLINE)
    (HERE/'design-r01.json').write_text(json.dumps({'outline_outboard_and_aft_mm':OUTLINE,'rods_mm':RODS,'mass_budget':MASS,'calculations':m},ensure_ascii=False,indent=2)+'\n')
    make_bom()
    make_svg()
    make_cut()
    print(json.dumps({'metrics':m,'report_bottom_margins_pt':make_report(m)},ensure_ascii=False,indent=2))
