#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

RHO=1.225
RADIUS=63.0
OMEGA_REF=1.267109

compute_mrf_cp() {
    local case_dir="$1"
    local case_label
    case_label="$(basename "$case_dir")"
    local forces_root="$case_dir/postProcessing/bladeForces"
    local latest_dir=""
    if [[ -d "$forces_root" ]]; then
        latest_dir=$(find "$forces_root" -mindepth 1 -maxdepth 1 -type d | sort -V | tail -n 1)
    fi
    local moment_file="${latest_dir:+$latest_dir/moment.dat}"
    local force_file="${latest_dir:+$latest_dir/force.dat}"
    local mrf_file="$case_dir/constant/MRFProperties"
    local u_file="$case_dir/0/U"

    if [[ -z "$moment_file" || ! -f "$moment_file" ]]; then
        echo "[$case_label] Missing: $forces_root/*/moment.dat"
        return 0
    fi

    local omega u_inf fy_1blade
    omega=$(awk '/^[[:space:]]*omega[[:space:]]+/ { gsub(/;/, "", $2); print $2; exit }' "$mrf_file")
    u_inf=$(awk '/internalField[[:space:]]+uniform/ { gsub(/[();]/, "", $4); v = ($4 < 0) ? -$4 : $4; print v; exit }' "$u_file")
    fy_1blade=0
    if [[ -f "$force_file" ]]; then
        fy_1blade=$(awk '!/^[[:space:]]*#/ && NF >= 4 { fy = $3 } END { if (fy != "") print fy; else print 0 }' "$force_file")
    fi
    omega="${omega:--1.267109}"
    u_inf="${u_inf:-11.4}"

    awk -v name="$case_label" -v rho="$RHO" -v r="$RADIUS" -v omega="$omega" -v u="$u_inf" -v fy="$fy_1blade" '
        !/^[[:space:]]*#/ && NF >= 4 {
            t = $1; mx = $2; my = $3; mz = $4
        }
        END {
            if (t == "") {
                print "[" name "] No data rows in moment.dat"
                exit 0
            }
            pi = atan2(0, -1)
            area = pi * r * r
            p_avail = 0.5 * rho * area * u * u * u
            p_rotor = 3.0 * my * omega
            q_rotor = 3.0 * ((my < 0) ? -my : my)
            t_rotor = 3.0 * ((fy < 0) ? -fy : fy)
            cp = p_rotor / p_avail
            printf "[%s] t=%g  omega=%.6f rad/s  U=%.2f m/s  My=%.3e N.m  T=%.1f kN  Q=%.3f MN.m  P=%.4f MW  Cp=%.5f\n",
                name, t, omega, u, my, t_rotor / 1e3, q_rotor / 1e6, p_rotor / 1e6, cp
            if (cp < 0) {
                print "  Note: Cp < 0 indicates My opposes omega (stall/upwind diffusion or pre-fix orientation)."
            }
        }
    ' "$moment_file"
}

compute_static_pseudo_cp() {
    local case_dir="$1"
    local case_name
    case_name="$(basename "$case_dir")"
    local forces_root="$case_dir/postProcessing/bladeForces"
    local latest_dir=""
    if [[ -d "$forces_root" ]]; then
        latest_dir=$(find "$forces_root" -mindepth 1 -maxdepth 1 -type d | sort -V | tail -n 1)
    fi
    local moment_file="${latest_dir:+$latest_dir/moment.dat}"
    local u_file="$case_dir/0/U"

    if [[ -z "$moment_file" || ! -f "$moment_file" ]]; then
        echo "[$case_name] Missing: $forces_root/*/moment.dat"
        return 0
    fi

    local u_inf
    u_inf=$(awk '/internalField[[:space:]]+uniform/ { gsub(/[();]/, "", $3); print $3; exit }' "$u_file")
    u_inf="${u_inf:-10}"

    awk -v name="$case_name" -v rho="$RHO" -v r="$RADIUS" -v omega="$OMEGA_REF" -v u="$u_inf" '
        !/^[[:space:]]*#/ && NF >= 4 {
            t = $1; mx = $2; my = $3; mz = $4
        }
        END {
            if (t == "") {
                print "[" name "] No data rows in moment.dat"
                exit 0
            }
            pi = atan2(0, -1)
            area = pi * r * r
            p_avail = 0.5 * rho * area * u * u * u
            abs_mx = (mx < 0) ? -mx : mx
            p_pseudo = 3.0 * abs_mx * omega
            cp_pseudo = p_pseudo / p_avail
            printf "[%s (static)] t=%g  omega_ref=%.6f rad/s  U=%.2f m/s  Mx=%.3e N.m  P_pseudo=%.4f MW  Cp_pseudo=%.5f\n",
                name, t, omega, u, mx, p_pseudo / 1e6, cp_pseudo
        }
    ' "$moment_file"
}

process_case() {
    local case_dir="$1"
    if [[ -f "$case_dir/constant/MRFProperties" ]]; then
        compute_mrf_cp "$case_dir"
    elif [[ -d "$case_dir/postProcessing/bladeForces" ]]; then
        compute_static_pseudo_cp "$case_dir"
    else
        echo "[$(basename "$case_dir")] Skipping: no constant/MRFProperties or postProcessing/bladeForces"
    fi
}

if (( $# > 0 )); then
    for target in "$@"; do
        process_case "$(cd -- "$target" 2>/dev/null && pwd || printf '%s' "$target")"
    done
else
    while IFS= read -r case_dir; do
        process_case "$case_dir"
    done < <(
        find "$PROJECT_DIR" -mindepth 1 -maxdepth 2 -type d \
            ! -name '.git' ! -name 'graphify-out' ! -name 'processor*' \
            | sort | while IFS= read -r d; do
            if [[ -f "$d/constant/MRFProperties" || -d "$d/postProcessing/bladeForces" ]]; then
                printf '%s\n' "$d"
            fi
        done
    )
fi
