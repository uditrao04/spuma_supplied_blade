#!/usr/bin/env python3
"""Generate parameterized smooth NREL 5-MW blade STLs from NREL/TP-500-38060 Table 4-1."""

import argparse
import csv
import math
import random
import struct
from pathlib import Path


# Official NREL 5-MW Baseline Wind Turbine aerodynamic blade stations:
# Jonkman et al. (2009), NREL/TP-500-38060, Table 4-1 ("Distributed Blade Aerodynamic Properties").
# Each row is (radius_m, chord_m, aero_twist_deg, thickness_ratio).
# Root (r=1.50 m) and tip (r=63.00 m) extend the published Node 1 and Node 17 values across the
# 61.5 m blade span without inventing unverified station values.
OFFICIAL_STATIONS = (
    (1.5000, 3.542, 13.308, 1.0000),   # Hub boundary (Node 1 extension)
    (2.8667, 3.542, 13.308, 1.0000),   # Node 1:  Cylinder1
    (5.6000, 3.854, 13.308, 1.0000),   # Node 2:  Cylinder1
    (8.3333, 4.167, 13.308, 1.0000),   # Node 3:  Cylinder2
    (11.7500, 4.557, 13.308, 0.4050),  # Node 4:  DU40_A17
    (15.8500, 4.652, 11.480, 0.3509),  # Node 5:  DU35_A17
    (19.9500, 4.458, 10.162, 0.3509),  # Node 6:  DU35_A17
    (24.0500, 4.249, 9.011, 0.3000),   # Node 7:  DU30_A17
    (28.1500, 4.007, 7.795, 0.2500),   # Node 8:  DU25_A17
    (32.2500, 3.748, 6.544, 0.2500),   # Node 9:  DU25_A17
    (36.3500, 3.502, 5.361, 0.2100),   # Node 10: DU21_A17
    (40.4500, 3.256, 4.188, 0.2100),   # Node 11: DU21_A17
    (44.5500, 3.010, 3.125, 0.1800),   # Node 12: NACA64_A17
    (48.6500, 2.764, 2.319, 0.1800),   # Node 13: NACA64_A17
    (52.7500, 2.518, 1.526, 0.1800),   # Node 14: NACA64_A17
    (56.1667, 2.313, 0.863, 0.1800),   # Node 15: NACA64_A17
    (58.9000, 2.086, 0.370, 0.1800),   # Node 16: NACA64_A17
    (61.6333, 1.419, 0.106, 0.1800),   # Node 17: NACA64_A17
    (63.0000, 0.700, 0.106, 0.1800),   # Tapered tip at r=63.00 m (continuing Node 16->17 slope)
)

# Normalized span locations for 6-parameter DOE control (root fixed, inboard, midspan, tip).
CONTROL_SPAN = (0.00, 0.15, 0.55, 1.00)
ROOT_RADIUS_M = 1.50
TIP_RADIUS_M = 63.00
ROOT_FIXED_THROUGH_M = 2.8667

# Match the smooth STL resolution: 225 spanwise rings x 159 points/ring = 71,550 triangles.
SPAN_RING_COUNT = 225
AIRFOIL_X_COUNT = 80
SECTION_POINT_COUNT = 2 * AIRFOIL_X_COUNT - 1  # 159


def _endpoint_slope(h0, h1, d0, d1):
    """Return a shape-preserving derivative at one end of a PCHIP curve."""
    slope = ((2.0 * h0 + h1) * d0 - h0 * d1) / (h0 + h1)
    if slope * d0 <= 0.0:
        return 0.0
    if d0 * d1 < 0.0 and abs(slope) > abs(3.0 * d0):
        return 3.0 * d0
    return slope


