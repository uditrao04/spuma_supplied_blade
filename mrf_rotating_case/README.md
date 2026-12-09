# Rotating NREL 5 MW blade case (MRF)

This is a separate OpenFOAM v2412 case based on the supplied blade station
generator. It follows the attached MRF specification: rated inflow 11.4 m/s,
rotor speed 12.1 rpm (1.267109 rad/s), +Y rotor/wind axis, +Z blade span, and
a 120 degree periodic sector.

## Important scope

The case models one blade in a 120 degree sector, which represents a periodic
three-bladed rotor at steady operating conditions. It is an initial MRF setup,
not a validated production mesh. The rotating cylindrical zone is deliberately
larger than the blade's swept radius and must fit inside the background sector.
The mesh and the sector patch topology must be checked before relying on loads.

## Run

Open a terminal with the normal Bash configuration and OpenFOAM v2412 loaded:

```bash
cd ~/Documents/RunOF/CodexRun/spuma_supplied_blade/mrf_rotating_case
MESH_CORES=8 SPUMA_POOL_GB=4 ./Allrun
```

All meshing and mesh checking are CPU OpenFOAM commands. Only `simpleFoam` is
run under the SPUMA environment. `MESH_CORES` must match
`numberOfSubdomains` in `system/decomposeParDict`. The requested pool size is
passed as `fixedSizeMemoryPool` to the SPUMA solver, matching the existing
project workflow.

## Files and physics

- `system/blockMeshDict`: 120 degree sector from y=-90 m to y=+240 m, outer
  radius 180 m and a 4 m inner clearance cylinder. (The source geometry has a
  circular root collar centered on the rotor axis.)
- `system/topoSetDict`: selects the rotating region inside a 70 m radius and
  between the inlet/outlet planes.
- `bladeParameters.txt`: three independent chord scale factors followed by
  three independent twist offsets (inboard, midspan, tip), matching the
  existing parametric cases. Edit these six values before running to generate
  a different MRF blade while preserving the supplied station table.
- `constant/MRFProperties`: rotation about +Y at 12.1 rpm.
- `0/U`: uniform +Y wind at 11.4 m/s; the blade wall uses
  `movingWallVelocity` from the MRF frame.
- `system/controlDict`: integrates pressure and viscous force/moment on the
  blade patch every 10 iterations, with air density 1.225 kg/m3.

The initial block mesh uses wedge-shaped side patches. This standalone
configuration should be run and inspected before any results are treated as
final; if the OpenFOAM v2412 mesher does not create a conformal periodic sector
with the blade cut cleanly, switch those interfaces to a deliberately built
cyclicAMI mesh rather than changing the inlet profile.

## Cleanup

```bash
./Allclean
```

`Allclean` removes generated meshes, fields, logs, and processor directories
while preserving the case dictionaries and initial conditions.
