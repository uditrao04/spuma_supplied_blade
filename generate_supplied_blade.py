#!/usr/bin/env python3
"""Generate STL blades from the supplied station table and DOE controls."""
# Partially AI Generated (CODEX)

# Partially AI Generated (CODEX)

import argparse
import csv
import math
import random
import struct
from pathlib import Path


# Each row is [span radius (m), chord (m), twist (deg), thickness/chord].
# Values are transcribed from the supplied MATLAB text file.
STATIONS = (
    (1.50, 3.542, 13.308, 1.00),
    (2.87, 3.542, 13.308, 1.00),
    (4.44, 3.854, 13.308, 0.85),
    (6.28, 4.167, 13.308, 0.65),
    (7.57, 4.557, 13.308, 0.48),
    (10.50, 4.652, 13.308, 0.40),
    (11.75, 4.458, 11.480, 0.35),
    (13.69, 4.249, 10.162, 0.30),
    (18.68, 4.007, 9.011, 0.25),
    (20.31, 3.748, 7.795, 0.25),
    (22.18, 3.502, 6.544, 0.24),
    (24.05, 3.256, 5.361, 0.21),
    (25.91, 3.010, 4.188, 0.18),
    (27.58, 2.764, 3.125, 0.18),
    (29.50, 2.518, 2.319, 0.18),
    (31.46, 2.313, 1.526, 0.18),
    (33.32, 2.086, 0.863, 0.18),
    (35.01, 1.850, 0.550, 0.18),
    (38.88, 1.680, 0.370, 0.18),
    (40.81, 1.540, 0.220, 0.18),
    (42.50, 1.420, 0.106, 0.18),
    (44.20, 1.320, 0.050, 0.18),
    (45.40, 1.240, 0.000, 0.18),
    (46.89, 1.150, 0.000, 0.18),
    (48.84, 1.060, 0.000, 0.18),
    (50.79, 0.980, 0.000, 0.18),
    (52.75, 0.900, 0.000, 0.18),
    (54.45, 0.830, 0.000, 0.18),
    (56.37, 0.760, 0.000, 0.18),
    (58.32, 0.690, 0.000, 0.18),
    (60.22, 0.620, 0.000, 0.18),
    (63.00, 0.500, 0.000, 0.18),
)

# Normalized span locations: fixed root, inboard, midspan, and tip.
CONTROL_SPAN = (0.00, 0.15, 0.55, 1.00)
ROOT_RADIUS_M = 1.50
TIP_RADIUS_M = 63.00
ROOT_FIXED_THROUGH_M = 2.87
SECTION_POINT_COUNT = 72
AIRFOIL_X_COUNT = 37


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
    slopes = [
        (ys[i + 1] - ys[i]) / intervals[i]
        for i in range(len(intervals))
    ]
    derivatives = [0.0] * len(xs)

    for i in range(1, len(xs) - 1):
        if slopes[i - 1] * slopes[i] <= 0.0:
            continue
        a = 2.0 * intervals[i] + intervals[i - 1]
        b = intervals[i] + 2.0 * intervals[i - 1]
        derivatives[i] = (a + b) / (a / slopes[i - 1] + b / slopes[i])

    derivatives[0] = _endpoint_slope(
        intervals[0], intervals[1], slopes[0], slopes[1]
    )
    derivatives[-1] = _endpoint_slope(
        intervals[-1], intervals[-2], slopes[-1], slopes[-2]
    )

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


def sections(parameters):
    """Build the closed section rings for one six-parameter configuration."""
    chord_scales = (1.0, *parameters[:3])
    twist_offsets = (0.0, *parameters[3:])
    sections_out = []
    x_samples = [
        0.5 * (1.0 - math.cos(math.pi * i / (AIRFOIL_X_COUNT - 1)))
        for i in range(AIRFOIL_X_COUNT)
    ]

    for radius, base_chord, base_twist, thickness_ratio in STATIONS:
        span_fraction = (radius - ROOT_RADIUS_M) / (TIP_RADIUS_M - ROOT_RADIUS_M)
        scale = pchip(CONTROL_SPAN, chord_scales, span_fraction)
        twist_offset = pchip(CONTROL_SPAN, twist_offsets, span_fraction)

        # Preserve the supplied file's fixed cylindrical root collar.
        if radius <= ROOT_FIXED_THROUGH_M:
            scale = 1.0
            twist_offset = 0.0

        chord = base_chord * scale
        twist = math.radians(base_twist + twist_offset)

        if thickness_ratio >= 0.95:
            # Circular root ring, counter-clockwise from trailing edge (+X rotated by twist).
            start_angle = twist
            ring = [
                (
                    chord * 0.5 * math.cos(start_angle + 2.0 * math.pi * j / SECTION_POINT_COUNT),
                    chord * 0.5 * math.sin(start_angle + 2.0 * math.pi * j / SECTION_POINT_COUNT),
                    radius,
                )
                for j in range(SECTION_POINT_COUNT)
            ]
            sections_out.append(ring)
            continue

        camber_fraction = max(0.0, min(1.0, (0.45 - thickness_ratio) / 0.27))
        max_camber = 0.035 * camber_fraction
        camber_position = 0.4
        camber_line = []

        for x in x_samples:
            if x < camber_position:
                y = max_camber / camber_position**2 * (2.0 * camber_position * x - x**2)
            else:
                y = max_camber / (1.0 - camber_position) ** 2 * (
                    (1.0 - 2.0 * camber_position)
                    + 2.0 * camber_position * x
                    - x**2
                )
            camber_line.append(y)

        half_thickness = [
            max(
                5.0 * thickness_ratio * chord
                * (
                    0.2969 * math.sqrt(x)
                    - 0.1260 * x
                    - 0.3516 * x**2
                    + 0.2843 * x**3
                    - 0.1015 * x**4
                ),
                0.005 * x,
            )
            for x in x_samples
        ]

        # Leading edge is at -0.35 chord and trailing edge at +0.65 chord.
        # Walk counter-clockwise (TE -> upper -> LE -> lower) to match the root collar
        # and keep outward STL normals.
        x_coordinates = [(x - 0.35) * chord for x in x_samples]
        upper_y = [
            camber_line[i] * chord + half_thickness[i]
            for i in range(AIRFOIL_X_COUNT)
        ]
        lower_y = [
            camber_line[i] * chord - half_thickness[i]
            for i in range(AIRFOIL_X_COUNT)
        ]

        perimeter_x = list(reversed(x_coordinates)) + x_coordinates[1:-1]
        perimeter_y = list(reversed(upper_y)) + lower_y[1:-1]

        cos_twist = math.cos(twist)
        sin_twist = math.sin(twist)
        ring = [
            (
                x * cos_twist - y * sin_twist,
                x * sin_twist + y * cos_twist,
                radius,
            )
            for x, y in zip(perimeter_x, perimeter_y)
        ]
        sections_out.append(ring)

    return sections_out


