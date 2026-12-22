#!/usr/bin/env python3
"""Python translation of generate_200_smooth_nrel5mw_stl.m (P. Emmanuel Nicolas, CMRG250204).

Generates smooth, watertight binary STL files for the NREL 5 MW blade using the
32-station reference table (`ref32`), cosine-clustered span/chord points, PCHIP
interpolation, circular-to-airfoil blending, and optional Z-axis yaw rotation.
"""

import argparse
import math
import struct
from pathlib import Path


R_HUB = 1.50
R_TIP = 63.00
L_ACT = R_TIP - R_HUB  # 61.50 m active span

N_SPAN = 180
N_CHORD_PTS = 160

# [r (m), chord c_base (m), twist theta_base (deg), thickness ratio t/c (%)]
REF32 = (
    (1.5000, 3.542, 13.308, 100.0),
    (2.8667, 3.542, 13.308, 100.0),
    (4.4400, 3.854, 13.308, 85.0),
    (6.2600, 4.167, 13.308, 65.0),
    (8.0800, 4.557, 13.308, 48.0),
    (10.7300, 4.652, 13.308, 40.5),
    (11.7500, 4.458, 11.480, 35.0),
    (13.6900, 4.249, 10.162, 30.0),
    (18.6800, 4.007, 9.011, 25.0),
    (20.3100, 3.748, 7.795, 25.0),
    (22.2500, 3.502, 6.544, 24.0),
    (24.0800, 3.256, 5.361, 21.0),
    (25.9100, 3.010, 4.188, 18.0),
    (27.7400, 2.764, 3.125, 18.0),
    (29.5700, 2.518, 2.319, 18.0),
    (31.4000, 2.313, 1.526, 18.0),
    (33.2300, 2.086, 0.863, 18.0),
    (35.0100, 1.850, 0.530, 18.0),
    (39.1200, 1.682, 0.370, 18.0),
    (40.9500, 1.540, 0.250, 18.0),
    (42.7800, 1.420, 0.106, 18.0),
    (44.6100, 1.310, 0.000, 18.0),
    (45.6300, 1.245, 0.000, 18.0),
    (46.8400, 1.170, 0.000, 18.0),
    (48.6700, 1.070, 0.000, 18.0),
    (50.5000, 0.980, 0.000, 18.0),
    (52.3300, 0.895, 0.000, 18.0),
    (54.1600, 0.820, 0.000, 18.0),
    (55.9900, 0.750, 0.000, 18.0),
    (57.8200, 0.680, 0.000, 18.0),
    (59.6500, 0.610, 0.000, 18.0),
    (63.0000, 0.500, 0.000, 18.0),
)

ETA_CP = (0.00, 0.15, 0.55, 1.00)


def _endpoint_slope(h0, h1, d0, d1):
    """Return shape-preserving endpoint derivative for PCHIP."""
    slope = ((2.0 * h0 + h1) * d0 - h0 * d1) / (h0 + h1)
    if slope * d0 <= 0.0:
        return 0.0
    if d0 * d1 < 0.0 and abs(slope) > abs(3.0 * d0):
        return 3.0 * d0
    return slope


def pchip(xs, ys, x_query):
    """Evaluate MATLAB-compatible PCHIP interpolant at scalar x_query."""
    n = len(xs)
    intervals = [xs[i + 1] - xs[i] for i in range(n - 1)]
    slopes = [(ys[i + 1] - ys[i]) / intervals[i] for i in range(n - 1)]
    derivs = [0.0] * n

    for i in range(1, n - 1):
        if slopes[i - 1] * slopes[i] <= 0.0:
            continue
        w1 = 2.0 * intervals[i] + intervals[i - 1]
        w2 = intervals[i] + 2.0 * intervals[i - 1]
        derivs[i] = (w1 + w2) / (w1 / slopes[i - 1] + w2 / slopes[i])

    derivs[0] = _endpoint_slope(intervals[0], intervals[1], slopes[0], slopes[1])
    derivs[-1] = _endpoint_slope(intervals[-1], intervals[-2], slopes[-1], slopes[-2])

    if x_query <= xs[0]:
        return ys[0]
    if x_query >= xs[-1]:
        return ys[-1]

    idx = next(i for i in range(n - 1) if xs[i] <= x_query <= xs[i + 1])
    h = intervals[idx]
    t = (x_query - xs[idx]) / h
    return (
        (2.0 * t**3 - 3.0 * t**2 + 1.0) * ys[idx]
        + (t**3 - 2.0 * t**2 + t) * h * derivs[idx]
        + (-2.0 * t**3 + 3.0 * t**2) * ys[idx + 1]
        + (t**3 - t**2) * h * derivs[idx + 1]
    )


