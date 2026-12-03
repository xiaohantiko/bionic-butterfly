"""Render the top placement from the loaded board's actual footprint courtyards."""
import json
import sys
from html import escape
from pathlib import Path
from build_layout import parse,entries,get,name,bounds

def main():
    folder=Path(sys.argv[1])
    board=parse((folder/'placement.kicad_pcb').read_text())
    design=json.loads((folder.parent/'design.json').read_text())
    groups={c['ref']:c['sheet'] for c in design['components']}
    values={c['ref']:c['value'] for c in design['components']}
    plan=json.loads((folder/'placement.json').read_text())
    palette={'core':'#5674bc','charge':'#4b9580','actuator':'#d57a42','sense':'#95667c','power':'#4d8daa','isolate':'#3a9094','usb':'#4b9580','inhibit':'#957458'}
    tags={'U1':'主控','U2':'IMU','U3':'5 V','U4':'3.3 V','J11':'USB-C','U20':'升压','U21':'充电','J4':'遥控','J1':'电池','J7':'左舵机','J8':'右舵机','Q1':'供电','U19':'PWM许可','R14':'分流'}
    width,height=plan['width'],plan['height'];s=10;x0=35;y0=90
    svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="780" height="720" viewBox="0 0 780 720"><rect width="780" height="720" rx="8" fill="#f5f8fa"/><g font-family="Arial, PingFang SC, sans-serif"><text x="35" y="36" fill="#162f45" font-size="24">MB0.5 完整台架板 · 器件顶视图</text><text x="35" y="61" fill="#435869" font-size="15">70 × 56 mm　|　六层　|　147 位号　|　赵栩晗</text><rect x="{x0}" y="{y0}" width="{s*width}" height="{s*height}" rx="2" fill="#fff" stroke="#234a5f" stroke-width="2"/>']
    for fp in entries(board,'footprint'):
        ref=name(next(n[2] for n in entries(fp,'property') if name(n[1])=='Reference'))
        xx,yy=map(float,get(fp,'at')[1:3]);xx=(xx-100)*s+x0;yy=(yy-100)*s+y0
        left,top,right,bottom=bounds(fp);color=palette[groups[ref]]
        svg.append(f'<g><title>{escape(ref)} · {escape(values[ref])}</title><rect x="{xx+left*s:.2f}" y="{yy+top*s:.2f}" width="{(right-left)*s:.2f}" height="{(bottom-top)*s:.2f}" rx="1.4" fill="{color}" fill-opacity=".85"/>')
        size=10 if ref in tags else 7
        svg.append(f'<text x="{xx:.2f}" y="{yy+size/3:.2f}" fill="white" font-weight="bold" text-anchor="middle" font-size="{size}">{ref}</text>')
        if ref in tags and (right-left)*s>=32:
            svg.append(f'<text x="{xx:.2f}" y="{yy+size*1.35:.2f}" fill="white" text-anchor="middle" font-size="8">{tags[ref]}</text>')
        svg.append('</g>')
    svg.extend(['<text x="35" y="686" fill="#435869" font-size="14">色块为器件封装庭院，透明边缘不代表板材裁切；实物待测试。</text>','</g></svg>'])
    (folder/'assembly-map.svg').write_text('\n'.join(svg)+'\n',encoding='utf-8')

if __name__=='__main__':main()
