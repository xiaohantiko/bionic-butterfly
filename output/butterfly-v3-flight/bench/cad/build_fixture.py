#!/usr/bin/env python3
"""Export ground fixture parts and inspect STL closure, bounds and volume."""
import json,subprocess,os,shutil
from pathlib import Path
from mesh_check import inspect
HERE=Path(__file__).resolve().parent
OPENSCAD=os.environ.get('BUTTERFLY_OPENSCAD') or shutil.which('openscad') or '/usr/local/bin/openscad'
SCAD=HERE/'single_wing_fixture.scad'
items=[]
for part,size in [('base',[120,100,8]),('riser',[76,36,110]),('plate',[68,80,6]),('clamp_bar',[42,8,4])]:
 out=HERE/(part+'.stl')
 r=subprocess.run([OPENSCAD,'-o',str(out),'-D','PART="'+part+'"',str(SCAD)],capture_output=True,text=True)
 (HERE/(part+'-export.log')).write_text(r.stdout+r.stderr)
 r.check_returncode();item=inspect(out)
 assert all(abs(a-b)<.003 for a,b in zip(item['size_mm'],size)),item
 items.append(item)
for part in ('assembly','exploded'):
 # Fixed orthographic camera leaves space above/below the exploded assembly.
 r=subprocess.run([OPENSCAD,'-o',str(HERE/(part+'.png')),'-D','PART="'+part+'"','--imgsize','1400,1100','--camera','0,45,62,65,0,25,520','--projection','o','--colorscheme','Tomorrow',str(SCAD)],capture_output=True,text=True)
 (HERE/(part+'-preview.log')).write_text(r.stdout+r.stderr);r.check_returncode()
report={'status':'PASS_GEOMETRY_ONLY','parts':items,'m3NominalClearanceMm':3.5,'plateBottomAdjustmentMm':[26,54],'candidateBodyEnvelopeMm':[20,8,18],'purpose':'Ground single-wing motion testing only; no force measurement','structuralLoadTested':False,'slicerVerified':False,'actuallyPrinted':False,'actualMotorMountingHolesKnown':False}
configs=[]
for bottom in (26,40,54):
 bolts=[62-bottom,94-bottom];clamp=bottom+40
 assert all(8<=z<=68 for z in bolts)
 assert 44.5<=clamp<=97.5
 assert 40<=bottom+32 and bottom+48<=102
 configs.append({'plateBottomMm':bottom,'riserBoltsInPlateMm':bolts,'clampCenterWorldMm':clamp,'strapOpeningWorldRangeMm':[bottom+32,bottom+48]})
report['assemblyInterfaceChecks']={'fourM3AdjustmentBoltsAlignedAtTravelLimits':True,'clampNutAnd9mmWasherAccessAtDefaultBarCenter':True,'strapAccessAcrossPlateTravel':True,'checkedConfigurations':configs,'scope':'Parametric coordinates only; no actual hardware fit, strength or wing sweep verification'}
(HERE/'geometry-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(report,ensure_ascii=False,indent=2))
