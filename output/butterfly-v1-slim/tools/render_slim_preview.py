#!/usr/bin/env python3
"""Render actual EDA inventory pads at their real size. No tracks fabricated."""
from pathlib import Path
import json,math,html,subprocess,xml.etree.ElementTree as ET
R=Path(__file__).resolve().parents[1];O=R/'eda';S=.0254;PPM=32;W=10;H=28
D=json.loads((R/'engineering/actual-slim-pcb-inventory.json').read_text())
def esc(x):return html.escape(str(x))
style='''<style>text{font-family:Arial,"PingFang SC",sans-serif}.title{font-size:30px;font-weight:700;fill:#173e38}.sub{font-size:18px;fill:#56736c}.pt{font-size:22px;font-weight:700;fill:#173e38}.ps{font-size:15px;fill:#687b75}.ref{font-size:11px;font-weight:700;text-anchor:middle;dominant-baseline:central;fill:#183e36;stroke:#fafcf3;stroke-width:2.3px;paint-order:stroke}.dim{font-size:16px;fill:#59726a;text-anchor:middle}.foot{font-size:16px;fill:#65776f}</style>'''
def base(w,h,b):return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{style}<rect width="100%" height="100%" fill="#f5f6f0"/>{b}</svg>'
def panel(layer,ox,oy):
 cs=[c for c in D['components'] if c['layer']==layer];n=sum(len(c['pads']) for c in cs);bx=24;by=82;bw=W*PPM;bh=H*PPM
 a=[f'<g transform="translate({ox},{oy})"><text x="24" y="26" class="pt">'+('正面 · TOP' if layer==1 else '背面 · BOTTOM')+'</text>',f'<text x="24" y="53" class="ps">{len(cs)} 个元件/接口 · {n} 个焊盘'+(' · 翻板视角' if layer==2 else '')+'</text>',f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" fill="#153f38" stroke="#678176" stroke-width="1.2"/>']
 def xy(x,y):return bx+(W-x if layer==2 else x)*PPM,by+(H-y)*PPM
 for c in cs:
  for p in c['pads']:
   x,y=xy(p['x']*S,p['y']*S);q=p['shape'];w=q[1]*S*PPM;h=q[2]*S*PPM;rot=p['rotation'] if layer==2 else -p['rotation']
   tip=esc(f"{c['ref']}.{p['number']} · {p.get('net') or 'NC'}")
   if q[0]=='ELLIPSE':tag=f'<ellipse rx="{w/2}" ry="{h/2}"/>'
   else:tag=f'<rect x="{-w/2}" y="{-h/2}" width="{w}" height="{h}" rx="{min(w,h)/2 if q[0]=="OVAL" else (q[3]*S*PPM if len(q)>3 else 0)}"/>'
   a.append(f'<g fill="#e9c77d" data-pad="{c["ref"]}.{p["number"]}" transform="translate({x},{y}) rotate({rot})"><title>{tip}</title>{tag}</g>')
 for c in cs:
  x,y=xy(sum(p['x'] for p in c['pads'])/len(c['pads'])*S,sum(p['y'] for p in c['pads'])/len(c['pads'])*S)
  a.append(f'<text x="{x}" y="{y}" class="ref">{esc(c["ref"])}</text>')
 a.extend([f'<path d="M{bx},{by+bh+22}h{bw} M{bx},{by+bh+17}v10 M{bx+bw},{by+bh+17}v10" stroke="#809189"/>',f'<text x="{bx+bw/2}" y="{by+bh+45}" class="dim">宽 {W} mm</text>',f'<text class="dim" x="{bx+bw+28}" y="{by+bh/2}" transform="rotate(-90 {bx+bw+28} {by+bh/2})">长 {H} mm</text>','</g>'])
 return ''.join(a)
body='<text x="44" y="52" class="title">Butterfly V1 Slim · 长条控制板初版</text><text x="44" y="84" class="sub">10 × 28 mm · 4层 · 厚度设定0.4 mm · 相同52元件/接口</text>'+panel(1,42,112)+panel(2,495,112)+'<text x="44" y="1200" class="foot">实际EDA焊盘布局；位号为阅读标注。尚未布线、覆铜或打样。</text><text x="44" y="1227" class="foot">尺寸为本次设计目标，不是从视频测量得到；整机翼展未在此版缩放。</text>'
f=O/'Butterfly-V1-Slim-layout.png';s=f.with_suffix('.svg');s.write_text(base(940,1260,body));assert len(ET.parse(s).findall('.//*[@data-pad]'))==183
subprocess.run(['/opt/homebrew/bin/rsvg-convert',str(s),'-o',str(f)],check=True)
# Scale comparison uses exactly 22 pixels per millimetre for both board outlines.
p=22;body='<text x="40" y="52" class="title">实际尺寸对比 · 同一比例</text><text x="40" y="85" class="sub">新板更窄、更长；面积减少9.1%，并非等比例缩小元件。</text>'
body+=f'<rect x="40" y="320" width="{22*p}" height="{14*p}" rx="0" fill="#d7ded7" stroke="#728780"/><text x="282" y="290" class="pt" text-anchor="middle">原版 22 × 14 mm</text><text x="282" y="660" class="dim">面积308 mm²</text>'
body+=f'<rect x="600" y="150" width="{10*p}" height="{28*p}" fill="#173f38"/><text x="710" y="126" class="pt" text-anchor="middle">长条版 10 × 28 mm</text><text x="710" y="800" class="dim">面积280 mm²</text>'
body+='<text x="40" y="820" class="foot">保护罩另按12 × 30 × 6 mm设计；仅包住控制板，不含电池和扑翼机构。</text>'
s=O/'Butterfly-V1-Slim-size-comparison.svg';s.write_text(base(900,860,body));subprocess.run(['/opt/homebrew/bin/rsvg-convert',str(s),'-o',str(s.with_suffix('.png'))],check=True)
print('Rendered actual layout and same-scale comparison.')
