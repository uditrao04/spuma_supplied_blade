# NREL 5 MW MRF Case v3

This case takes the faculty-spec blade orientation at zero yaw and carries
forward the refined v2 mesh and solver setup. The case is a clean template:
the STL and dictionaries are present, while generated mesh and old solver
results are intentionally absent.

## Decision from v2

The v2 run used `--yaw-z 90`, giving a blade with its leading edge at `-Y`.
Its logged `Time = 1000` forces were `Fx = +218.8 kN` and `My = +7.570 MN m`.
With `omega = -1.267109 rad/s`, this is braking torque; the reported
`Cp = -2.54334` and `T = 53.8 kN` indicate the feathered orientation is not a
useful production setup. The screenshot likewise compares this result with a
positive-power NREL reference and identifies zero yaw / `LE -X` as the target.

V3 therefore uses the generator's zero-yaw blade (`LE` toward `-X`, span
`+Z`) with the existing `+Y` wind, `axis (0 1 0)`, and negative rotation
direction. It keeps v2's refined circumferential background mesh, blade
surface refinement, disabled layer addition, turbulence setup, and solver
controls. Those changes address the other v2 finding: the older smooth case
had a very coarse outer-span mesh and stalled/driven regions.

## Run

From this directory, with OpenFOAM v2412 loaded:

```bash
./Allclean
MESH_CORES=8 SPUMA_POOL_GB=3.5 ./Allrun
```

The `MESH_CORES` value must match `system/decomposeParDict`. Inspect
`log.checkMesh` before accepting the flow result. Compare blade loads after
convergence with the NREL benchmark, using the same sign convention and rotor
count used to compute power.

## Scope

This is a decision-backed setup, not a validated new CFD result. OpenFOAM has
not been run for v3. The expected geometry orientation comes from the v2
change log and screenshot; the zero-yaw STL was generated from the same
faculty baseline script and finite trailing-edge setting used by v2.
