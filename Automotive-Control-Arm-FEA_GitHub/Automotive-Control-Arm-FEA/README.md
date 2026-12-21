# Structural assessment and thickness optimization of an automotive control arm

Personal engineering portfolio project by **Ubaidullah** | December 2026  
Mechanical Engineering background; master's studies in Digital Engineering, Bauhaus-Universität Weimar.

A simplified steel suspension control-arm plate was studied in ANSYS Workbench to assess how thickness affects mass, structural stress, displacement and stress-life fatigue performance. The focus is a reproducible CAE workflow and engineering decision-making, rather than a production vehicle design.

**[One-page project summary (PDF)](Reports/Control_Arm_Project_Summary.pdf)** · **[Read the complete technical report (PDF)](Reports/Control_Arm_Technical_Report.pdf)** · **[Final result summary (CSV)](Results/selected_design_summary.csv)** · **[Reproduction instructions](REPRODUCE.md)**

![Equivalent von Mises stress contour from ANSYS Mechanical, selected 12 mm design under 12 kN longitudinal load](Results/12mm_fatigue_20261217_180436/longitudinal_12mm_global4_local1.8_stress.png)

*Original ANSYS Mechanical 2027 R1 Student result. Maximum von Mises stress: 104.294 MPa.*

## Engineering objective

Minimize the imported-body mass while maintaining a static yield factor of at least 2.0 and maximum displacement of 0.50 mm for two independent in-plane load cases. Assess the chosen design separately for an assumed one-million-cycle fatigue target.

- Material: library Structural Steel, E = 200 GPa, yield strength = 250 MPa, density = 7850 kg/m³.
- Geometry: parametric flat plate, two fixed chassis bores, one loaded bearing bore, and an elliptical relief opening.
- Independent load cases: 12 kN longitudinal (+X); 8 kN lateral (+Y).
- Candidate thicknesses studied in the solver: 18, 12, 10 and 8 mm.
- Method: static linear-elastic FEM with quadratic solid elements, global and local bore sizing, followed by stress-life postprocessing.

## Results

The **12 mm** design was the lightest tested candidate meeting the adopted static criteria after local refinement.

| Quantity | Baseline / requirement | Selected design |
| --- | ---: | ---: |
| Plate thickness | 18 mm | 12 mm |
| Calculated mass | 5.797 kg | 3.867 kg |
| Mass reduction | — | **33.3%** |
| Worst von Mises stress | ≤ 125 MPa | 104.294 MPa |
| Worst displacement | ≤ 0.50 mm | 0.10835 mm |
| Minimum static yield factor | ≥ 2.0 | 2.397 |
| Final mesh | — | 98,527 nodes / 21,126 elements |

The refined 10 mm model produced a peak stress of 125.350 MPa, narrowly above the selected limit. The conservative decision was to retain 12 mm. No continuous optimum is claimed.

### Static and fatigue results on the 12 mm design

| Output | Longitudinal | Lateral |
| --- | ---: | ---: |
| Applied load | 12 kN | 8 kN |
| Equivalent stress (MPa) | 104.294 | 68.409 |
| Total deformation (mm) | 0.02546 | 0.10835 |
| Goodman-equivalent alternating stress (MPa) | 58.8144 | 36.9524 |
| Minimum fatigue safety factor | 1.392 | 2.122 |
| Reported minimum life (cycles) | 1,000,000 | 1,000,000 |

Fatigue uses an assumed zero-to-peak cycle (R = 0), Goodman mean-stress correction, and the library steel S-N data. The reported life reaches the one-million-cycle reporting/data ceiling; it does not demonstrate infinite life or actual vehicle service life. The original exporter incorrectly appended MPa to fatigue life, damage and safety factor; the derived summary uses the proper quantities and units.

### Verification

- Stress change between the two finest 12 mm meshes: 2.21% (longitudinal) and 1.20% (lateral), relative to the fine mesh.
- Reaction-force vector residual is below 0.001 N in each final load case.
- Analytical checks of mass, nominal bearing pressure, nominal section bending stress and Goodman stress correction are shown in the report. Goodman results agree with the exported alternating stresses to rounding precision.

![Lateral-load total deformation contour for selected design](Results/12mm_fatigue_20261217_180436/lateral_12mm_global4_local1.8_deformation.png)

*Maximum lateral displacement: 0.10835 mm. Display scaling may exaggerate deformation.*

## Project files

| Directory or file | Content |
| --- | --- |
| [Reports/](Reports/) | One-page project summary and technical report with equations, model assumptions, figures and discussion |
| [CAD/](CAD/) | Parametric STEP geometry variants and nominal CAD mass table |
| [Scripts/](Scripts/) | Mechanical Python scripts for meshing, thickness screening, refined verification and fatigue |
| [Results/](Results/) | Original solver CSVs and PNG contours, plus the derived final result summary |
| [generate_cad.py](generate_cad.py) | Optional CadQuery geometry-generation source |
| [REPRODUCE.md](REPRODUCE.md) | Software requirements, script sequence and result provenance |

## Scope and contribution

The control arm is an educational demonstrator, not an OEM component. Loads and acceptance criteria are assumed; no physical validation, contact/bushing model, combined load spectrum or manufacturing qualification is included. The CAD and scripts were developed with AI assistance, and I executed the simulations in ANSYS Student, iterated after errors, and supplied the original solver outputs. The technical report includes retrospective analytical checks. No Workbench project archive is supplied; the STEP files, scripts and actual solver exports provide the reconstruction path.

ANSYS Mechanical is required to reproduce the simulations. It is not included in this repository. No third-party software or material-library files are redistributed.
