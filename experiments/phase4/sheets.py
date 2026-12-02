"""Opposing-wall middle triangles with the source skin's connectivity."""
import numpy as np
import vtk
from scipy.sparse.linalg import ArpackNoConvergence

from inputs import crossed, p95, principal, save_chart, span
from charts import boundary, disk_parts, parameterize, quality
from midsurface import wall_hits
from phase0 import mesh, to_vtk
from phase1_extract import signed_distance


def closest_faces(surface, points):
    loc = vtk.vtkStaticCellLocator()
    loc.SetDataSet(to_vtk(surface))
    loc.BuildLocator()
    face, sub, d = vtk.reference(0), vtk.reference(0), vtk.reference(0.)
    closest = [0.]*3
    ids = []
    for p in points:
        loc.FindClosestPoint(p, closest, face, sub, d)
        ids.append(int(face))
    return np.asarray(ids, int)


def facing_faces(surface, ids):
    _, _, axes = principal(surface, ids)
    proj = surface.face_normals[ids] @ axes[:,-1]
    weight = abs(proj)*surface.area_faces[ids]
    anchor = np.flatnonzero(weight >= weight.max()*(1-1e-9))[0]
    return ids[proj*np.sign(proj[anchor]) > .15]


def wall_pairs(surface, region, candidates, origins):
    hits = list(wall_hits(surface, origins, candidates))
    if not hits:
        return np.zeros(0,int), np.empty((0,3))
    pick = np.array([i for i,_ in hits])
    mid = np.array([m for _,m in hits])
    if np.ptp(region):
        target = closest_faces(surface, 2*mid - origins[pick])
        keep = region[target] == region[candidates[pick]]
        pick, mid = pick[keep], mid[keep]
    return pick, mid - origins[pick]


def vertex_average(surface, faces, values):
    ids = surface.faces[faces].ravel()
    weights = np.repeat(surface.area_faces[faces],3)
    mass = np.bincount(ids,weights=weights,minlength=len(surface.vertices))
    net = np.zeros_like(surface.vertices)
    np.add.at(net,ids,values.reshape(-1,3)*weights[:,None])
    return net/np.maximum(mass[:,None],1e-20)


