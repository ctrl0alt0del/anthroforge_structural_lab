"""Matched views of original surface probes and actual represented solids."""
import base64
import io
import json
from contextlib import contextmanager

import numpy as np
import vtk
from PIL import Image

from boundary_inputs import ROOT
from measurement import occupancy
from medial_volume import reference_mask, surface_from_mask
from phase0 import mesh
from phase1_fidelity import grid
from phase1_web.figures import camera, principal_axes
from routed_views import border_overlay
from views import capture, colored_view, encoded, face_actor


def camera_settings(surface, name):
    if name != "scapula":
        return camera(surface,"broad")
    sample = json.loads((ROOT/"experiments/editor/scapula-example.json").read_text())
    z = np.array(sample["direction"])/np.linalg.norm(sample["direction"])
    x = np.cross(sample["up"],z)
    x /= np.linalg.norm(x)
    axes = np.column_stack((x,np.cross(z,x),z))
    points = surface.vertices@axes
    center = (points.min(axis=0)+points.max(axis=0))/2
    span = max(np.ptp(points[:,0]),1.48*np.ptp(points[:,1]))*1.09
    return axes,center,span


@contextmanager
def scene(surface, name):
    axes, middle, span = camera_settings(surface,name)
    window, renderer = vtk.vtkRenderWindow(), vtk.vtkRenderer()
    window.SetOffScreenRendering(True)
    window.SetMultiSamples(0)
    window.SetSize(592,400)
    window.AddRenderer(renderer)
    orient(renderer,axes,middle,span)
    try:
        yield window,renderer,axes
    finally:
        window.Finalize()


def orient(renderer, axes, middle, span):
    view = renderer.GetActiveCamera()
    view.SetFocalPoint(*(axes@middle))
    view.SetPosition(*(axes@middle+3*span*axes[:,2]))
    view.SetViewUp(*axes[:,1])
    view.ParallelProjectionOn()
    view.SetParallelScale(span/2.96)


def face_view(surface, scene_state):
    window,renderer,_ = scene_state
    renderer.RemoveAllViewProps()
    renderer.AddActor(face_actor(surface))
    renderer.ResetCameraClippingRange()
    return capture(window)


def patch_lines(lookup, patches):
    size = (lookup.shape[1],lookup.shape[0])
    rgb = np.asarray(border_overlay(Image.new("RGB",size),lookup,patches))
    rgba = np.dstack((rgb,np.where(np.any(rgb,axis=2),230,0).astype(np.uint8)))
    stream = io.BytesIO()
    Image.fromarray(rgba).save(stream,format="PNG")
    return base64.b64encode(stream.getvalue()).decode()


def material_colors(eligible, lost):
    fraction = np.divide(lost,eligible,out=np.zeros(len(lost)),where=eligible!=0)
    colors = (1-fraction[:,None])*[166,205,191]+fraction[:,None]*[224,79,36]
    colors[eligible==0] = [158,159,162]
    return colors


def loss_images(surface, lookup, axes, maps):
    return {key:encoded(colored_view(surface,lookup,axes,material_colors(maps["eligible"],maps[key])))
            for key in maps.files if key!="eligible"}


def candidates(surface, lookup, axes, masks):
    target = masks["reference"].astype(int)
    palette = np.array([[209,205,186],[241,165,72],[152,107,176],[40,154,133]])
    return {key:encoded(colored_view(surface,lookup,axes,palette[target+2*masks[key].astype(int)]))
            for key in masks.files}


def common_frame(surface, models):
    basis = principal_axes(surface)
    source = mesh(surface.vertices@basis,surface.faces)
    balls = np.vstack([np.column_stack((m[0]@basis,m[-1])) for m in models.values()])
    return 216,basis,source,*grid(source,balls,216)


def shape_view(mask, frame, state):
    _,basis,_,origin,pitch,_ = frame
    rotated = surface_from_mask(mask,origin,pitch)
    solid = mesh(rotated.vertices@basis.T,rotated.faces)
    lookup = face_view(solid,state)
    colors = np.broadcast_to([205,187,152],(len(solid.faces),3))
    return encoded(colored_view(solid,lookup,state[2],colors))


def solid_images(surface, models, state, expected):
    frame = common_frame(surface,models)
    _,_,source,origin,pitch,shape = frame
    ref = reference_mask(source,origin,pitch,shape)
    pictures, deltas = {}, {}
    raw = occupancy(models["original"],frame)
    for key,model in models.items():
        mask = occupancy(model,frame) if key != "original" else raw
        overlap = (mask & ref).sum()/(mask | ref).sum()
        if not np.isclose(overlap,expected[key],rtol=0,atol=1e-12):
            raise ValueError(f"Displayed geometry disagrees with measured IoU: {key}")
        pictures[key] = shape_view(mask,frame,state)
        deltas[key] = [float((raw & ~mask).sum()/raw.sum()),float((mask & ~raw).sum()/raw.sum())]
    return pictures,deltas
