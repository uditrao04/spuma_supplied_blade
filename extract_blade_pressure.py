#!/usr/bin/env pvpython
"""Export final-time blade-surface point pressure and coordinates from OpenFOAM VTK."""
import csv
import sys
from pathlib import Path

from vtkmodules.vtkIOXML import vtkXMLPolyDataReader


ROOT = Path(__file__).resolve().parent
CASES = (
    ("case", "baseline"),
    ("case_chord110_twist_plus2", "chord-scale-1p10__twist-offset-p2deg"),
    ("case_chord090_twist_minus2", "chord-scale-0p90__twist-offset-m2deg"),
)
RHO = 1.225  # rhoInf in system/controlDict, kg/m^3


def read_surface(path):
    reader = vtkXMLPolyDataReader()
    reader.SetFileName(str(path))
    reader.Update()
    data = reader.GetOutput()
    pressure = data.GetPointData().GetArray("p")
    if pressure is None:
        raise RuntimeError(f"No point-data array named 'p' in {path}")
    times = data.GetFieldData().GetArray("TimeValue")
    time = times.GetTuple1(0) if times and times.GetNumberOfTuples() else float("nan")
    return data, pressure, time


def main():
    for case_name, config_tag in CASES:
        case_dir = ROOT / case_name
        files = list((case_dir / "VTK").glob("*/boundary/blade.vtp"))
        if not files:
            raise FileNotFoundError(f"No exported blade VTP found for {case_name}")
        options = [read_surface(path) + (path,) for path in files]
        data, pressure, time, source = max(options, key=lambda item: item[2])
        out_dir = ROOT / "pressure_exports"
        out_dir.mkdir(exist_ok=True)
        out_path = out_dir / f"blade_pressure__{config_tag}__time-{time:g}.csv"
        with out_path.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(("point_id", "x_m", "y_m", "z_m", "p_kinematic_m2_s2", "p_gauge_Pa"))
            for i in range(data.GetNumberOfPoints()):
                x, y, z = data.GetPoint(i)
                p_kin = pressure.GetTuple1(i)
                writer.writerow((i, x, y, z, p_kin, p_kin * RHO))
        print(f"{case_name}: time={time:g}, points={data.GetNumberOfPoints()}, output={out_path}")


if __name__ == "__main__":
    main()