def write_stl(rings, output_path, label):
    """Write section rings as a binary STL solid."""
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
            magnitude = math.sqrt(sum(component**2 for component in normal))
            if magnitude:
                normal = tuple(component / magnitude for component in normal)
            stl_file.write(struct.pack("<12fH", *normal, *point_a, *point_b, *point_c, 0))

        for section_index in range(len(rings) - 1):
            current_ring = rings[section_index]
            next_ring = rings[section_index + 1]
            for point_index in range(points_per_ring):
                next_index = (point_index + 1) % points_per_ring
                write_triangle(
                    current_ring[point_index],
                    current_ring[next_index],
                    next_ring[next_index],
                )
                write_triangle(
                    current_ring[point_index],
                    next_ring[next_index],
                    next_ring[point_index],
                )

        for ring, reverse_winding in ((rings[0], True), (rings[-1], False)):
            center = tuple(
                sum(point[axis] for point in ring) / points_per_ring
                for axis in range(3)
            )
            for point_index in range(points_per_ring):
                next_index = (point_index + 1) % points_per_ring
                if reverse_winding:
                    write_triangle(center, ring[next_index], ring[point_index])
                else:
                    write_triangle(center, ring[point_index], ring[next_index])


def latin_hypercube(sample_count):
    """Create the seeded six-variable Latin-hypercube parameter table."""
    rng = random.Random(2026)
    columns = []

    for _ in range(6):
        order = list(range(sample_count))
        rng.shuffle(order)
        columns.append(
            [(value + rng.random()) / sample_count for value in order]
        )

    lower_bounds = (0.8, 0.8, 0.8, -4.0, -4.0, -4.0)
    upper_bounds = (1.2, 1.2, 1.2, 4.0, 4.0, 4.0)
    return [
        [
            lower_bounds[column]
            + columns[column][row] * (upper_bounds[column] - lower_bounds[column])
            for column in range(6)
        ]
        for row in range(sample_count)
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
    parser.add_argument("--samples", type=int, default=200)
    parser.add_argument("--doe-csv", type=Path)
    parser.add_argument(
        "--parameters",
        nargs=6,
        type=float,
        metavar=("C_IN", "C_MID", "C_TIP", "TW_IN", "TW_MID", "TW_TIP"),
        help="six chord scales and twist offsets for one blade variant",
    )
    parser.add_argument("--output", type=Path, help="STL path for --parameters mode")
    args = parser.parse_args()

    if args.samples < 0:
        parser.error("--samples cannot be negative")
    if (args.parameters is None) != (args.output is None):
        parser.error("--parameters and --output must be used together")
    return args


def main():
    """Generate the baseline blade, one variant, or the DOE sample set."""
    args = parse_arguments()

    if args.parameters is not None:
        write_stl(
            sections(args.parameters),
            args.output,
            "SuppliedStationVariant",
        )
        print(f"Wrote parameterized blade {args.output}")
        return

    project_root = Path(__file__).resolve().parent
    baseline_path = project_root / "case/constant/triSurface/blade.stl"
    write_stl(sections((1.0, 1.0, 1.0, 0.0, 0.0, 0.0)), baseline_path, "SuppliedStationBaseline")
    print(f"Wrote baseline {baseline_path}")

    if args.samples == 0:
        return

    designs_dir = project_root / "designs"
    designs_dir.mkdir(exist_ok=True)
    rows = read_doe_table(args.doe_csv) if args.doe_csv else latin_hypercube(200)
    rows = rows[: args.samples]

    if args.doe_csv is None:
        write_doe_table(designs_dir / "doe_200_samples.csv", rows)

    for sample_id, row in enumerate(rows, start=1):
        output_path = designs_dir / f"blade_sample_{sample_id:03d}.stl"
        write_stl(sections(row), output_path, f"SuppliedStation_{sample_id:03d}")
        if sample_id == 1 or sample_id % 25 == 0:
            print(f"Wrote {output_path} ({sample_id}/{len(rows)})")


if __name__ == "__main__":
    main()