def build_blade_rings(params=(1.0, 1.0, 1.0, 0.0, 0.0, 0.0), yaw_z_deg=0.0, min_te_half_frac=0.002):
    """Build [N_span x N_chord_pts] 3D points matching generate_200_smooth_nrel5mw_stl.m."""
    eta_ref = [(row[0] - R_HUB) / L_ACT for row in REF32]
    c_ref = [row[1] for row in REF32]
    tw_ref = [row[2] for row in REF32]
    tc_ref = [row[3] / 100.0 for row in REF32]

    eta_fine = [
        0.5 * (1.0 - math.cos(math.pi * k / (N_SPAN - 1)))
        for k in range(N_SPAN)
    ]
    r_fine = [R_HUB + eta * L_ACT for eta in eta_fine]

    c_base_f = [pchip(eta_ref, c_ref, eta) for eta in eta_fine]
    tw_base_f = [pchip(eta_ref, tw_ref, eta) for eta in eta_fine]
    tc_base_f = [pchip(eta_ref, tc_ref, eta) for eta in eta_fine]

    sc_nodes = (1.00, params[0], params[1], params[2])
    dt_nodes = (0.00, params[3], params[4], params[5])

    ang_loop = [2.0 * math.pi * j / N_CHORD_PTS for j in range(N_CHORD_PTS)]
    s_xc = [0.5 * (1.0 + math.cos(ang)) for ang in ang_loop]
    is_upper = [math.sin(ang) >= 0.0 for ang in ang_loop]

    yaw_rad = math.radians(yaw_z_deg)
    cos_yaw = math.cos(yaw_rad)
    sin_yaw = math.sin(yaw_rad)

    rings = []
    for k in range(N_SPAN):
        eta = eta_fine[k]
        sc_k = 1.00 if eta <= 0.022 else pchip(ETA_CP, sc_nodes, eta)
        dt_k = 0.00 if eta <= 0.022 else pchip(ETA_CP, dt_nodes, eta)

        c_k = c_base_f[k] * sc_k
        tw_k = math.radians(tw_base_f[k] + dt_k)
        tc_k = tc_base_f[k]

        w_cyl = max(0.0, min(1.0, (tc_k - 0.35) / 0.65))
        tc_af = min(tc_k, 0.35)

        cos_tw = math.cos(tw_k)
        sin_tw = math.sin(tw_k)
        z_k = r_fine[k]

        ring = []
        for j in range(N_CHORD_PTS):
            s = s_xc[j]
            yt_af = (
                5.0
                * tc_af
                * (
                    0.2969 * math.sqrt(s)
                    - 0.1260 * s
                    - 0.3516 * s**2
                    + 0.2843 * s**3
                    - 0.1036 * s**4
                )
            )
            if min_te_half_frac > 0.0 and s > 0.0:
                yt_af = max(yt_af, min_te_half_frac * s)
            yc_af = (1.0 - w_cyl) * 0.025 * math.sin(math.pi * s)
            yt_cyl = 0.5 * math.sqrt(max(0.0, 1.0 - (2.0 * s - 1.0) ** 2))

            yt_blend = (1.0 - w_cyl) * yt_af + w_cyl * yt_cyl
            yc_blend = yc_af

            x_loc = (s - 0.25) * c_k
            sign = 1.0 if is_upper[j] else -1.0
            y_loc = (yc_blend + sign * yt_blend) * c_k

            vx = x_loc * cos_tw - y_loc * sin_tw
            vy = x_loc * sin_tw + y_loc * cos_tw

            if yaw_z_deg != 0.0:
                vx, vy = vx * cos_yaw - vy * sin_yaw, vx * sin_yaw + vy * cos_yaw

            ring.append((vx, vy, z_k))
        rings.append(ring)

    return rings


