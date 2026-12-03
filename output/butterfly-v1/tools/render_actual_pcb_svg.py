#!/usr/bin/env python3
"""Preview actual exported copper pad coordinates; no routing or geometry is invented."""
import pathlib,json,math,html,xml.etree.ElementTree as ET
ROOT=pathlib.Path(__file__).resolve().parents[1];D=json.loads((ROOT/'engineering/actual-pcb-final-inventory.json').read_text());S=.0254;PPM=45
OUT=ROOT/'eda';OUT.mkdir(exist_ok=True)
def esc(x):return html.escape(str(x))
def panel(layer,ox=0,oy=0):
 cs=[c for c in D['components'] if c['layer']==layer];count=sum(len(c['pads']) for c in cs);title='正面 · TOP' if layer==1 else '背面 · BOTTOM';sub=f'{len(cs)} 个器件 · {count} 个焊盘'+(' · 翻板视角' if layer==2 else '')
 a=[f'<g transform="translate({ox},{oy})">',f'<text x="18" y="28" class="pt">{title}</text>',f'<text x="18" y="54" class="ps">{sub}</text>']
 bx,by=25,92;bw,bh=22*PPM,14*PPM
 a += [f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" fill="#123f3b" stroke="#32645e" stroke-width="2"/>']
 def xy(x,y):return bx+(22-x if layer==2 else x)*PPM,by+(14-y)*PPM
 for c in cs:
  for q in c['pads']:
   x,y=xy(q['x']*S,q['y']*S);shape=q['shape'];w,h=shape[1]*S*PPM,shape[2]*S*PPM;angle=q['rotation'] if layer==2 else -q['rotation'];tip=esc(c['ref']+'.'+str(q['number'])+' · '+(q.get('net') or 'NC'))
   if shape[0]=='ELLIPSE':tag=f'<ellipse cx="0" cy="0" rx="{w/2:.4f}" ry="{h/2:.4f}"/>'
   else:
    rx=min(w,h)/2 if shape[0]=='OVAL' else (float(shape[3])*S*PPM if len(shape)>3 else 0)
    tag=f'<rect x="{-w/2:.4f}" y="{-h/2:.4f}" width="{w:.4f}" height="{h:.4f}" rx="{rx:.4f}"/>'
   a.append(f'<g class="copper" data-pad="{esc(c["ref"])}.{esc(q["number"])}" transform="translate({x:.4f},{y:.4f}) rotate({angle})"><title>{tip}</title>{tag}</g>')
 for c in cs:
  # Reference annotations at pad-array center; these annotations are not manufacturing silkscreen.
  x=sum(q['x'] for q in c['pads'])/len(c['pads'])*S;y=sum(q['y'] for q in c['pads'])/len(c['pads'])*S;x,y=xy(x,y)
  a.append(f'<text class="ref" x="{x:.3f}" y="{y:.3f}">{esc(c["ref"])}</text>')
 a += [f'<path d="M {bx},{by+bh+28} H {bx+bw}" stroke="#8a9698"/><path d="M {bx},{by+bh+22} V {by+bh+34} M {bx+bw},{by+bh+22} V {by+bh+34}" stroke="#8a9698"/>',f'<text x="{bx+bw/2}" y="{by+bh+50}" class="dim">22 mm</text>',f'<text x="{bx+bw+22}" y="{by+bh/2}" class="dim" transform="rotate(-90 {bx+bw+22} {by+bh/2})">14 mm</text>','</g>']
 return '\n'.join(a)
style='''<style>text{font-family:Arial,"PingFang SC","Noto Sans CJK SC",sans-serif}.title{font-size:34px;font-weight:700;fill:#173b37}.sub{font-size:19px;fill:#546663}.pt{font-size:24px;font-weight:700;fill:#173b37}.ps{font-size:17px;fill:#667a76}.copper{fill:#eac879}.ref{font-size:13px;font-weight:700;text-anchor:middle;dominant-baseline:central;fill:#123f3b;stroke:#ebf3e8;stroke-width:3px;paint-order:stroke;stroke-linejoin:round}.dim{font-size:16px;text-anchor:middle;fill:#677975}.foot{font-size:16px;fill:#667a76}</style>'''
def svg(width,height,inside):return f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">{style}<rect width="100%" height="100%" fill="#f6f7f2"/>{inside}</svg>'
for l,name in [(1,'TOP'),(2,'BOTTOM')]:
 data=svg(1080,845,panel(l,10,14)+'<text x="35" y="817" class="foot">实际铜焊盘位置 · 位号仅为预览标注 · 未布线工程草稿</text>');f=OUT/f'Butterfly-V1-PCB-{name}-actual.svg';f.write_text(data);ET.parse(f)
body='<text x="45" y="58" class="title">Butterfly V1 · 机载控制板布局初版</text><text x="45" y="92" class="sub">22 × 14 mm · 4 层 · 52 个器件 · 183 个实际焊盘</text>'+panel(1,20,130)+panel(2,1130,130)+'<text x="45" y="975" class="foot">已核对实际焊盘网络、跨器件铜间距及板边 0.15 mm；当前未布线、未覆铜，完整 PCB DRC 尚未完成。</text><text x="45" y="1002" class="foot">来源：EDA 最终 PCB inventory。预览保留真实焊盘位置与尺寸；位号为阅读标注，非制造丝印。</text>'
f=OUT/'Butterfly-V1-PCB-layout-actual-preview.svg';f.write_text(svg(2215,1030,body));ET.parse(f)
print('Saved3SVGs;183pad elements in combined preview.');assert len(ET.parse(f).findall('.//*[@data-pad]'))==183
