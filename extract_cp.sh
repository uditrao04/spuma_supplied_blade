#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

RHO=1.225
RADIUS=63.0
OMEGA_REF=1.267109

compute_mrf_cp() {
    local case_dir="$1"
    local moment_file="$case_dir/postProcessing/bladeForces/0/moment.dat"
    local mrf_file="$case_dir/constant/MRFProperties"
    local u_file="$case_dir/0/U"

    if [[ ! -f "$moment_file" ]]; then
        echo "[mrf_rotating_case] Missing: $moment_file"
        return 0
    fi

    local omega u_inf
    omega=$(awk '/^[[:space:]]*omega[[:space:]]+/ { gsub(/;/, "", $2); print $2; exit }' "$mrf_file")
    u_inf=$(awk '/internalField[[:space:]]+uniform/ { gsub(/[();]/, "", $4); print $4; exit }' "$u_file")
    omega="${omega:--1.267109}"
    u_inf="${u_inf:-11.4}"

    awk -v rho="$RHO" -v r="$RADIUS" -v omega="$omega" -v u="$u_inf" '
        !/^[[:space:]]*#/ && NF >= 4 {
            t = $1; mx = $2; my = $3; mz = $4
        }
        END {
            if (t == "") {
                print "[mrf_rotating_case] No data rows in moment.dat"
                exit 0
            }
            pi = atan2(0, -1)
            area = pi * r * r
            p_avail = 0.5 * rho * area * u * u * u
            p_rotor = 3.0 * my * omega
            cp = p_rotor / p_avail
            printf "[mrf_rotating_case] t=%g  omega=%.6f rad/s  U=%.2f m/s  My=%.3e N.m  P_rotor=%.4f MW  P_avail=%.4f MW  Cp=%.5f\n",
                t, omega, u, my, p_rotor / 1e6, p_avail / 1e6, cp
            if (cp < 0) {
                print "  Note: Cp < 0 indicates moment.dat is from a run with opposite omega or pre-fix blade orientation."
            }
        }
    ' "$moment_file"
}

compute_static_pseudo_cp() {
    local case_name="$1"
    local case_dir="$PROJECT_DIR/$case_name"
    local moment_file="$case_dir/postProcessing/bladeForces/0/moment.dat"
    local u_file="$case_dir/0/U"

    if [[ ! -f "$moment_file" ]]; then
        echo "[$case_name] Missing: $moment_file"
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

compute_mrf_cp "$PROJECT_DIR/mrf_rotating_case"
for static_case in case case_chord110_twist_plus2 case_chord090_twist_minus2; do
    if [[ -d "$PROJECT_DIR/$static_case" ]]; then
        compute_static_pseudo_cp "$static_case"
    fi
done
