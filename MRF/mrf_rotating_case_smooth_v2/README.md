# Rotating NREL 5 MW Blade Case — Yaw-Aligned (`mrf_rotating_case_smooth_v2`)

Steady OpenFOAM v2412 MRF case in a 120-degree periodic sector (`cyclicAMI`) solved with SPUMA (`simpleFoam`), using a blade STL generated from the faculty 32-station NREL 5 MW baseline (`generate_faculty_nrel5mw_blade.py`, translated from `generate_200_smooth_nrel5mw_stl.m`) and rotated `+90°` around `+Z` so the leading edge aligns with the `+Y` inlet.

## Geometry & Sign Conventions

Direct inspection of `constant/triSurface/blade.stl` (`57,600` triangles, `signed volume = +132.62 m³`, `0` open/non-manifold edges):

| Quantity | Axis / Sign | Details |
| :--- | :--- | :--- |
| **Blade span** | **`+Z`** (`1.50 → 63.00 m`) | Root cylinder (`r = 1.50 m`) clears the 120° periodic sector by `≥ 0.623 m`; tip chord `0.500 m` at `z = 63.00 m`. |
| **Leading / Trailing Edge** | **LE at `-Y`**, **TE at `+Y`** | Rotated `+90°` about `+Z` from the faculty baseline (`X ∈ [-1.975, +1.567] m`, `Y ∈ [-1.151, +3.395] m`). |
| **Twist & Camber** | **`13.308°` root → `0°` tip** | Suction side toward `-X`, pressure side toward `+X`; inboard twist pitches LE toward `+X` and TE toward `-X`. |
| **Freestream Wind** | **`+Y`** (`U = (0 11.4 0) m/s`) | Enters at `inlet` (`y = -60 m`) facing the blade LE and exits at `outlet` (`y = +130 m`, `p = 0`; `farfield` radius `130 m`). |
| **Rotor Axis & Speed** | **`axis (0 1 0)`**, **`omega -1.267109 rad/s`** | Rotating MRF zone (`rotatingZone`, `radius 70 m`) retained from `mrf_rotating_case_smooth`. |
| **Turbulence Inlet (`kOmegaSST`)** | **`k = 0.487`**, **`omega = 3336`** | $I_t = 5\%$, $\mu_t/\mu = 10$ at $U_\infty = 11.4\text{ m/s}$ ($\nu = 1.4607 \times 10^{-5}\text{ m}^2/\text{s}$). |

## Run

Load CPU OpenFOAM v2412, then run:

```bash
cd ~/Documents/RunOF/CodexRun/spuma_supplied_blade/MRF/mrf_rotating_case_smooth_v2
./Allclean && MESH_CORES=8 SPUMA_POOL_GB=3.5 ./Allrun
../../extract_cp.sh MRF/mrf_rotating_case_smooth_v2
```

## Cleanup

```bash
./Allclean
```

`Allclean` removes generated meshes, fields, logs, VTK, and processor directories while preserving `constant/triSurface/blade.stl`, dictionaries, and `0/`.