def supported_corners(surface, region, candidates):
    tri = surface.triangles[candidates]
    centers = np.repeat(tri.mean(axis=1),3,axis=0)
    starts = np.full_like(centers,np.nan)
    offsets = starts.copy()
    for fraction in (.92,.60,.28,.06):
        todo = np.flatnonzero(~np.isfinite(offsets[:,0]))
        if not len(todo):
            break
        origins = centers[todo]+fraction*(tri.reshape(-1,3)[todo]-centers[todo])
        good, delta = wall_pairs(surface,region,candidates[todo//3],origins)
        offsets[todo[good]], starts[todo[good]] = delta, origins[good]
    return starts.reshape(tri.shape),offsets.reshape(tri.shape)


def corner_pairs(surface, region, candidates):
    starts,offsets = supported_corners(surface,region,candidates)
    valid = np.isfinite(offsets).all(axis=(1,2))
    faces = candidates[valid]
    return faces, vertex_average(surface,faces,starts[valid]), vertex_average(surface,faces,offsets[valid])


def envelope(mid, faces, offsets):
    oriented = faces[:,[0,1,1,2,2,0]].reshape(-1,2)
    _, first, counts = np.unique(np.sort(oriented,axis=1),axis=0,return_index=True,return_counts=True)
    a, b = oriented[first[counts == 1]].T
    n = len(mid)
    walls = np.vstack((np.column_stack((b,a,a+n)), np.column_stack((b,a+n,b+n))))
    return np.vstack((mid-offsets, mid+offsets)), np.vstack((faces, faces[:,::-1]+n,walls))


def bending_directions(mid, faces):
    chart = mesh(mid, faces)
    pos, normals = mid[faces], chart.vertex_normals[faces]
    e = pos[:,1:] - pos[:,:1]
    u = e[:,0]/np.maximum(np.linalg.norm(e[:,0],axis=1)[:,None],1e-20)
    basis = np.stack((u,np.cross(chart.face_normals,u)),axis=2)
    gradients = np.linalg.pinv(e @ basis) @ ((normals[:,1:]-normals[:,:1]) @ basis)
    val, vec = np.linalg.eigh(-.5*(gradients+gradients.transpose(0,2,1)))
    pick = np.argmax(abs(val),axis=1)
    direction = (basis @ vec[np.arange(len(val)),:,pick,None]).squeeze(-1)
    return val, direction


def edit_sheet(mid, faces, offsets, uv):
    extent = np.ptp(uv,axis=0)
    r2 = np.sum(((uv-np.mean(uv,axis=0))/np.maximum(extent,1e-14))**2,axis=1)
    influence = np.exp(-16*r2)
    influence[boundary(faces)] = 0
    normal = mesh(mid,faces).vertex_normals
    moved = mid + normal * (.05*span(mid)*influence[:,None])
    return moved, offsets*(1+.10*influence[:,None])


def chart_shapes(surface, mid, faces, offsets):
    dist = signed_distance(surface)
    samples = np.vstack((mid, mid[faces].mean(axis=1),mesh(mid,faces).vertices[mesh(mid,faces).edges_unique].mean(axis=1)))
    vertices, solid_faces = envelope(mid,faces,offsets)
    outer_error = abs(dist(vertices[len(mid):]))
    return dict(middle_crossings=crossed(mid,faces), solid_crossings=crossed(vertices,solid_faces),
                outside_middle_samples=int(np.sum(dist(samples)>1e-7)), far_wall_p95=p95(outer_error),
                median_thickness=float(np.median(2*np.linalg.norm(offsets,axis=1))))


def chart_uv(out, key, vertices, faces, offsets, method):
    try:
        uv = parameterize(vertices, faces, method)
        score = quality(vertices, faces, uv)
        mid, delta = edit_sheet(vertices,faces,offsets,uv)
        edited, solid_faces = envelope(mid,faces,delta)
        score["edited_crossings"] = crossed(edited,solid_faces)
        score["coordinates"] = save_chart(out,key+"-"+method,uv=uv,edited_mid=mid,edited_offsets=delta)
        return score
    except (ValueError, np.linalg.LinAlgError, ArpackNoConvergence) as error:
        return dict(error=str(error))


def sheet_chart(surface, ids, skin, shifts, out, key):
    source_vertices, inverse = np.unique(surface.faces[ids],return_inverse=True)
    faces = inverse.reshape(-1,3)
    offsets = shifts[source_vertices]
    mid = skin[source_vertices]+offsets
    curvature, direction = bending_directions(mid,faces)
    arrays = dict(mid=mid,faces=faces,offsets=offsets,source_vertices=source_vertices,source_faces=ids,
                  boundary=boundary(faces),principal_curvatures=curvature,bending_direction=direction)
    result = chart_shapes(surface,mid,faces,offsets)
    result.update(geometry=save_chart(out,key,**arrays), faces=len(faces))
    result["methods"] = {m:chart_uv(out,key,mid,faces,offsets,m) for m in ("harmonic","spectral","uniform")}
    return result


def sheet_region(surface, regions, rid, out, key):
    ids = np.flatnonzero(regions == rid)
    candidates = facing_faces(surface,ids)
    kept, skin, shifts = corner_pairs(surface,regions,candidates)
    parts = list(disk_parts(surface.vertices,surface.faces,kept)) if len(kept) else []
    charts = [sheet_chart(surface,p,skin,shifts,out,f"{key}-c{i}") for i,p in enumerate(parts)]
    area = surface.area_faces
    return dict(charts=charts,candidate_faces=len(candidates),paired_faces=len(kept),
                facing_coverage=float(area[kept].sum()/area[candidates].sum()),
                source_skin_fraction=float(area[kept].sum()/area[ids].sum()))
