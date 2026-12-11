"""ParaView diagnostic script for mrf_rotating_case_smooth.

Launch from the case directory with:
    pf5 --script=view_blade_diagnosis.py
or inside ParaView via Tools -> Python Shell -> Run Script.
"""

import os
from paraview.simple import *

paraview.simple._DisableFirstRenderCameraReset()

CASE_DIR = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
FOAM_FILE = os.path.join(CASE_DIR, "a.foam")
STL_FILE = os.path.join(CASE_DIR, "constant", "triSurface", "blade.stl")

view = GetActiveViewOrCreate("RenderView")
view.OrientationAxesVisibility = 1

# 1. Load OpenFOAM case (internalMesh + blade) at latest time
foam = OpenFOAMReader(registrationName="a.foam", FileName=FOAM_FILE)
foam.MeshRegions = ["internalMesh", "patch/blade"]
foam.CellArrays = ["p", "U", "k", "omega"]
UpdatePipeline(proxy=foam)

times = foam.TimestepValues
if times:
    view.ViewTime = times[-1]

# 2. Extract 3D blade surface colored by p
blade_block = ExtractBlock(registrationName="Blade_Surface_p", Input=foam)
blade_block.Selectors = ["/Root/boundary/blade"]
blade_disp = Show(blade_block, view, "GeometryRepresentation")
ColorBy(blade_disp, ("CELLS", "p"))
blade_disp.RescaleTransferFunctionToDataRange(True, False)
blade_disp.SetScalarBarVisibility(view, True)

# 3. Load blade.stl with coordinate grid axes for exact X/Y/Z inspection
if os.path.exists(STL_FILE):
    stl = STLReader(registrationName="blade.stl (X/Y/Z Grid)", FileNames=[STL_FILE])
    stl_disp = Show(stl, view, "GeometryRepresentation")
    stl_disp.Representation = "Outline"
    stl_disp.DataAxesGrid.GridAxesVisibility = 1
    Hide(stl, view)  # toggle on in Pipeline Browser to inspect STL bounding box & grid

# 4. Spanwise Z-slices through internalMesh to show twist & camber vs flow
internal_only = ExtractBlock(registrationName="InternalMesh", Input=foam)
internal_only.Selectors = ["/Root/internalMesh"]

stations = [
    ("Slice_z10_5m (twist -11.08 deg)", 10.5, True),
    ("Slice_z20_3m (twist -7.03 deg)", 20.3, False),
    ("Slice_z35_0m (suction +Y, twist -0.53 deg)", 35.0, True),
    ("Slice_z50_0m (twist 0.00 deg)", 50.0, False),
]

for name, z_val, visible in stations:
    sl = Slice(registrationName=name, Input=internal_only)
    sl.SliceType = "Plane"
    sl.SliceType.Origin = [0.0, 0.0, z_val]
    sl.SliceType.Normal = [0.0, 0.0, 1.0]
    disp = Show(sl, view, "GeometryRepresentation")
    ColorBy(disp, ("CELLS", "U", "Magnitude"))
    disp.RescaleTransferFunctionToDataRange(True, False)
    if not visible:
        Hide(sl, view)

# 5. Q-criterion isosurface in the rotor/wake region (y <= 25 m)
wake_clip = Clip(registrationName="Wake_Region (y<=25m)", Input=internal_only)
wake_clip.ClipType = "Plane"
wake_clip.ClipType.Origin = [0.0, 25.0, 0.0]
wake_clip.ClipType.Normal = [0.0, 1.0, 0.0]  # keeps y <= 25 m

q_grad = Gradient(registrationName="Q_Gradient", Input=wake_clip)
q_grad.ScalarArray = ["CELLS", "U"]
q_grad.ComputeGradient = 0
q_grad.ComputeQCriterion = 1
q_grad.QCriterionArrayName = "Q"

q_pts = CellDatatoPointData(registrationName="Q_PointData", Input=q_grad)
q_iso = Contour(registrationName="Q_Criterion (Q=0.05)", Input=q_pts)
q_iso.ContourBy = ["POINTS", "Q"]
q_iso.Isosurfaces = [0.05]
q_disp = Show(q_iso, view, "GeometryRepresentation")
ColorBy(q_disp, ("POINTS", "U", "Magnitude"))
q_disp.RescaleTransferFunctionToDataRange(True, False)

# 6. On-screen summary text
note = Text(registrationName="Geometry_Diagnosis_Summary")
note.Text = (
    "blade.stl Geometry & Flow Diagnosis:\n"
    "  LE at -X, TE at +X | Pressure side: -Y, Suction side: +Y\n"
    "  z=10.5m: chord=4.55m, twist=-11.08 deg (LE_y=+0.242, TE_y=-0.648)\n"
    "  z=20.3m: chord=3.70m, twist=-7.03 deg  (LE_y=+0.156, TE_y=-0.301)\n"
    "  z=35.0m: chord=1.84m, twist=-0.53 deg  (camber y in [-0.112, +0.201])\n"
    "  z=50.0m: chord=1.03m, twist=0.00 deg   (camber y in [-0.067, +0.115])\n"
    "  Result: +Y wind gives positive AoA outboard (+10 deg) but stalls inboard;\n"
    "          -Y wind gives negative AoA outboard (-10 deg, Cp=-0.121)."
)
note_disp = Show(note, view, "TextSourceRepresentation")
note_disp.WindowLocation = "Upper Left Corner"
note_disp.FontSize = 11

# Frame camera on the z=10.5m..35m blade section looking down -Z
view.CameraPosition = [0.5, 0.0, 80.0]
view.CameraFocalPoint = [0.5, 0.0, 15.0]
view.CameraViewUp = [0.0, 1.0, 0.0]
Render()
