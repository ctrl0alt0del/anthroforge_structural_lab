"""Synchronized face-colour views rendered from the actual source triangles."""
import base64
import io

import numpy as np
import vtk
from PIL import Image
from vtk.util.numpy_support import numpy_to_vtk, vtk_to_numpy

from metrics import zones
from region_views import dimension_fields, region_index, visible_regions
from phase0 import to_vtk
from phase1_web.figures import camera

DIM = np.array([[153,105,179],[216,133,57],[49,155,138],[162,166,161]])
SEG = np.array([[51,142,178],[219,141,63],[174,102,160],[89,160,97],[102,113,191],[191,179,70],[184,96,85],[78,165,163]])
SCALES = np.array([[220,163,74],[106,171,137],[86,119,190],[150,150,150]])


def face_actor(surface):
    poly = to_vtk(surface)
    ids = np.arange(1, len(surface.faces)+1, dtype=np.uint32)
    rgb = ((ids[:, None] >> np.array([0,8,16])) & 255).astype(np.uint8)
    poly.GetCellData().SetScalars(numpy_to_vtk(rgb, deep=True))
    mapper = vtk.vtkPolyDataMapper()
    mapper.SetInputData(poly)
    mapper.SetScalarModeToUseCellData()
    mapper.SetColorModeToDirectScalars()
    actor = vtk.vtkActor()
    actor.SetMapper(mapper)
    actor.GetProperty().LightingOff()
    return actor


def view_camera(surface, mode, renderer):
    axes, center, span = camera(surface, mode)
    center = axes @ center
    cam = renderer.GetActiveCamera()
    cam.SetFocalPoint(*center)
    cam.SetPosition(*(center + 3*span*axes[:,2]))
    cam.SetViewUp(*axes[:,1])
    cam.ParallelProjectionOn()
    cam.SetParallelScale(span / 2.96)
    renderer.ResetCameraClippingRange()
    return axes


def capture(window):
    window.Render()
    grab = vtk.vtkWindowToImageFilter()
    grab.SetInput(window)
    grab.SetInputBufferTypeToRGB()
    grab.ReadFrontBufferOff()
    grab.Update()
    width, height = window.GetSize()
    rgb = vtk_to_numpy(grab.GetOutput().GetPointData().GetScalars()).reshape(height,width,3)[::-1]
    return rgb.astype(np.int32) @ np.array([1,256,65536]) - 1


def projections(surface):
    renderer = vtk.vtkRenderer()
    renderer.AddActor(face_actor(surface))
    window = vtk.vtkRenderWindow()
    window.SetOffScreenRendering(True)
    window.SetMultiSamples(0)
    window.SetSize(592,400)
    window.AddRenderer(renderer)
    try:
        for mode in ("broad","oblique"):
            axes = view_camera(surface, mode, renderer)
            yield capture(window), axes
    finally:
        window.Finalize()


def colored_view(surface, lookup, axes, colors):
    pixels = np.full((*lookup.shape,3), [248,248,242], dtype=np.uint8)
    visible = lookup >= 0
    if not visible.any() or lookup.max() >= len(colors):
        raise ValueError("Invalid face-ID render")
    normals = surface.face_normals @ axes
    normals *= np.where(normals[:,2:] < 0, -1, 1)
    diffuse = np.maximum(0, normals @ [-.36,.42,.82])
    shaded = np.clip(colors * (.58 + .44 * diffuse[:,None]), 0, 255)
    pixels[visible] = shaded[lookup[visible]]
    return Image.fromarray(pixels)


def colors_for(name, surface, evidence, fields):
    base = np.tile([201,192,169],(len(surface.faces),1))
    result = {"source":base, "sdf":SEG[evidence["segments"] % len(SEG)]}
    region = np.tile([194,190,182],(len(surface.faces),1))
    for _, mask, target in zones(name,surface):
        region[mask] = DIM[target]
    result["zone"] = region
    result["scale"] = SCALES[evidence["scales"][evidence["centre_index"]]]
    result.update({key:DIM[value] for key, value in fields.items()})
    return result


def encoded(image):
    stream = io.BytesIO()
    image.save(stream, format="WEBP", quality=89, method=4)
    return base64.b64encode(stream.getvalue()).decode("ascii")


def specimen_views(name, surface, evidence):
    fields = dimension_fields(evidence)
    colors = colors_for(name,surface,evidence,fields)
    ids, records = region_index(surface, fields)
    views = {key:[] for key in colors}
    pick = {key:[] for key in fields}
    for lookup, axes in projections(surface):
        for key, values in colors.items():
            views[key].append(encoded(colored_view(surface,lookup,axes,values)))
        for key, region_ids in ids.items():
            pick[key].append(visible_regions(lookup,region_ids))
    return dict(views=views, pick=pick, regions=records)
