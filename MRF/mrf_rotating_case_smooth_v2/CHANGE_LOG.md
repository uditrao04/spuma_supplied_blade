# Change Log

## 2026-12-09

- Audited the failed `simpleFoam`, mesh, and rotating-zone logs. The solver
  diverged, with negative turbulence variables and unbounded continuity and
  force values; those results are not usable.
- Extended the `rotatingZone` cylinder along the full domain flow-axis range
  (y = -90 to 240 m), rather than only y = -15 to 20 m.
- Corrected the rotor axis to +X for this case's supplied blade orientation
  (span +Z, wind +Y), including MRF and cyclicAMI rotation metadata.
- Moved `locationInMesh` away from the blade to (20, -50, 20), inside the
  intended fluid region.
- OpenFOAM was not run. The updated dictionaries still require a fresh mesh
  build, `checkMesh`, and verification of blade intersections and MRF cellZone
  before a solver restart.

## 2026-12-10

- Read both supplied NREL/OpenFOAM reference PDFs. Per the user's instruction,
  preserve the current blade STL and domain directions; this case's rotor axis
  is specified as +Y by those references.
- Set the MRF and cyclicAMI rotation axes back to +Y consistently.
- The latest reconstructed mesh has 895 highly skew faces and 2,255 faces
  above 70 degrees non-orthogonality, so it must not be used for solving.
- No mesh-quality adjustment can be validated without rebuilding and checking
  the mesh. OpenFOAM was not run in this edit.
- Reduced the domain to y=-63..126 m and outer radius 100 m, retaining the
  4 m hub clearance and radial extent needed for the blade and rotating zone.
- Matched the two-block background cell counts to the base case scale: each
  half-sector uses 18x8x65 cells, totaling 18,720 background cells versus
  34,125 in the straight-channel base domain. OpenFOAM was not run.
- Reverted the overly tight reduced domain after the user reported the
  resulting distorted sector. Restored inlet/outlet positions -90/240 m and
  outer radius 180 m while keeping the lower starting-mesh density. Updated
  the rotating-cylinder and topoSet bounds to y=-90..240 m, radius 70 m.
- OpenFOAM was not run; rebuild and inspect the new domain before continuing.
- Fixed outlet hub-arc midpoint coordinates in `blockMeshDict` to y=240 m;
  they still incorrectly used y=126 m after restoring the outlet location.
- Replaced the coarse `(18 8 65)` `simpleGrading (1 1 1)` background mesh in
  `system/blockMeshDict` (which produced `9.91 m x 0.20 m x 5.08 m` 49:1
  aspect-ratio cells, `64,333` faces > 70 deg non-orthogonality, `6` inverted
  face pyramids, and `0%` prism layers) with the `(96 10 100)` multi-segment
  `simpleGrading` (`1.0 m x 1.0 m` radial/axial cells across the rotor).
- Reduced `nSurfaceLayers` from `3` to `1` on `blade` in
  `system/snappyHexMeshDict` to prevent `~1e-10` sliver prism cells from
  destabilizing `simpleFoam` startup.
- OpenFOAM was not run in this edit; run `./Allclean && MESH_CORES=8 SPUMA_POOL_GB=4 ./Allrun`
  to rebuild the mesh and verify `checkMesh` and `simpleFoam`.
- Switched `div(phi,U)` in `system/fvSchemes` from 1st-order `bounded Gauss upwind`
  back to 2nd-order `bounded Gauss linearUpwindV grad(U)` after stable startup
  past `Time = 396` (`runTimeModifiable true`) to reduce numerical drag and
  approach the NREL 5 MW benchmark (`T = 751 kN`, `Q = 4.18 MN.m`, `Cp = 0.468`).
- Completed `simpleFoam` run on GPU (`2052.69 s`, max memory pool `2.33 / 4.29 GB`)
  to `Time = 1000`: residuals converged to `Ux=8.98e-5`, `Uy=1.36e-4`, `Uz=1.44e-4`,
  `p=1.77e-3`, `k=3.62e-5`, `omega=2.13e-6`. Updated `extract_cp.sh` to read
  the latest `postProcessing/bladeForces/*` directory (`100/moment.dat`).
  Observed `t=1000` loads: `My = +1.299e+05 N.m`, 3-bladed `T = 375.3 kN`,
  `Q = 0.390 MN.m`, `P = -0.4940 MW`, `Cp = -0.04366` (improved from `-0.096`
  under `upwind`, but still below the NREL 5 MW benchmark `T = 751 kN`,
  `Q = 4.18 MN.m`, `Cp = +0.468` due to coarse tip mesh `j=10, level (4 5)`
  and high freestream eddy viscosity `0/k=0.467, 0/omega=55` -> `nu_t/nu ≈ 581`).
- Inspected `constant/triSurface/blade.stl` directly: confirmed `71,550` triangles,
  `+137.10 m^3` signed volume (outward normals), LE at `-X`, TE at `+X`, and
  negative twist (`-11.08 deg` at `z=10.5 m`, `LE_y > 0`, `TE_y < 0`).
