"""Run inside the Python shipped with KiCad. Read back actual PCB pads and copper."""
import argparse
import collections
import hashlib
import json
from pathlib import Path

import pcbnew


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('board',type=Path)
    parser.add_argument('--export-dsn',type=Path)
    parser.add_argument('--import-ses',type=Path)
    parser.add_argument('--result',type=Path)
    args=parser.parse_args()
    board=pcbnew.LoadBoard(str(args.board.resolve()))
    if args.export_dsn: assert pcbnew.ExportSpecctraDSN(board,str(args.export_dsn.resolve()))
    if args.import_ses:
        assert pcbnew.ImportSpecctraSES(board,str(args.import_ses.resolve()))
        assert pcbnew.SaveBoard(str(args.board.resolve()),board)
        board=pcbnew.LoadBoard(str(args.board.resolve()))
    if not args.result:return
    design=args.board.resolve().parent.parent/'design.json'
    expected={(c['ref'],p['number']):p['net'] or '' for c in json.loads(design.read_text())['components'] for p in c['pins']}
    actual={}
    for part in board.GetFootprints():
        for pad in part.Pads():
            if not pad.GetNumber():continue
            key=(part.GetReference(),pad.GetNumber())
            net=pad.GetNetname()
            assert actual.get(key,net)==net
            actual[key]=net
    assert actual==expected,[(key,actual.get(key),expected.get(key)) for key in actual.keys()|expected.keys() if actual.get(key)!=expected.get(key)]
    tracks=list(board.GetTracks())
    lengths=collections.Counter()
    for track in tracks:
        if track.GetClass()=='PCB_TRACK':
            lengths[track.GetNetname()]+=pcbnew.ToMM(track.GetLength())
    fid=board.GetBoardEdgesBoundingBox()
    outline=next(shape for shape in board.GetDrawings() if shape.GetLayer()==pcbnew.Edge_Cuts)
    report=dict(engine=pcbnew.GetBuildVersion(),design_sha256=digest(design),board_sha256=digest(args.board),
                footprint_count=len(board.GetFootprints()),logical_pin_count=len(actual),named_nets=len({n for n in actual.values() if n}),
                pcbnet_matches_all_logical_pins=True,thickness_mm=pcbnew.ToMM(board.GetDesignSettings().GetBoardThickness()),
                outline_centerline_mm=[pcbnew.ToMM(abs(outline.GetEndX()-outline.GetStartX())),pcbnew.ToMM(abs(outline.GetEndY()-outline.GetStartY()))],
                outline_including_ink_mm=[pcbnew.ToMM(fid.GetWidth()),pcbnew.ToMM(fid.GetHeight())],copper_layers=board.GetCopperLayerCount(),
                track_types=dict(collections.Counter(x.GetClass() for x in tracks)),
                lengths_mm={n:round(v,3) for n,v in sorted(lengths.items())},fabrication_release=False)
    args.result.write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':main()
