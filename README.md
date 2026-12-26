# Run Commands

## Active Case (`MRF/mrf_rotating_case_smooth_v5`)

```sh
cd ~/Documents/RunOF/CodexRun/spuma_supplied_blade/MRF/mrf_rotating_case_smooth_v5

# With CPU OpenFOAM v2412 loaded:
./Allclean
./Allmesh

# With SPUMA loaded:
./Allsolve
```

## Post-Process

```sh
cd ~/Documents/RunOF/CodexRun/spuma_supplied_blade
./extract_cp.sh
```
