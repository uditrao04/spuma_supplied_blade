# Wind Turbine Blade 3D CFD Cases

This project contains three steady CFD cases generated from the station table and geometry method in the supplied `generate_200_blade_stls.m.txt`.

## Case configurations

| Case folder                     | Chord scales (inboard, midspan, tip) | Twist offsets (inboard, midspan, tip) |
| ------------------------------- | ------------------------------------ | ------------------------------------- |
| `case/`                       | 1.00, 1.00, 1.00                     | 0°, 0°, 0°                         |
| `case_chord110_twist_plus2/`  | 1.10, 1.10, 1.10                     | +2°, +2°, +2°                      |
| `case_chord090_twist_minus2/` | 0.90, 0.90, 0.90                     | −2°, −2°, −2°                   |

Each variant stores its six values in `bladeParameters.txt`. The root collar remains fixed. Chord and twist values are interpolated along the span between the inboard, midspan, and tip controls.

The generator writes the baseline STL to `case/constant/triSurface/blade.stl`. Each variant runner generates its own STL in that variant's `constant/triSurface/` directory. Generated STL files are ignored by Git and recreated by the runners.

## Run all cases

Open a terminal with the normal Bash configuration, load OpenFOAM 2412, then run the queue from this project directory:

```bash
openfoam2412
cd ~/Documents/RunOF/CodexRun/spuma_supplied_blade
MESH_CORES=8 SPUMA_POOL_GB=4 ./runAll
```

`runAll` processes the baseline, +2° variant, and −2° variant in order. It stops if a case fails. CPU OpenFOAM handles meshing and VTK export; each case loads SPUMA only for the serial `simpleFoam` solver with a 4 GB fixed memory pool. `MESH_CORES` must match `numberOfSubdomains` in each case's `system/decomposeParDict`.

## Clean all cases

From the project directory, remove generated mesh and solver outputs from all three cases while preserving their initial `0/` fields:

```bash
./cleanAll
```
