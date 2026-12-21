# Reproduction and data provenance

## Requirements

- ANSYS Workbench / Mechanical, with Static Structural and the Fatigue Tool available. The original completed runs used ANSYS Mechanical 2027 R1 Student.
- Standard Structural Steel available in Engineering Data. Confirm E = 200 GPa, ν = 0.30, density = 7850 kg/m³, yield = 250 MPa, tensile ultimate = 460 MPa, and the library fatigue data before reproducing.
- Mechanical scripting editor, with its built-in API and .NET access. These scripts are **not standalone Python programs** and should not be run in VS Code or a normal Python console.
- Optional: CadQuery to regenerate the STEP models by running `generate_cad.py` from the repository root. Generation writes into CAD; copy/backup the originals before regenerating. The nominal generator mass table is distinct from the imported-body mass reported by Mechanical.

## Reproduce the final design

1. Open a new Workbench project and insert **Static Structural**.
2. Import `CAD/control_arm_12mm.step` into Geometry; double-click Model to open Mechanical.
3. Confirm the geometry is in millimetres, is a single solid, and has two chassis bores and one tip bore.
4. Save the project. In Mechanical, open Automation > Scripting and run `Scripts/control_arm_12mm_final_verification.py`.
5. Check named selections, support and bearing-load scoping in the tree. The script runs both independent cases at global/local mesh sizes 5/2.0 mm and 4/1.8 mm. It writes CSV results and PNG contours in the current user's home directory under `CAE_ControlArm_Results`.
6. In that same verified 12 mm system, run `Scripts/control_arm_12mm_fatigue_v4.py`. The script adds the Fatigue Tool and performs the two zero-based cycles independently at the fine mesh. It uses a conservative 120,000-node/element guard.
7. Save your Workbench archive if needed. The tree retains the last solved load case; each case's exports are stored separately. Do not treat a partially solved run as a completed result. If your ANSYS version or license differs, inspect any API error or mesh-limit message and verify all settings before proceeding.

## Reproduce the full design study

| Stage | Geometry | Script |
| --- | --- | --- |
| Global baseline sensitivity | 18 mm | control_arm_mesh_convergence.py |
| Finer lateral baseline | 18 mm | control_arm_lateral_refinement.py |
| Local bore sizing trial | 18 mm | control_arm_local_mesh.py |
| Discrete thickness screening | 18, 12, 10, 8 mm; separate systems | control_arm_thickness_optimization.py |
| Refined candidate | 10 mm | control_arm_10mm_final_verification.py |
| Refined selected design | 12 mm | control_arm_12mm_final_verification.py |
| Fatigue postprocessing | 12 mm | control_arm_12mm_fatigue_v4.py |

The final scripts are preserved as executed for the study. For each new candidate, use a separate Static Structural system with the corresponding STEP. The included 6, 14 and 16 mm STEP models are additional geometry variants, **not completed ANSYS candidates**.

## Original results

The Results directory preserves the original per-run directory names and raw CSV/PNG exports. The directory `18mm_20261217_171237` contains only an empty result table from an unsuccessful attempt; it is retained for transparency and is excluded from all conclusions.

`Results/12mm_fatigue_20261217_180436/results.csv` is the primary final solver export. `Results/selected_design_summary.csv` is a derived, normalized table, not a separate simulation. It restores correct units for fatigue life (cycles), damage (dimensionless) and fatigue safety factor (dimensionless), and computes the static yield factor as 250 MPa divided by the peak von Mises stress. All original files remain unchanged.

Imported-body mass is volume times density. Slight differences between the optional CAD-generator mass table and imported-body volume are documented in the report. Numerical reproduction can vary with platform, material database, mesher and solver version.

The technical report is the primary interpretation. It is a personal educational project, not a vehicle design qualification.