def pchip(xs, ys, x):
    """Evaluate a shape-preserving cubic Hermite interpolant."""
    intervals = [xs[i + 1] - xs[i] for i in range(len(xs) - 1)]
    slopes = [(ys[i + 1] - ys[i]) / intervals[i] for i in range(len(intervals))]
    derivatives = [0.0] * len(xs)

    for i in range(1, len(xs) - 1):
        if slopes[i - 1] * slopes[i] <= 0.0:
            continue
        a = 2.0 * intervals[i] + intervals[i - 1]
        b = intervals[i] + 2.0 * intervals[i - 1]
        derivatives[i] = (a + b) / (a / slopes[i - 1] + b / slopes[i])

    derivatives[0] = _endpoint_slope(intervals[0], intervals[1], slopes[0], slopes[1])
    derivatives[-1] = _endpoint_slope(intervals[-1], intervals[-2], slopes[-1], slopes[-2])

    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]

    interval = next(i for i in range(len(intervals)) if xs[i] <= x <= xs[i + 1])
    width = intervals[interval]
    t = (x - xs[interval]) / width
    return (
        (2.0 * t**3 - 3.0 * t**2 + 1.0) * ys[interval]
        + (t**3 - 2.0 * t**2 + t) * width * derivatives[interval]
        + (-2.0 * t**3 + 3.0 * t**2) * ys[interval + 1]
        + (t**3 - t**2) * width * derivatives[interval + 1]
    )


def _blend_circular_and_airfoil(x_samples, chord, thickness_ratio):
    """Build upper/lower y-coordinates blending smoothly from circular root to cambered airfoil."""
    # Circular root (t/c = 1.0) has zero camber; cambered airfoil emerges as t/c drops below 0.50.
    camber_fraction = max(0.0, min(1.0, (0.50 - thickness_ratio) / 0.32))
    max_camber = 0.035 * camber_fraction
    camber_position = 0.4

    camber_line = []
    for x in x_samples:
        if x < camber_position:
            y = max_camber / camber_position**2 * (2.0 * camber_position * x - x**2)
        else:
            y = max_camber / (1.0 - camber_position) ** 2 * (
                (1.0 - 2.0 * camber_position) + 2.0 * camber_position * x - x**2
            )
        camber_line.append(y)

    # Blend smoothly between ellipse/circle at t/c=1.0 and NACA 4-digit thickness distribution.
    circle_blend = max(0.0, min(1.0, (thickness_ratio - 0.405) / (1.0 - 0.405)))
    half_thickness = []
    for x in x_samples:
        naca_half_t = (
            5.0
            * thickness_ratio
            * chord
            * (
                0.2969 * math.sqrt(x)
                - 0.1260 * x
                - 0.3516 * x**2
                + 0.2843 * x**3
                - 0.1015 * x**4
            )
        )
        ellipse_half_t = chord * thickness_ratio * math.sqrt(max(0.0, x * (1.0 - x)))
        ht = (1.0 - circle_blend) * naca_half_t + circle_blend * ellipse_half_t
        half_thickness.append(max(ht, 0.002 * chord * x if x > 0 else 0.0))

    # Blend pitch axis smoothly from 0.50c (concentric circular root) to 0.35c (airfoil).
    pitch_axis_x = 0.35 + 0.15 * circle_blend
    x_coords = [(x - pitch_axis_x) * chord for x in x_samples]
    upper_y = [camber_line[i] * chord + half_thickness[i] for i in range(len(x_samples))]
    lower_y = [camber_line[i] * chord - half_thickness[i] for i in range(len(x_samples))]
    return x_coords, upper_y, lower_y


