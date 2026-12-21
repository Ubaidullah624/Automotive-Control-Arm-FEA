"""Generate exact B-rep STEP models using CadQuery (mm). Optional regeneration only."""
from pathlib import Path
import math,csv
import cadquery as cq
ROOT=Path(__file__).resolve().parent
OUT=[(-35,-95),(35,-95),(290,-38),(310,-18),(310,18),(290,38),(35,95),(-35,95)]
THICKNESSES=[6,8,10,12,14,16,18]
def make_arm(t):
    solid=cq.Workplane("XY").polyline(OUT).close().extrude(t)
    for x,y,r in [(0,-65,15),(0,65,15),(280,0,14)]:
        cutter=cq.Workplane("XY").center(x,y).circle(r).extrude(t+2,both=True)
        solid=solid.cut(cutter)
    cutter=cq.Workplane("XY").center(95,0).ellipse(48,35).extrude(t+2,both=True)
    return solid.cut(cutter).clean()
if __name__=="__main__":
    cad=ROOT/"CAD"; cad.mkdir(exist_ok=True)
    rows=[]
    for t in THICKNESSES:
        model=make_arm(t)
        assert len(model.solids().vals())==1 and model.val().isValid()
        assert len(model.faces("%CYLINDER").vals())==3, "Expected 3 exact cylindrical bores."
        path=cad/("control_arm_%02dmm.step"%t)
        cq.exporters.export(model,str(path))
        reread=cq.importers.importStep(str(path))
        assert len(reread.solids().vals())==1 and reread.val().isValid()
        volume=model.val().Volume()
        assert abs(reread.val().Volume()-volume)<1e-5*volume
        rows.append([t,volume,volume*7.85e-6])
        print(path.name,len(model.faces().vals()),volume,volume*7.85e-6)
        if t==18:
            for f in model.faces("%CYLINDER").vals():
                print("bore",f.Center().toTuple(),"area",f.Area())
            cq.exporters.export(model,str(cad/"control_arm_preview.svg"),opt={"width":900,"height":520,"marginLeft":20,"marginTop":20,"showAxes":False,"projectionDir":(0.7,-1,1.3),"showHidden":False})
    with open(cad/"geometry_mass.csv","w",newline="") as f:
        writer=csv.writer(f);writer.writerow(["thickness_mm","exact_CAD_volume_mm3","mass_kg_at_7850_kg_m3"]);writer.writerows(rows)
