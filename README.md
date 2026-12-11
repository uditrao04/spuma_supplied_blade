# NREL 5-MW Wind Turbine Blade CFD Cases (OpenFOAM v2412 + SPUMA GPU)

Steady-state 3D RANS (`kOmegaSST`) CFD cases for the NREL 5-MW Reference Wind Turbine blade, using CPU OpenFOAM v2412 for meshing/post-processing and SPUMA GPU (`simpleFoam`) for solving.

## Repository Structure

### `MRF/` — 120° Periodic Sector Rotating Cases (`cyclicAMI`)
| Case | Description |
| :--- | :--- |
| `MRF/mrf_rotating_case_smooth/` | Active smooth-STL MRF case (`1.65M` cells, `NREL 5-MW` turbulence BCs, `view_diagnosis.sh` ParaView launcher, `CHANGE_LOG.md`). |
| `MRF/mrf_rotating_case/` | Earlier coarse-STL MRF setup kept for reference. |

### `static/` — Stationary-Blade Baseline & DOE Variants
| Case | Chord Scales `(in, mid, tip)` | Twist Offsets `(in, mid, tip)` |
| :--- | :--- | :--- |
| `static/case/` | `1.00, 1.00, 1.00` | `0°, 0°, 0°` |
| `static/case_chord110_twist_plus2/` | `1.10, 1.10, 1.10` | `+2°, +2°, +2°` |
| `static/case_chord090_twist_minus2/` | `0.90, 0.90, 0.90` | `-2°, -2°, -2°` |

### Root Tools
- `generate_nrel5mw_blade.py`: Parameterized smooth STL generator (`225` spanwise rings, `71,100` watertight triangles) built from official **NREL/TP-500-38060 Table 4-1** stations (`r = 1.50 → 63.00 m`). Supports baseline, single `--parameters C_IN C_MID C_TIP TW_IN TW_MID TW_TIP --output PATH`, and `--samples N` Latin-hypercube DOE modes.
- `extract_cp.sh`: Auto-discovers all cases under `MRF/` and `static/` (or explicit case paths passed as arguments) and reports shaft torque `My`, thrust `T`, power `P`, and `Cp` (or `Cp_pseudo` for static cases).
- `extract_blade_pressure.py`: Exports blade surface pressure data for post-processing.

## Generating the Official NREL 5-MW Blade STL

```bash
# Baseline STL -> MRF/mrf_rotating_case_smooth/constant/triSurface/blade.stl
python3 generate_nrel5mw_blade.py

# Single parameterized variant
python3 generate_nrel5mw_blade.py --parameters 1.1 1.0 0.9 2.0 0.0 -2.0 --output variant.stl

# Latin-hypercube DOE batch (writes designs_nrel5mw/)
python3 generate_nrel5mw_blade.py --samples 200
```

## Running an MRF Case

Load CPU OpenFOAM v2412 in your shell, then run `Allrun` inside the case directory (`Allrun` isolates SPUMA's environment automatically for `simpleFoam`):

```bash
cd MRF/mrf_rotating_case_smooth
MESH_CORES=8 SPUMA_POOL_GB=4 ./Allrun
```

`MESH_CORES` must match `numberOfSubdomains` in `system/decomposeParDict`.

## Post-Processing & Visualization

```bash
# Extract Cp, thrust, torque, and power across all MRF/ and static/ cases
./extract_cp.sh

# Open ParaView with blade pressure, spanwise Z-slices, and Q-criterion isosurface
cd MRF/mrf_rotating_case_smooth && ./view_diagnosis.sh
```

## Cleanup

Remove generated meshes, processor directories, logs, VTK exports, and time folders inside a case while preserving `0/`, dictionaries, and `constant/triSurface/blade.stl`:

```bash
cd MRF/mrf_rotating_case_smooth
./Allclean
```