def sections(parameters):
    """Build 225 smooth closed section rings (159 pts each) for one 6-parameter configuration."""
    chord_scales = (1.0, *parameters[:3])
    twist_offsets = (0.0, *parameters[3:])

    st_r = [row[0] for row in OFFICIAL_STATIONS]
    st_c = [row[1] for row in OFFICIAL_STATIONS]
    st_tw = [row[2] for row in OFFICIAL_STATIONS]
    st_tc = [row[3] for row in OFFICIAL_STATIONS]

    x_samples = [
        0.5 * (1.0 - math.cos(math.pi * i / (AIRFOIL_X_COUNT - 1)))
        for i in range(AIRFOIL_X_COUNT)
    ]

    radii = [
        ROOT_RADIUS_M + (TIP_RADIUS_M - ROOT_RADIUS_M) * k / (SPAN_RING_COUNT - 1)
        for k in range(SPAN_RING_COUNT)
    ]

    sections_out = []
    for radius in radii:
        base_chord = pchip(st_r, st_c, radius)
        base_twist = pchip(st_r, st_tw, radius)
        thickness_ratio = max(0.18, min(1.0, pchip(st_r, st_tc, radius)))

        span_fraction = (radius - ROOT_RADIUS_M) / (TIP_RADIUS_M - ROOT_RADIUS_M)
        scale = pchip(CONTROL_SPAN, chord_scales, span_fraction)
        twist_offset = pchip(CONTROL_SPAN, twist_offsets, span_fraction)

        if radius <= ROOT_FIXED_THROUGH_M:
            scale = 1.0
            twist_offset = 0.0

        chord = base_chord * scale
        twist = math.radians(base_twist + twist_offset)

        x_coords, upper_y, lower_y = _blend_circular_and_airfoil(x_samples, chord, thickness_ratio)

        # Counter-clockwise perimeter: TE -> upper (+Y suction) -> LE (-X) -> lower (-Y pressure).
        perimeter_x = list(reversed(x_coords)) + x_coords[1:-1]
        perimeter_y = list(reversed(upper_y)) + lower_y[1:-1]

        # Positive twist pitches LE (-X) toward -Y (into +Y wind) and TE (+X) toward +Y.
        cos_tw = math.cos(twist)
        sin_tw = math.sin(twist)
        ring = [
            (x * cos_tw - y * sin_tw, x * sin_tw + y * cos_tw, radius)
            for x, y in zip(perimeter_x, perimeter_y)
        ]
        sections_out.append(ring)

    return sections_out


