# ANSYS Mechanical scripting editor ONLY (inside Workbench Static Structural).
# No external Python packages needed. Open a NEW Static Structural system,
# import the chosen control_arm_XXmm.step in Geometry, open Model, then run this script.
# Each requested mesh/case is solved and exported; the tree retains last solution.
# Run in the existing verified 12 mm system B. Assumed independent zero-to-peak cycles.
CASE_NAMES = ["longitudinal", "lateral"]  # independent load cases
MESH_CONFIGS_MM = [(4.0, 1.8)]  # global, local bore
MAX_MESH_COUNT = 120000         # conservative pre-solve budget
SOLVE_NOW = True
MATERIAL_NAME = "Structural Steel"  # standard Workbench Engineering Data

import os
import math
import time
import csv
import System
DESIGN_LIFE = 1000000.0  # assumed cycles, not measured vehicle duty

CASES = {"longitudinal": (12000.0, 0.0), "lateral": (0.0, 8000.0)}
AREA_MM2 = 41027.65829611596  # exact CAD cross section
MODEL = ExtAPI.DataModel.Project.Model

def log(msg):
    print(str(msg))
    ExtAPI.Log.WriteMessage(str(msg))

def coords(face):
    p = face.Centroid
    try:
        return (float(p[0]), float(p[1]), float(p[2]))
    except Exception:
        return (float(p.X), float(p.Y), float(p.Z))

def one_named(name):
    items = list(ExtAPI.DataModel.GetObjectsByName(name))
    if len(items) > 1:
        raise Exception("Multiple objects named " + name + "; use a new system.")
    return items[0] if items else None

def selection(ids):
    si = ExtAPI.SelectionManager.CreateSelectionInfo(SelectionTypeEnum.GeometryEntities)
    si.Ids = list(ids)
    return si

def create_or_update_ns(name, ids):
    ns = one_named(name)
    if ns is None:
        ns = MODEL.AddNamedSelection()
        ns.Name = name
    ns.Location = selection(ids)
    return ns

def identify_bores():
    bodies = []
    for asm in ExtAPI.DataModel.GeoData.Assemblies:
        for part in asm.Parts:
            for body in part.Bodies:
                bodies.append(body)
    if len(bodies) != 1:
        raise Exception("Expected exactly ONE imported solid. Open a fresh Static Structural system with the supplied STEP.")
    body = bodies[0]
    faces = list(body.Faces)
    highest_x = max(coords(f)[0] for f in faces)
    factors = [1.0, 1000.0, 10.0, 25.4, 304.8, 0.001]
    scale = min(factors, key=lambda a: abs(highest_x*a - 310.0))
    if abs(highest_x*scale-310.0) > 1.0:
        raise Exception("Unexpected geometry dimensions/orientation. Import the original supplied STEP in mm without transformations.")
    volume_mm3 = float(body.Volume)*scale**3
    thickness = volume_mm3/AREA_MM2
    expected = [6,8,10,12,14,16,18]
    nearest = min(expected, key=lambda t: abs(t-thickness))
    if abs(nearest-thickness) > .05:
        raise Exception("Geometry volume does not match the supplied arm: " + str(volume_mm3))
    groups = [[],[],[]]
    group_areas = [0.0,0.0,0.0]
    centers = [(0.0,-65.0,15.0),(0.0,65.0,15.0),(280.0,0.0,14.0)]
    for face in faces:
        x,y,z = [v*scale for v in coords(face)]
        kind = str(face.SurfaceType).lower()
        log("Face {0}: {1}, centroid mm {2:.3f}, {3:.3f}, {4:.3f}".format(face.Id,kind,x,y,z))
        if "cyl" not in kind:
            continue
        for i,(cx,cy,r) in enumerate(centers):
            # Also permits imported cylinders split into two/three sectors.
            if math.sqrt((x-cx)**2+(y-cy)**2) <= r+0.25 and abs(z-thickness/2.) < 0.25:
                groups[i].append(int(face.Id))
                group_areas[i] += float(face.Area)*scale**2
    for i,(_,_,r) in enumerate(centers):
        expect_area = 2.0*math.pi*r*thickness
        if not groups[i] or abs(group_areas[i]/expect_area-1.0) > 0.04:
            raise Exception("Could not safely scope bore {0}. Expected area {1}, found {2}. Send screenshot of log and geometry; no load was applied.".format(i+1,expect_area,group_areas[i]))
    if len(set(groups[0]+groups[1]+groups[2])) != sum(len(g) for g in groups):
        raise Exception("Bore scoping overlapped unexpectedly.")
    log("Verified geometry thickness: {0:.3f} mm; exact CAD mass at 7850 kg/m3: {1:.4f} kg".format(thickness,volume_mm3*7.85e-6))
    return groups[0]+groups[1],groups[2],nearest,volume_mm3

