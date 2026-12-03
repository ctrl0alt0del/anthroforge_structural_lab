"""Fit a triangular disk to shared 3D curve controls and optional interior shape samples."""
import numpy as np
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import spsolve
from scipy.spatial import Delaunay
from common import incidence


def circle_boundary(points, loop, active):
    length = np.linalg.norm(points[loop] - points[np.roll(loop, -1)], axis=1)
    s = np.r_[0., np.cumsum(length)]
    ids = np.flatnonzero(np.isin(loop, active))
    angles = s[ids] / s[-1] * 2 * np.pi
    corners = np.column_stack((np.cos(angles), np.sin(angles)))
    wrapped = np.r_[s[ids[-1]] - s[-1], s[ids], s[ids[0]] + s[-1]]
    values = np.vstack((corners[-1], corners, corners[0]))
    return np.column_stack([np.interp(s[:-1], wrapped, col) for col in values.T])


def disk_map(points, faces, loop, active):
    ids, local = np.unique(faces, return_inverse=True)
    edges = incidence(local.reshape(-1, 3))[0]
    a, b = np.vstack((edges, edges[:, ::-1])).T
    adj = coo_matrix((np.ones(len(a)), (a, b)), shape=(len(ids), len(ids))).tocsr()
    border = np.searchsorted(ids, loop)
    interior = np.setdiff1d(np.arange(len(ids)), border)
    uv = np.zeros((len(ids), 2))
    uv[border] = circle_boundary(points, loop, active)
    if len(interior):
        matrix = diags(np.asarray(adj.sum(axis=1)).ravel()) - adj
        uv[interior] = spsolve(matrix.tocsr()[interior][:, interior], adj[interior][:, border] @ uv[border])
    return ids, uv, local.reshape(-1, 3)


def support_points(fields, faces, ids, uv, local, face_ids, loop):
    # Interior face centres test the original triangles even if the boundary kept all its vertices.
    values = np.vstack((fields[ids], fields[faces].mean(axis=1)))
    samples = np.vstack((uv, uv[local].mean(axis=1)))
    references = np.r_[ids, len(fields) + face_ids]
    selectable = np.r_[~np.isin(ids, loop), np.ones(len(face_ids), bool)]
    return samples, values, references, selectable


def interpolate_mesh(uv, values, selected):
    fit = Delaunay(uv[selected])
    simplex = fit.find_simplex(uv, tol=1e-9)
    if (simplex < 0).any():
        raise ValueError("Disk parameterization left the control polygon")
    transform = fit.transform[simplex]
    partial = np.einsum("ijk,ik->ij", transform[:, :2], uv - transform[:, 2])
    weights = np.column_stack((partial, 1 - partial.sum(axis=1)))
    fitted = np.einsum("ij,ijk->ik", weights, values[selected[fit.simplices[simplex]]])
    return selected[fit.simplices], np.linalg.norm(fitted - values, axis=1)


def refine(samples, values, refs, selectable, controls, tolerance):
    selected = np.flatnonzero(np.isin(refs, controls))
    while True:
        triangles, error = interpolate_mesh(samples, values, selected)
        error[~selectable] = 0
        error[selected] = 0
        i = int(error.argmax())
        if error[i] <= tolerance:
            return refs[triangles]
        selected = np.append(selected, i)


def fill(fields, faces, chart, keep, tolerance):
    face_ids, loop = chart
    active = np.array([i for i in loop if i in keep])
    if len(face_ids) == 1:
        return faces[face_ids]
    ids, uv, local = disk_map(fields[:, :3], faces[face_ids], loop, active)
    samples, values, refs, selectable = support_points(fields, faces[face_ids], ids, uv, local, face_ids, loop)
    return refine(samples, values, refs, selectable, np.array(sorted(keep.intersection(ids))), tolerance)