def write_stl(rings, output_path, label):
    """Write section rings as a watertight binary STL solid with outward normals."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    points_per_ring = len(rings[0])
    if any(len(ring) != points_per_ring for ring in rings):
        raise ValueError("All blade section rings must have the same point count")
    triangle_count = 2 * (len(rings) - 1) * points_per_ring + 2 * points_per_ring

    with output_path.open("wb") as stl_file:
        stl_file.write(label.encode()[:80].ljust(80, b"\0"))
        stl_file.write(struct.pack("<I", triangle_count))

        def write_triangle(point_a, point_b, point_c):
            edge_ab = [point_b[i] - point_a[i] for i in range(3)]
            edge_ac = [point_c[i] - point_a[i] for i in range(3)]
            normal = (
                edge_ab[1] * edge_ac[2] - edge_ab[2] * edge_ac[1],
                edge_ab[2] * edge_ac[0] - edge_ab[0] * edge_ac[2],
                edge_ab[0] * edge_ac[1] - edge_ab[1] * edge_ac[0],
            )
            magnitude = math.sqrt(sum(c**2 for c in normal))
            if magnitude:
                normal = tuple(c / magnitude for c in normal)
            stl_file.write(struct.pack("<12fH", *normal, *point_a, *point_b, *point_c, 0))

        for section_index in range(len(rings) - 1):
            current_ring = rings[section_index]
            next_ring = rings[section_index + 1]
            for point_index in range(points_per_ring):
                next_index = (point_index + 1) % points_per_ring
                write_triangle(current_ring[point_index], current_ring[next_index], next_ring[next_index])
                write_triangle(current_ring[point_index], next_ring[next_index], next_ring[point_index])

        for ring, reverse_winding in ((rings[0], True), (rings[-1], False)):
            center = tuple(sum(p[axis] for p in ring) / points_per_ring for axis in range(3))
            for point_index in range(points_per_ring):
                next_index = (point_index + 1) % points_per_ring
                if reverse_winding:
                    write_triangle(center, ring[next_index], ring[point_index])
                else:
                    write_triangle(center, ring[point_index], ring[next_index])


def latin_hypercube(sample_count):
    """Create a seeded six-variable Latin-hypercube parameter table."""
    rng = random.Random(2026)
    columns = []
    for _ in range(6):
        order = list(range(sample_count))
        rng.shuffle(order)
        columns.append([(value + rng.random()) / sample_count for value in order])

    lower_bounds = (0.8, 0.8, 0.8, -4.0, -4.0, -4.0)
    upper_bounds = (1.2, 1.2, 1.2, 4.0, 4.0, 4.0)
    return [
        [lower_bounds[c] + columns[c][r] * (upper_bounds[c] - lower_bounds[c]) for c in range(6)]
        for r in range(sample_count)
    ]


def read_doe_table(csv_path):
    """Read rows containing an ID and six DOE values from a CSV file."""
    parameters = []
    with Path(csv_path).open(newline="", encoding="utf-8-sig") as csv_file:
        for line_number, row in enumerate(csv.reader(csv_file), start=1):
            if not row:
                continue
            try:
                values = [float(value) for value in row[1:7]]
            except ValueError:
                if line_number == 1:
                    continue
                raise ValueError(f"Invalid numeric DOE row {line_number}")
            if len(values) != 6:
                raise ValueError(f"DOE row {line_number} needs an ID plus six values")
            parameters.append(values)
    return parameters


def write_doe_table(output_path, rows):
    """Write the generated parameter rows with descriptive column names."""
    headings = (
        "SampleID",
        "ChordScale_Inboard",
        "ChordScale_Mid",
        "ChordScale_Tip",
        "TwistDelta_Inboard_deg",
        "TwistDelta_Mid_deg",
        "TwistDelta_Tip_deg",
    )
    with Path(output_path).open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(headings)
        for sample_id, row in enumerate(rows, start=1):
            writer.writerow([sample_id, *row])


def parse_arguments():
    """Parse command-line options for baseline, variant, or DOE generation."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--samples", type=int, default=0, help="number of DOE variants to generate (default: 0 = baseline only)")
    parser.add_argument("--doe-csv", type=Path)
    parser.add_argument(
        "--parameters",
        nargs=6,
        type=float,
        metavar=("C_IN", "C_MID", "C_TIP", "TW_IN", "TW_MID", "TW_TIP"),
        help="six chord scales and twist offsets for one blade variant",
    )
    parser.add_argument("--output", type=Path, help="output STL path (optional for baseline; required with --parameters)")
    args = parser.parse_args()

    if args.samples < 0:
        parser.error("--samples cannot be negative")
    if args.parameters is not None and args.output is None:
        parser.error("--parameters requires --output")
    return args


def main():
    """Generate the official NREL 5-MW baseline blade, one variant, or a DOE sample set."""
    args = parse_arguments()

    if args.parameters is not None:
        write_stl(sections(args.parameters), args.output, "NREL5MW_Official_Variant")
        print(f"Wrote parameterized blade {args.output}")
        return

    project_root = Path(__file__).resolve().parent
    baseline_path = args.output or (project_root / "MRF/mrf_rotating_case_smooth/constant/triSurface/blade.stl")
    write_stl(sections((1.0, 1.0, 1.0, 0.0, 0.0, 0.0)), baseline_path, "NREL5MW_Official_Baseline")
    print(f"Wrote baseline {baseline_path}")

    if args.samples == 0:
        return

    designs_dir = project_root / "designs_nrel5mw"
    designs_dir.mkdir(exist_ok=True)
    rows = read_doe_table(args.doe_csv) if args.doe_csv else latin_hypercube(args.samples)
    rows = rows[: args.samples]

    if args.doe_csv is None:
        write_doe_table(designs_dir / f"doe_{args.samples}_samples.csv", rows)

    for sample_id, row in enumerate(rows, start=1):
        output_path = designs_dir / f"blade_sample_{sample_id:03d}.stl"
        write_stl(sections(row), output_path, f"NREL5MW_Sample_{sample_id:03d}")
        if sample_id == 1 or sample_id % 25 == 0:
            print(f"Wrote {output_path} ({sample_id}/{len(rows)})")


if __name__ == "__main__":
    main()
