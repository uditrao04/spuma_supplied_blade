# Run Commands

Load CPU OpenFOAM v2412 in your shell first, then run:

## 1. Generate the Official NREL 5-MW Blade STL

```bash
cd ~/Documents/RunOF/CodexRun/spuma_supplied_blade
python3 generate_nrel5mw_blade.py
```

## 2. Clean, Mesh, and Solve (`MRF/mrf_rotating_case_smooth`)

```bash
cd ~/Documents/RunOF/CodexRun/spuma_supplied_blade/MRF/mrf_rotating_case_smooth
./Allclean && MESH_CORES=8 SPUMA_POOL_GB=4 ./Allrun
```

## 3. Post-Process & Visualize

```bash
# Extract Cp, torque, thrust, and power
cd ~/Documents/RunOF/CodexRun/spuma_supplied_blade
./extract_cp.sh

# Open ParaView diagnostic view (blade pressure, Z-slices, Q-criterion)
cd ~/Documents/RunOF/CodexRun/spuma_supplied_blade/MRF/mrf_rotating_case_smooth
./view_diagnosis.sh
```
