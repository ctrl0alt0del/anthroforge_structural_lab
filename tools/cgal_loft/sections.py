"""Measure closed reference contours in planes perpendicular to the guide."""
import numpy as np
import vtk
from vtk.util.numpy_support import vtk_to_numpy
from matplotlib.path import Path as Polygon
from .guide import arclength, at, frame


def cutter(surface):
    plane = vtk.vtkPlane()
    cut = vtk.vtkCutter()
    cut.SetInputData(surface)
    cut.SetCutFunction(plane)
    cut.SetOutputPointsPrecision(vtk.vtkAlgorithm.DOUBLE_PRECISION)
    lines = vtk.vtkStripper()
    lines.SetInputConnection(cut.GetOutputPort())
    lines.SetMaximumLength(100000)
    lines.JoinContiguousSegmentsOn()
    return plane, lines


def contours(pipeline, origin, normal):
    plane, lines = pipeline
    plane.SetOrigin(*origin)
    plane.SetNormal(*normal)
    lines.Update()
    data = lines.GetOutput()
    cells = data.GetLines()
    offsets = vtk_to_numpy(cells.GetOffsetsArray())
    ids = vtk_to_numpy(cells.GetConnectivityArray())
    if data.GetNumberOfPoints() == 0:
        return []
    points = vtk_to_numpy(data.GetPoints().GetData())
    return [points[ids[a:b]] for a, b in zip(offsets, offsets[1:])]


def winding(loop):
    a, b = loop.T
    return np.sum(a*np.roll(b, -1) - b*np.roll(a, -1))


def candidate(loop, origin, axes):
    if len(loop) < 4 or np.linalg.norm(loop[0]-loop[-1]) > 1e-7:
        return None
    uv = (loop-origin) @ axes.T
    uv = uv[np.r_[True, np.linalg.norm(np.diff(uv, axis=0), axis=1) > 1e-10]]
    if len(uv) < 4 or abs(winding(uv)) < 1e-13:
        return None
    a, d = uv[:-1], np.diff(uv, axis=0)
    t = np.clip(-np.sum(a*d, axis=1)/np.sum(d*d, axis=1), 0, 1)
    nearest = np.linalg.norm(a+t[:, None]*d, axis=1).min()
    return (not Polygon(uv).contains_point((0, 0)), nearest), uv


def profile(pipeline, origin, normal, count):
    axes = frame(normal)
    loops = contours(pipeline, origin, normal)
    choices = [c for loop in loops if (c := candidate(loop, origin, axes)) is not None]
    if not choices:
        return None
    rank, uv = min(choices, key=lambda pair: pair[0])
    if winding(uv) < 0:
        uv = uv[::-1]
    length = arclength(uv)
    points = at(uv, length, np.arange(count) * length[-1] / count)
    return dict(center=origin.tolist(), axes=axes.tolist(), uv=points.tolist(),
                closed_loops=len(choices), discarded_open_or_degenerate=len(loops)-len(choices),
                center_outside=bool(rank[0]))
