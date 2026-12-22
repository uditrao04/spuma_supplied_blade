# V4 - Paper-based OpenFOAM setup, initial mesh

This is a first, lower-cost OpenFOAM translation of Muiruri, Motsamai and
Ndeda (2019), *A comparative study of RANS-based turbulence models for an
upscale wind turbine blade* (the PDF is in this directory). The selected
model is **k-omega SST**, which the paper reports as one of its better
performing RANS models. The goal for this first mesh is about 2 million cells;
refine in stages toward the paper's 15.812 million-cell mesh after checking
mesh quality and load convergence.

## Paper setup represented

- Steady incompressible RANS, single moving reference frame (MRF)
- One blade, with 120-degree periodic sector boundaries representing the
  three-bladed rotor
- k-omega SST turbulence model
- Constant density 1.225 kg/m3, dynamic viscosity 1.82e-5 kg/(m s)
- Uniform inflow 15 m/s, 5% turbulence intensity, turbulent viscosity ratio 10
- Rotor speed 12.1 rpm, blade pitch 0 degrees
- No-slip blade wall; zero-gauge-pressure outlet
- Pressure-velocity coupling by SIMPLE; second-order pressure and second-order
  upwind momentum discretization
- Paper mesh study: blade surface size 0.15, 0.10, 0.05, 0.03 m; chosen
  blade size 0.05 m; 1 m sizing in a 50 m sphere influence region; 3 m in the
  remaining domain; max face size 6 m and max tetra size 12 m; reported total
  mesh 15.812 million cells

The paper's model used ANSYS Fluent, a hybrid tetra/prism mesh, and a domain
shown in its Figure 2. V4 translates the solver to OpenFOAM and maps the paper's
wind/rotor axes to this workspace's coordinates. OpenFOAM and Fluent are not
bit-for-bit equivalent. The current blade STL comes from the workspace's
faculty NREL blade generator, so exact CAD identity with the paper's blade is
not established. The v4 background/snappy mesh is intended as the approximately
2-million-cell starting level, not as a claim that the paper's 15.812-million
mesh was reproduced.

## First run and refinement

The case files are set for `U = 15 m/s`, `12.1 rpm`, zero pitch and k-omega SST.
Run from this directory after loading the local OpenFOAM/SPUMA environment:

```bash
./Allclean
MESH_CORES=8 SPUMA_POOL_GB=3.5 ./Allrun
```

First inspect `log.checkMesh`. Do not treat the force result as usable if the
mesh fails checks. Record total cell count, mesh-quality metrics, residuals,
continuity balance, and converged rotor torque/thrust. Then refine the blade
surface and rotating-region mesh in controlled steps (roughly 2M, 4M, 8M, and
up to 15.8M cells) and compare torque, thrust, and power for grid convergence.
The 0.05 m blade surface size from the paper is the fine target; it is not
assumed affordable on this initial mesh.

## Important difference from the paper's reported validation

The paper's validation run used 9 m/s and 10.3 rpm; the turbulence-model
comparisons then used 12.1 rpm, zero pitch, and wind speeds 9, 15, 20 and
25 m/s. This v4 first case selects 15 m/s from those comparison cases. The
paper reports k-omega SST torque of 2664 kN m at 15 m/s. This is the comparison
point for v4, not the rated NREL reference power point from FAST/AeroDyn.

No v4 mesh or solver run has been executed yet. Treat this as a configured
starting case requiring mesh validation, not as a validated reproduction.
