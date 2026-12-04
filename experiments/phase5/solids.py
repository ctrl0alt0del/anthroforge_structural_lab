"""Fit ellipsoids, superellipsoids and profile sweeps in the supplied regional frames."""
import numpy as np
import trimesh
from scipy.optimize import least_squares
from cgal_loft.loft import build_group, match
from cgal_loft.sections import cutter
from curves import get_section, spline_stations, transported
from guide_transfer import original_mapping, owners
from inputs import principal, span
from phase0 import mesh, samples, to_vtk
from trunks import forest_paths


def super_norm(p, exponent):
    a, b = exponent
    x, y, z = np.abs(p).T
    return ((x**(2/b) + y**(2/b))**(b/a) + z**(2/a))**(a/2)


def compact_fit(surface, ids, flexible):
    center, _, basis = principal(surface, ids)
    target = mesh(surface.vertices, surface.faces[ids])
    points = (samples(target, 4096, np.random.default_rng(530)) - center) @ basis
    scale = np.maximum(np.ptp(points, axis=0)/2, 1e-8)
    def residual(x):
        p = points - x[:3]
        norm = super_norm(p / (scale*x[3:6]), x[6:] if flexible else [1., 1.])
        return np.linalg.norm(p, axis=1) * (1 - 1/np.maximum(norm, 1e-12))
    lo, hi = np.r_[-scale, [.2]*3], np.r_[scale, [3.]*3]
    start = np.r_[np.zeros(3), np.ones(3)]
    args = (np.r_[start, 1., 1.], (np.r_[lo,.3,.3], np.r_[hi,2.,2.])) if flexible else (start,(lo,hi))
    fit = least_squares(residual, args[0], bounds=args[1]).x
    return dict(kind="compact", center=(center+basis@fit[:3]).tolist(), basis=basis.tolist(),
                axes=(scale*fit[3:6]).tolist(), exponent=fit[6:].tolist() if flexible else [1.,1.])


def compact_body(p):
    sphere = trimesh.creation.icosphere(subdivisions=3)
    points = sphere.vertices / super_norm(sphere.vertices, p["exponent"])[:,None]
    return mesh(np.asarray(p["center"]) + (points*p["axes"]) @ np.array(p["basis"]).T, sphere.faces)


def guide_sections(info, surface, model, fields, rid):
    graph = model[0], model[2], original_mapping(info, surface, model)
    labels = owners(surface, fields["region"], graph)
    paths = forest_paths(model[0], model[2][np.all(labels[model[2]] == rid, axis=1)])
    if len(paths) != 1:
        raise ValueError("The region has no single connected free-edge tree guide.")
    path = model[0][paths[0]]
    arc, centers, tangent = spline_stations(path, False, span(surface.vertices)/32)
    cloud = surface.vertices[np.unique(surface.faces[fields["region"] == rid])]
    axes, _ = transported(arc, centers, tangent, cloud, False)
    cut = cutter(to_vtk(surface))
    sections = [get_section(cut, c, t, a) for c,t,a in zip(centers, tangent, axes)]
    if any(s is None for s in sections):
        raise ValueError("A station is missing its closed source profile.")
    return sections


def ring_control(s, ellipse):
    uv = np.asarray(s["uv"])
    center = np.array(s["center"])
    axes = np.array(s["axes"])
    if not ellipse:
        return dict(center=center.tolist(), axes=axes.tolist(), profile=uv[::4].tolist())
    basis = np.linalg.eigh(np.cov(uv.T))[1].T
    xy = uv @ basis.T
    offset = .5*(xy.min(0)+xy.max(0))
    return dict(center=(center+offset@basis@axes).tolist(), axes=(basis@axes).tolist(), widths=(np.ptp(xy,axis=0)/2).tolist())


def sweep_fit(sections, count, ellipse):
    stations = np.linspace(0, len(sections)-1, min(count, len(sections))).round().astype(int)
    return dict(kind="sweep", rings=[ring_control(sections[i], ellipse) for i in stations],
                source_stations=stations.tolist(), station_count=len(sections))


def section(ring):
    if "profile" in ring:
        uv = ring["profile"]
    else:
        t = np.arange(32)*2*np.pi/32
        uv = (np.column_stack((np.cos(t), np.sin(t))) * ring["widths"]).tolist()
    return dict(center=ring["center"], axes=ring["axes"], uv=uv)


def sweep_body(p):
    sections = [section(ring) for ring in p["rings"]]
    orient_sections(sections)
    return build_group(match(sections, False))


def orient_sections(sections):
    centers = np.array([s["center"] for s in sections])
    for s, advance in zip(sections, np.gradient(centers, axis=0)):
        u, v = np.asarray(s["axes"])
        uv = np.array(s["uv"])
        area = np.sum(uv[:,0]*np.roll(uv[:,1],-1)-uv[:,1]*np.roll(uv[:,0],-1))
        if (np.cross(u,v)@advance) * area < 0:
            s["uv"] = uv[::-1].tolist()