- Adjusted `0/U`, `0/p`, `0/k`, `0/omega` so freestream wind enters along `-Y`
  (`U = (0 -11.4 0)` at `y=+240 m` `outlet`, `p=0` at `y=-90 m` `inlet`), aligning
  the `+Y`-pitched leading edge upstream while keeping `omega = -1.267109 rad/s`
  around `(0 1 0)` (`-X` leading-edge-first motion). Updated `0/k=0.487` and
  `0/omega=3336` (`It = 5%`, `mu_t/mu = 10`) and documented all sign conventions
  in `README.md`.

### Update: Domain Flipped to `y = [-240, +90] m` for `-Y` Wind (Requires Remesh)
- **`system/blockMeshDict`**: Flipped axial domain to `y = -240 m` (`outlet`, `~3.81R` downstream wake) through `y = +90 m` (`inlet`, `~1.43R` upstream), with reversed axial `simpleGrading` (`56` cells `0.125` over `[-240, -10]`, `20` uniform cells over `[-10, +10]`, `24` cells `6.6667` over `[+10, +90]`) so `inlet` is upstream and `outlet` is downstream while keeping all hex blocks right-handed.
- **`system/snappyHexMeshDict` & `system/topoSetDict`**: Updated `rotatingZoneCylinder` / `cylinderToCell` bounds from `(0 -90 0)..(0 240 0)` to `(0 -240 0)..(0 90 0)`.
- **`0/U`, `0/p`, `0/k`, `0/omega`**: Restored standard `inlet` (fixed `-Y` inflow `U = (0 -11.4 0)`, `k = 0.487`, `omega = 3336`, `zeroGradient p`) and `outlet` (`p = 0`, `zeroGradient U`, `inletOutlet` `k`/`omega`) patch roles to match the flipped mesh.
- **`README.md`**: Updated the `Freestream Wind` table row to reflect `inlet` (`y = +90 m`) and `outlet` (`y = -240 m`).

### Update: Compacted Domain Size for Near-Wake Q-Criterion Study
- **`system/blockMeshDict`**: Reduced domain from `y = [-240, +90] m`, `R_outer = 180 m` to `y = [-130, +60] m` (`~0.95R` upstream, `~2.06R` downstream covering ~2 rotor turns) and `R_outer = 130 m` (`~2.06R`), reducing background `blockMesh` cells from `192,000` to `131,040` while keeping `1 m` resolution across the rotor disc (`r = 1.55..65.55 m`, `y = -10..+10 m`).
- **`system/snappyHexMeshDict` & `system/topoSetDict`**: Updated `rotatingZoneCylinder` / `cylinderToCell` to `(0 -130 0)..(0 60 0)` and `locationInMesh` to `(20 -30 20)`.
- **`README.md`**: Updated domain dimensions in the sign-convention table.

### Update: Off-Grid `locationInMesh` to Fix Parallel `snappyHexMesh` Walk
- **`system/snappyHexMeshDict`**: Changed `locationInMesh` from `(20 -30 20)` to `(17.37 -25.43 23.19)` so it cannot land on a refined cell face or MPI processor boundary after shell-refinement load balancing (`Point (20 -30 20) is not inside the mesh` error in `log.snappyHexMesh`).

### Update: Isolate SPUMA Solver Environment in `Allrun`
- **`Allrun`**: Wrapped the SPUMA `simpleFoam` invocation in `env -i` (preserving `HOME`, `USER`, `TERM`, standard `PATH` + `/usr/local/cuda/bin`, and optional `CUDA_VISIBLE_DEVICES`) so CPU OpenFOAM v2412 `LD_LIBRARY_PATH` / `WM_*` / `FOAM_*` variables from the parent shell do not leak into SPUMA and cause an immediate segfault.

### Update: Added ParaView Diagnostic Script
- **`view_blade_diagnosis.py`** & **`a.foam`**: Added a ParaView Python script (`pf5 --script=view_blade_diagnosis.py`) that loads `a.foam` at the latest timestep, extracts the 3D `blade` surface colored by `p`, adds spanwise `Z`-slices at `z = 10.5, 20.3, 35.0, 50.0 m` colored by `|U|`, and displays an on-screen summary of the measured twist/camber geometry.
- **`view_diagnosis.sh`**: Added launcher calling `/opt/paraview-5.13.1-MPI/bin/paraview --script=view_blade_diagnosis.py` directly (since `pf5` passes `a.foam` as a positional argument, which conflicts with `--script`).
- **`view_blade_diagnosis.py`**: Added `Wake_Region (y<=25m)` → `Q_Gradient` (`ComputeQCriterion=1`) → `Q_PointData` → `Q_Criterion (Q=0.05)` contour colored by `|U|`.

### Update: Official OpenFOAM Tutorial Formatting
- Reformatted all files in `0/` (`U`, `p`, `k`, `omega`, `nut`), `constant/` (`MRFProperties`, `transportProperties`, `turbulenceProperties`), and `system/` (`blockMeshDict`, `controlDict`, `createPatchDict`, `decomposeParDict`, `fvOptions`, `fvSchemes`, `fvSolution`, `meshQualityDict`, `snappyHexMeshDict`, `surfaceFeatureExtractDict`, `topoSetDict`) to standard OpenFOAM v2412 tutorial layout (`// * * *` divider, column-aligned multi-line blocks, `// ***` footer) with no functional changes.