def write_binary_stl(rings, output_path, header_text):
    """Write section rings as a watertight binary STL with outward normals."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    n_rings = len(rings)
    n_pts = len(rings[0])
    n_faces = 2 * (n_rings - 1) * n_pts + 2 * n_pts

    def write_tri(fh, p1, p2, p3):
        e1x, e1y, e1z = p2[0] - p1[0], p2[1] - p1[1], p2[2] - p1[2]
        e2x, e2y, e2z = p3[0] - p1[0], p3[1] - p1[1], p3[2] - p1[2]
        nx = e1y * e2z - e1z * e2y
        ny = e1z * e2x - e1x * e2z
        nz = e1x * e2y - e1y * e2x
        norm = math.sqrt(nx * nx + ny * ny + nz * nz)
        if norm > 0.0:
            nx, ny, nz = nx / norm, ny / norm, nz / norm
        fh.write(struct.pack("<12fH", nx, ny, nz, *p1, *p2, *p3, 0))

    with output_path.open("wb") as fh:
        fh.write(header_text.encode("ascii", "ignore")[:80].ljust(80, b"\0"))
        fh.write(struct.pack("<I", n_faces))

        for k in range(n_rings - 1):
            r0 = rings[k]
            r1 = rings[k + 1]
            for j in range(n_pts):
                jn = (j + 1) % n_pts
                write_tri(fh, r0[j], r0[jn], r1[jn])
                write_tri(fh, r0[j], r1[jn], r1[j])

        root_ctr = tuple(sum(p[a] for p in rings[0]) / n_pts for a in range(3))
        tip_ctr = tuple(sum(p[a] for p in rings[-1]) / n_pts for a in range(3))
        for j in range(n_pts):
            jn = (j + 1) % n_pts
            write_tri(fh, root_ctr, rings[0][jn], rings[0][j])
            write_tri(fh, tip_ctr, rings[-1][j], rings[-1][jn])

    return n_faces


def main():
    parser = argparse.ArgumentParser(description="Generate NREL 5 MW blade STL from faculty ref32 spec.")
    parser.add_argument(
        "--output",
        default="MRF/mrf_rotating_case_smooth_v2/constant/triSurface/blade.stl",
        help="Output binary STL path",
    )
    parser.add_argument(
        "--params",
        nargs=6,
        type=float,
        default=[1.0, 1.0, 1.0, 0.0, 0.0, 0.0],
        metavar=("SC1", "SC2", "SC3", "DTH1", "DTH2", "DTH3"),
        help="6 DOE parameters (default: baseline [1, 1, 1, 0, 0, 0])",
    )
    parser.add_argument(
        "--yaw-z",
        type=float,
        default=0.0,
        help="Rigid rotation about +Z in degrees (e.g. 90 aligns LE to -Y inlet and TE to +Y outlet)",
    )
    parser.add_argument(
        "--min-te-frac",
        type=float,
        default=0.002,
        help="Minimum half-thickness fraction at TE (default: 0.002 -> 0.4%% chord total TE thickness for snappyHexMesh)",
    )
    parser.add_argument(
        "--label",
        default="NREL5MW_Faculty_Baseline",
        help="80-byte binary STL header label",
    )
    args = parser.parse_args()

    rings = build_blade_rings(tuple(args.params), yaw_z_deg=args.yaw_z, min_te_half_frac=args.min_te_frac)
    n_faces = write_binary_stl(rings, args.output, args.label)
    print(f"Wrote {n_faces} triangles to {args.output} (yaw_z={args.yaw_z} deg)")


if __name__ == "__main__":
    main()
