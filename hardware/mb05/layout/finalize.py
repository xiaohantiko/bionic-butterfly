"""Add candidate reference copper areas; then refill and inspect using KiCad."""
import argparse
from pathlib import Path
import json
from build_layout import parse, serialize, entries, uid, name

def main():
    ap=argparse.ArgumentParser();ap.add_argument('board',type=Path);args=ap.parse_args()
    board=parse(args.board.read_text())
    for trace in entries(board,'segment'):
        width=entries(trace,'width')[0]
        if float(width[1]) < .15:width[1]='0.15'
    nets={name(node[2]):node[1] for node in entries(board,'net')}
    plan=json.loads((args.board.parent/'placement.json').read_text())
    right=100+plan['width'];bottom=100+plan['height']
    power_layers=[('In3.Cu','5V'),('In4.Cu','GND')] if plan['width']>50 else []
    for layer,net in [('F.Cu','GND'),('In1.Cu','GND'),('In2.Cu','3V3'),('B.Cu','GND')]+power_layers:
        label=f'(net {nets[net]})(net_name "{net}")' if nets else f'(net "{net}")'
        zone=parse(f'(zone {label}(layer "{layer}")(uuid {uid("zone/"+layer)})(hatch edge 0.508)(connect_pads yes (clearance 0.18))(min_thickness 0.16)(fill yes (thermal_gap 0.18)(thermal_bridge_width 0.22)(island_removal_mode 0))(polygon (pts (xy 100 100)(xy {right} 100)(xy {right} {bottom})(xy 100 {bottom}))))')
        board.append(zone)
    args.board.write_text('(kicad_pcb\n'+'\n'.join(serialize(row) for row in board[1:])+'\n)\n')

if __name__=='__main__':main()