### Update: Flipped Domain & Inflow to `+Y` Wind for Positive-Twist NREL 5-MW Blade
- **`system/blockMeshDict`**: Flipped axial domain to `inlet` at `y = -60 m` (`~0.95R` upstream) and `outlet` at `y = +130 m` (`~2.06R` downstream wake) with `R_outer = 130 m` and reversed axial `simpleGrading` (`18` cells `0.2` over `[-60, -10]`, `20` uniform over `[-10, +10]`, `40` cells `5` over `[+10, +130]`), keeping all hex blocks right-handed and swapping `inlet`/`outlet` patch faces accordingly.
- **`system/snappyHexMeshDict` & `system/topoSetDict`**: Updated `rotatingZoneCylinder` / `cylinderToCell` bounds to `(0 -60 0)..(0 130 0)` (`radius 70`) and set off-grid `locationInMesh` to `(17.37 25.43 23.19)`.
- **`0/U`**: Updated `internalField` and `inlet` `fixedValue` to `uniform (0 11.4 0)`.
- **`README.md`**: Updated blade geometry summary, `+Y` wind sign conventions, and run directory/script paths.

### Update: Fix `stdbuf` Placement in `Allrun`
- **`Allrun`**: Moved `stdbuf -o0 -e0` inside `bash -c` (`exec stdbuf -o0 -e0 simpleFoam ...`) so `env -i` does not strip `LD_PRELOAD` and `log.simpleFoam` is flushed unbuffered.

### Update: Created `mrf_rotating_case_smooth_v2` with Faculty-Spec `+90°` Z-Rotated Blade
- **Repository root**: Saved unmodified faculty MATLAB generator as `generate_200_smooth_nrel5mw_stl.m` and added its Python translation `generate_faculty_nrel5mw_blade.py` (`ref32`, `N_span = 180`, `N_chord_pts = 160`, `--yaw-z` option).
- **`constant/triSurface/blade.stl`**: Generated baseline (`[1, 1, 1, 0, 0, 0]`) with `--yaw-z 90` (`57,600` triangles, `+132.62 m³` signed volume, watertight, `LE` at `-Y` facing `+Y` inlet, `TE` at `+Y` facing outlet, `≥ 0.623 m` clearance from `120°` periodic planes).
- **Cleanup**: Removed unused helper scripts (`view_blade_diagnosis.py`, `view_diagnosis.sh`, `watchResiduals.sh`) from `MRF/mrf_rotating_case_smooth_v2/`.
- **`README.md`**: Updated geometry, orientation, and run instructions for `mrf_rotating_case_smooth_v2`.

### Update: Default `SPUMA_POOL_GB=3.5` and Remove `stdbuf` in `Allrun`
- **`Allrun`**: Changed default `SPUMA_POOL_GB` from `4` to `3.5` (to leave CUDA context headroom on the 4096 MiB GPU) and removed `stdbuf -o0 -e0` (`LD_PRELOAD`) from the SPUMA `simpleFoam` invocation.

### Update: Finite TE Thickness & Finer Circumferential `blockMesh`
- **`generate_faculty_nrel5mw_blade.py` & `constant/triSurface/blade.stl`**: Added `--min-te-frac 0.002` (`0.4%` chord finite trailing-edge thickness) and regenerated `blade.stl` (`--yaw-z 90`) so `snappyHexMesh` can snap cleanly without collapsing the TE.
- **`system/blockMeshDict`**: Increased circumferential cell count per 60° half-sector from `10` to `24` (`(84 24 78)` per block) to improve outboard chordwise resolution and reduce illegal/skew faces.

### Update: Reduce Cell Count for 4 GB GPU & Disable `addLayers`
- **`system/blockMeshDict`**: Reduced circumferential cells per 60° half-sector from `24` to `16` (`(84 16 78)`) so the total mesh stays within the `3.5 GB` SPUMA pool (`3.38M` cells exceeded `3.5 GB` VRAM).
- **`system/snappyHexMeshDict`**: Set `addLayers false;` to prevent the `1` negative-volume / `12` inverted-pyramid cells seen in `log.checkMesh` (where layer coverage was `< 1%`).

### Update: Dec 21 `--yaw-z 90` Run Results (`Time = 1000`)
- **Dec 21 `simpleFoam` run (`3.38M`-cell mesh, `-poolSize 3.9`, `ClockTime = 2692 s`, `4.11 / 4.19 GB` VRAM)**: Residuals at `t = 1000`: `Ux = 1.50e-5`, `Uy = 1.32e-4`, `Uz = 2.46e-5`, `p = 6.83e-4`, `k = 9.52e-6`, `omega = 2.06e-7`. Observed loads: `My = +7.570e+06 N·m`, 3-bladed `T = 53.8 kN`, `Q = 22.711 MN·m`, `P = -28.7777 MW`, `Cp = -2.54334` (`Fx = +218.8 kN` rotational drag from the 90°-feathered chord alignment).
