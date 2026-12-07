# Supplied blade baseline case

This project contains the baseline OpenFOAM case and a Python 3 generator ported from the supplied `generate_200_blade_stls.m.txt`. The generator uses that document's station table, chord/twist controls, and thickness-based section construction; it does not require MATLAB, NumPy, or SciPy.

Run the generator from this directory to create the baseline STL:

```bash
python3 generate_supplied_blade.py --samples 0
```

The STL is written to `case/constant/triSurface/blade.stl`. The script also supports DOE samples from the supplied six controls (three chord scales and three twist offsets).

## Run the CFD case

With the standard OpenFOAM 2412 environment active, run:

```bash
cd case
./Allclean
SPUMA_POOL_GB=4 MESH_CORES=8 ./Allrun
```

`Allrun` uses the active OpenFOAM environment for CPU meshing and VTK export. It loads SPUMA only for the serial GPU `simpleFoam` solve, using a 4 GB fixed memory pool by default. `MESH_CORES` must match `numberOfSubdomains` in `system/decomposeParDict`.

Generated STL, mesh, solver results, logs, VTK output, the extra variant cases, and pressure exports are excluded by `.gitignore`. The commit scope is the baseline case, blade generator, README, and ignore rules.