def make_or_update(name, creator):
    obj = one_named(name)
    if obj is None:
        obj = creator()
        obj.Name = name
    return obj

def set_components(load, fx, fy):
    # Radial bearing load on cylindrical bore, not an ordinary surface Force.
    load.DefineBy = LoadDefineBy.Components
    # Current API supports both SetDiscreteValue and list assignment.
    for field, magnitude in [(load.XComponent,fx),(load.YComponent,fy),(load.ZComponent,0.0)]:
        field.Output.DiscreteValues = [Quantity("{0} [N]".format(magnitude))]

def export_plot(result, path):
    try:
        result.Activate()
        Graphics.Camera.SetFit()
        settings = Ansys.Mechanical.Graphics.GraphicsImageExportSettings()
        settings.CurrentGraphicsDisplay = False
        settings.Width = 1600
        settings.Height = 1000
        Graphics.ExportImage(path, GraphicsImageExportFormat.PNG, settings)
    except Exception as exc:
        log("Image export unavailable; take screenshot manually: " + str(exc))

def choose_enum(obj, prop, accepted):
    # Discover exact enum spellings from the installed Mechanical version.
    current = getattr(obj, prop)
    enum_type = current.GetType()
    names = list(System.Enum.GetNames(enum_type))
    def normal(name):
        return "".join(c for c in str(name).lower() if c.isalnum())
    for name in names:
        if normal(name) in accepted:
            setattr(obj, prop, System.Enum.Parse(enum_type, name))
            log(prop + ": " + str(getattr(obj, prop)))
            return
    raise Exception("Could not identify " + prop + ". Available options: " + ", ".join(str(n) for n in names))

def checked_result(result, prop):
    if not result.IsSolved:
        raise Exception("Fatigue result not solved: " + result.Name + ". Inspect Mechanical Messages.")
    value = getattr(result, prop)
    if value is None:
        raise Exception("Missing result: " + result.Name)
    return str(value)

