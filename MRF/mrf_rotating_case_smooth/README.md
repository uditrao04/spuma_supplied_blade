# Rotating NREL 5 MW Smooth-STL Blade Case (MRF)

Steady OpenFOAM v2412 MRF case using the smooth watertight NREL 5 MW blade STL (`constant/triSurface/blade.stl`, 71,100 triangles) in a 120-degree periodic sector (`cyclicAMI`) solved with SPUMA (`simpleFoam`, 4 GB fixed memory pool).

## Precise Sign Conventions & Coordinate System

Direct inspection of `constant/triSurface/blade.stl` (`signed volume = +228.79 m³`, outward normals) establishes the following conventions:

| Quantity | Axis / Sign | Details |
| :--- | :--- | :--- |
| **Blade span** | **`+Z`** (`1.50 → 63.00 m`) | Circular root (`x, y ∈ [-1.771, +1.771] m`) at `z = 1.50 m` intersects the `r = 1.55 m` `hub` cylinder; tapered tip `0.700 m` at `z = 63.00 m`. |
| **Leading / Trailing Edge** | **LE at `-X`**, **TE at `+X`** | NREL/TP-500-38060 Table 4-1 stations (`4.550 m` chord at `DU40`, `z = 11.75 m`; `0.700 m` tip `x ∈ [-0.245, +0.455] m`). |
| **Twist & Camber** | **`LE_y < 0` (`-Y`), `TE_y > 0` (`+Y`)** | Positive twist pitched toward the `-Y` pressure side; suction side at `+Y`, pressure side at `-Y`. |
| **Freestream Wind** | **`+Y`** (`U = (0 11.4 0) m/s`) | Enters at `inlet` (`y = -60 m`, `~0.95R` upstream) and exits at `outlet` (`y = +130 m`, `~2.06R` downstream wake, `p = 0`; `farfield` radius `130 m`). |
| **Rotor Axis & Speed** | **`axis (0 1 0)`**, **`omega -1.267109 rad/s`** | By the right-hand thumb rule (`thumb` along `-Y`), $\vec{\omega} \times \vec{r} = (-\Omega z, 0, 0)$ moves the blade at `+Z` in **`-X` (leading-edge first)**. |
| **Turbulence Inlet (`kOmegaSST`)** | **`k = 0.487`**, **`omega = 3336`** | Matches NREL 5 MW spec $I_t = 5\%$, $\mu_t/\mu = 10$ at $U_\infty = 11.4\text{ m/s}$ ($\nu = 1.4607 \times 10^{-5}\text{ m}^2/\text{s}$). |
| **Power & Thrust** | **`My` & `Fy` in `moment.dat` / `force.dat`** | $T = 3 |F_y|$, $Q = 3 |M_y|$, $P = 3 M_y \omega$ (positive when driving torque $M_y < 0$ aligns with $\omega < 0$), $C_p = P / (\frac{1}{2} \rho \pi R^2 U_\infty^3)$. |

## Run

Load CPU OpenFOAM v2412, then run:

```bash
cd ~/Documents/RunOF/CodexRun/spuma_supplied_blade/MRF/mrf_rotating_case_smooth
MESH_CORES=8 SPUMA_POOL_GB=4 ./Allrun
../../extract_cp.sh
```

## Cleanup

```bash
./Allclean
```

`Allclean` removes generated meshes, fields, logs, VTK, and processor directories while preserving `constant/triSurface/blade.stl`, dictionaries, and `0/`.
