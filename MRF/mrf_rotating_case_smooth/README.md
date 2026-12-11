# Rotating NREL 5 MW Smooth-STL Blade Case (MRF)

Steady OpenFOAM v2412 MRF case using the smooth watertight NREL 5 MW blade STL (`constant/triSurface/blade.stl`, 71,550 triangles) in a 120-degree periodic sector (`cyclicAMI`) solved with SPUMA (`simpleFoam`, 4 GB fixed memory pool).

## Precise Sign Conventions & Coordinate System

Direct inspection of `constant/triSurface/blade.stl` (`signed volume = +137.10 m³`, outward normals) establishes the following conventions:

| Quantity | Axis / Sign | Details |
| :--- | :--- | :--- |
| **Blade span** | **`+Z`** (`1.50 → 63.00 m`) | Circular root collar intersects the `r = 1.55 m` `hub` cylinder; tip at `z = 63.00 m`. |
| **Leading / Trailing Edge** | **LE at `-X`**, **TE at `+X`** | `-0.35 c` to `+0.65 c` (`x ∈ [-1.77, +2.83] m`). |
| **Inboard Twist** | **`LE_y > 0` (`+Y`), `TE_y < 0` (`-Y`)** | Measured `atan2(TE_y - LE_y, TE_x - LE_x)` is `-11.08°` at `z = 10.5 m` and `-7.03°` at `z = 20.3 m`, tapering to `0°` outboard. |
| **Freestream Wind** | **`-Y`** (`U = (0 -11.4 0) m/s`) | Enters at `inlet` (`y = +60 m`, `~0.95R` upstream) and exits at `outlet` (`y = -130 m`, `~2.06R` downstream wake, `p = 0`; `farfield` radius `130 m`) so the pitched `+Y` leading edge faces upstream into the oncoming wind. |
| **Rotor Axis & Speed** | **`axis (0 1 0)`**, **`omega -1.267109 rad/s`** | By the right-hand thumb rule (`thumb` along `-Y`), $\vec{\omega} \times \vec{r} = (-\Omega z, 0, 0)$ moves the blade at `+Z` in **`-X` (leading-edge first)**. |
| **Turbulence Inlet (`kOmegaSST`)** | **`k = 0.487`**, **`omega = 3336`** | Matches NREL 5 MW spec $I_t = 5\%$, $\mu_t/\mu = 10$ at $U_\infty = 11.4\text{ m/s}$ ($\nu = 1.4607 \times 10^{-5}\text{ m}^2/\text{s}$). |
| **Power & Thrust** | **`My` & `Fy` in `moment.dat` / `force.dat`** | $T = 3 |F_y|$, $Q = 3 |M_y|$, $P = 3 M_y \omega$ (positive when driving torque $M_y < 0$ aligns with $\omega < 0$), $C_p = P / (\frac{1}{2} \rho \pi R^2 U_\infty^3)$. |

## Run

Load CPU OpenFOAM v2412, then run:

```bash
cd ~/Documents/RunOF/CodexRun/spuma_supplied_blade/mrf_rotating_case_smooth
MESH_CORES=8 SPUMA_POOL_GB=4 ./Allrun
../extract_cp.sh
```

## Cleanup

```bash
./Allclean
```

`Allclean` removes generated meshes, fields, logs, VTK, and processor directories while preserving `constant/triSurface/blade.stl`, dictionaries, and `0/`.