def run():
    if not CASE_NAMES or any(case not in CASES for case in CASE_NAMES):
        raise Exception("Use longitudinal and/or lateral cases only.")
    if not MESH_CONFIGS_MM or any(g<=0 or h<=0 or h>=g for g,h in MESH_CONFIGS_MM):
        raise Exception("Specify positive global/local sizes; local must be smaller.")
    if len(MODEL.Analyses) != 1:
        raise Exception("Open a new Workbench Static Structural system with one analysis.")
    analysis = MODEL.Analyses[0]
    if not hasattr(analysis, "AddBearingLoad"):
        raise Exception("The active analysis is not the expected Static Structural environment.")
    support_ids, load_ids, thickness, volume = identify_bores()
    if thickness != 12:
        raise Exception("Open the 12 mm candidate model (system B) before running.")
    # Do not silently add to a pre-existing, different simulation.
    permitted = ["CA Fixed Chassis Bores", "CA Bearing Load"]
    known_loads = ["FixedSupport","BearingLoad","Force","RemoteForce","Displacement","RemoteDisplacement","Pressure"]
    for child in list(analysis.Children):
        category = str(child.DataModelObjectCategory)
        if category in known_loads and child.Name not in permitted:
            raise Exception("Existing unrelated boundary condition: "+child.Name+". Use a clean system.")
    ExtAPI.DataModel.Project.UnitSystem = UserUnitSystemType.StandardNMM
    bodies = list(ExtAPI.DataModel.GetObjectsByType(DataModelObjectCategory.Body))
    if len(bodies) != 1:
        raise Exception("Expected one Mechanical body.")
    bodies[0].Material = MATERIAL_NAME
    chassis = create_or_update_ns("CA Chassis Bores",support_ids)
    tip = create_or_update_ns("CA Ball Joint Bore",load_ids)
    bore_faces = create_or_update_ns("CA Local Mesh Bores",support_ids+load_ids)
    local_size = make_or_update("CA Bore Local Sizing",MODEL.Mesh.AddSizing)
    local_size.Location = bore_faces
    try:
        local_size.Behavior = SizingBehavior.Hard
    except Exception as exc:
        log("Hard sizing unavailable; using current sizing behavior: "+str(exc))
    support = make_or_update("CA Fixed Chassis Bores",analysis.AddFixedSupport)
    support.Location = chassis
    bearing = make_or_update("CA Bearing Load",analysis.AddBearingLoad)
    bearing.Location = tip
    solution = analysis.Solution
    disp = make_or_update("CA Total Deformation",solution.AddTotalDeformation)
    vm = make_or_update("CA Equivalent Stress",solution.AddEquivalentStress)
    reaction = make_or_update("CA Chassis Reaction",solution.AddForceReaction)
    reaction.BoundaryConditionSelection = support

    # Stress-life postprocessing of the linear static results.
    fatigue = make_or_update("CA Fatigue Tool", solution.AddFatigueTool)
    # AnalysisType is the time-domain stress/strain-life selector.
    # MethodSelection is reserved for random vibration fatigue.
    choose_enum(fatigue, "AnalysisType", ["stresslife", "stress", "stresslifemethod"])
    choose_enum(fatigue, "LoadingType", ["zerobased"])
    choose_enum(fatigue, "MeanStressTheory", ["goodman"])
    choose_enum(fatigue, "StressComponent", ["equivalent", "equivalentstress", "equivalentvonmises", "vonmises", "vonmisesstress", "equivalentvonmisesstress", "fatiguetoolvonmises"])
    choose_enum(fatigue, "UnitsName", ["cycles", "cycle", "cycleslc", "lifeunitscycles", "lifeunitstypecycles", "fatiguetoolcycles", "fatiguelifecycles"])
    fatigue.FatigueStrengthFactor = 1.0
    fatigue.ScaleFactor = 1.0
    life = make_or_update("CA Fatigue Life", fatigue.AddLife)
    damage = make_or_update("CA Fatigue Damage", fatigue.AddDamage)
    fos = make_or_update("CA Fatigue Safety Factor", fatigue.AddSafetyFactor)
    alt = make_or_update("CA Equivalent Alternating Stress", fatigue.AddEquivalentAlternativeStress)
    damage.DesignLife = DESIGN_LIFE
    fos.DesignLife = DESIGN_LIFE
    log("Fatigue: independent zero-to-peak cycles; Goodman; target 1e6 cycles; library Structural Steel S-N data.")
    outdir = os.path.join(os.path.expanduser("~"), "CAE_ControlArm_Results",
                          "{0:02d}mm_fatigue_{1}".format(thickness,time.strftime("%Y%m%d_%H%M%S")))
    if not os.path.isdir(outdir):
        os.makedirs(outdir)
    # CSV written incrementally, avoiding fabricated or stale entries.
    output = os.path.join(outdir,"results.csv")
    cols = ["thickness_mm","case","global_element_size_mm","local_bore_element_size_mm","material","exact_cad_volume_mm3",
            "mass_kg_at_7850","Fx_N","Fy_N","nodes","elements","peak_deformation","peak_equivalent_stress","reaction_x","reaction_y","reaction_z","reaction_resultant","solution_status","fatigue_method","fatigue_loading","mean_stress_theory","stress_component","life_units","design_life_cycles","fatigue_strength_factor","scale_factor","min_fatigue_life","max_damage","min_fatigue_safety_factor","max_equivalent_alternating_stress"]
    with open(output,"w") as f:
        f.write(",".join(cols)+"\n")
    for GLOBAL_MESH_MM, h in MESH_CONFIGS_MM:
        MODEL.Mesh.ElementSize = Quantity("{0} [mm]".format(GLOBAL_MESH_MM))
        local_size.ElementSize = Quantity("{0} [mm]".format(h))
        MODEL.Mesh.ElementOrder = ElementOrder.Quadratic
        MODEL.Mesh.GenerateMesh()
        nodes, elements = "", ""
        try:
            meshdata = ExtAPI.DataModel.MeshDataByName("Global")
            nodes, elements = str(meshdata.NodeCount),str(meshdata.ElementCount)
        except Exception as exc:
            log("Read element/node counts from Mesh > Statistics if unavailable: " + str(exc))
        if not nodes or not elements:
            raise Exception("Could not read mesh counts before solve. Inspect Mesh Statistics manually.")
        if max(int(nodes), int(elements)) > MAX_MESH_COUNT:
            raise Exception("Mesh exceeds conservative student-license budget: "+nodes+" nodes, "+elements+" elements. Stop before solve; use coarser local size.")
        log("Global mesh {0} mm, local bore mesh {1} mm: {2} nodes, {3} elements.".format(GLOBAL_MESH_MM,h,nodes,elements))
        for case in CASE_NAMES:
            fx,fy = CASES[case]
            set_components(bearing,fx,fy)
            log("Prepared {0}, thickness {1} mm, local bore mesh {2} mm, load Fx={3} N Fy={4} N.".format(case,thickness,h,fx,fy))
            if not SOLVE_NOW:
                log("SOLVE_NOW is False. Inspect tree, loads and mesh, then Solve manually.")
                return
            solution.Solve(True)
            solution.EvaluateAllResults()
            status = str(solution.Status)
            log("Solution status: " + status)
            # Do not record unsolved status or fabricate results.
            if status.lower().split(".")[-1] not in ("done","solved","up_to_date","uptodate"):
                raise Exception("Solution status not confidently solved: " + status + ". Inspect messages/plots before reporting results.")
            maxu, maxstress = str(disp.Maximum), str(vm.Maximum)
            try:
                rx,ry,rz,react = str(reaction.XAxis),str(reaction.YAxis),str(reaction.ZAxis),str(reaction.Total)
            except Exception:
                rx,ry,rz,react = ["read probe manually"]*4
            values = [thickness,case,GLOBAL_MESH_MM,h,MATERIAL_NAME,volume,volume*7.85e-6,fx,fy,nodes,elements,maxu,maxstress,rx,ry,rz,react,status]
            values.extend([str(fatigue.AnalysisType),str(fatigue.LoadingType),str(fatigue.MeanStressTheory),
                           str(fatigue.StressComponent),str(fatigue.UnitsName),DESIGN_LIFE,
                           str(fatigue.FatigueStrengthFactor),str(fatigue.ScaleFactor),
                           checked_result(life,"Minimum"),checked_result(damage,"Maximum"),
                           checked_result(fos,"Minimum"),checked_result(alt,"Maximum")])
            # Mechanical quantities include units explicitly; no conversion guesses.
            with open(output,"a") as f:
                f.write(",".join('"' + str(v).replace('"','""') + '"' for v in values)+"\n")
            stem = "{0}_{1:02d}mm_global{2:g}_local{3:g}".format(case,thickness,GLOBAL_MESH_MM,h)
            export_plot(disp,os.path.join(outdir,stem+"_deformation.png"))
            export_plot(vm,os.path.join(outdir,stem+"_stress.png"))
            for result, suffix in [(life,"life"),(damage,"damage"),(fos,"fatigue_safety"),(alt,"alternating_stress")]:
                export_plot(result,os.path.join(outdir,stem+"_"+suffix+".png"))
            log("Fatigue life: "+values[-4]+" | damage: "+values[-3]+" | fatigue safety factor: "+values[-2])
            log("Result: "+maxu+" | "+maxstress+" | reaction "+react)
    log("Completed results folder: "+outdir)
    life.Activate()

run()
