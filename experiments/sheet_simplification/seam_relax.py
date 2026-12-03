"""Relax marked mixed-incidence curves and their incident triangles under a shared travel budget."""
import numpy as np
from scipy.optimize import isotonic_regression, minimize
from scipy.spatial import cKDTree
from bump_paths import unit
from bump_fit import admissible
from common import intersection_report, mesh
from detail_curves import arclength
from sheet_curves import network
from rim_graph import point_contacts
from turn_controls import binding


def guide(points, site, t):
    path, outside = site["path"],site["flanks"]
    a,b = points[path[0]],points[path[-1]]
    span = np.linalg.norm(b-a)/3
    forward = unit(b-a)
    left = a+span*unit(forward+unit(a-points[outside[0]]))
    right = b-span*unit(forward+unit(points[outside[1]]-b))
    u = np.asarray(t)[:,None]
    return (1-u)**3*a + 3*(1-u)**2*u*left + 3*(1-u)*u*u*right + u**3*b


def field_matrix(count, curves):
    ends, weights = binding(count,curves)
    mat = np.zeros((count,count))
    mat[np.arange(count),ends[:,0]] += 1-weights
    mat[np.arange(count),ends[:,1]] += weights
    return mat


def local_weights(points, faces, site, field, pinned, protected, radius):
    path = site["path"]
    neighborhood = faces[np.isin(faces,path[1:-1]).any(axis=1)]
    distance = cKDTree(points[path[1:-1]]).query(points)[0]
    candidates = set(np.flatnonzero(field[np.unique(neighborhood)].any(axis=0) & (distance <= radius)))
    fixed = {path[0],path[-1],*site["flanks"]} | point_contacts(faces) | protected
    if pinned:
        fixed.update(network(faces)[1])
    moving = sorted(candidates - set(np.where(field[list(fixed)].any(axis=0))[0]))
    return field[:,moving]


def ball_constraint(offset, weights):
    def value(flat):
        points = offset+weights@flat.reshape(-1,3)
        return 1-np.einsum("ij,ij->i",points,points)
    def jacobian(flat):
        points = offset+weights@flat.reshape(-1,3)
        return (-2*weights[:,:,None]*points[:,None,:]).reshape(len(points),-1)
    return dict(type="ineq",fun=value,jac=jacobian)


def oriented_areas(tri, face_weights, reference, floor):
    edge1, edge2 = tri[:,1]-tri[:,0], tri[:,2]-tri[:,0]
    normal = np.cross(reference[:,1]-reference[:,0],reference[:,2]-reference[:,0])
    normal /= np.sum(normal*normal,axis=1)[:,None]
    w1,w2 = face_weights[:,1]-face_weights[:,0],face_weights[:,2]-face_weights[:,0]
    def value(flat):
        dx = flat.reshape(-1,3)
        return np.sum(normal*np.cross(edge1+w1@dx,edge2+w2@dx),axis=1)-floor
    def jacobian(flat):
        dx = flat.reshape(-1,3)
        first = np.cross(edge2+w2@dx,normal)
        second = np.cross(normal,edge1+w1@dx)
        return (w1[:,:,None]*first[:,None,:]+w2[:,:,None]*second[:,None,:]).reshape(len(tri),-1)
    return dict(type="ineq",fun=value,jac=jacobian)


def constraints(start, original, ref, weights, faces, limit):
    moving = weights.any(axis=1)
    local = faces[moving[faces].any(axis=1)]
    tri,field = start[local]/limit,weights[local]
    return [ball_constraint((start[moving]-ref[moving])/limit,weights[moving]),
            oriented_areas(tri,field,original[local]/limit,.100002),
            oriented_areas(tri,field,ref[local]/limit,.000001)]


def objective(weights, ids, faces, displacement):
    edges = np.vstack((faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]))
    a,b = np.unique(np.sort(edges,axis=1),axis=0).T
    strain = weights[a]-weights[b]
    fit = weights[ids]
    h = fit.T@fit + .025*(strain.T@strain) + .004*np.eye(weights.shape[1])
    linear = fit.T@displacement
    def value(flat):
        dx = flat.reshape(-1,3)
        return .5*np.sum(dx*(h@dx))-np.sum(linear*dx)
    return value, lambda flat:(h@flat.reshape(-1,3)-linear).ravel()


def guarded_step(start, delta, ref, original, faces, limit):
    reason = admissible(start+delta,ref,original,faces,limit)
    if not reason:
        return start+delta,1.,""
    lower,upper = 0.,1.
    for _ in range(18):
        alpha = (lower+upper)/2
        if admissible(start+alpha*delta,ref,original,faces,limit):
            upper = alpha
        else:
            lower = alpha
    return start+lower*delta,lower,reason.replace("1.5% position allowance","position allowance")


def requested_shift(points, original, site, strength, limit):
    path = np.asarray(site["path"])
    arc = arclength(original[path])
    t = np.linspace(0.,1.,2049)
    _,nearest = cKDTree(guide(original,site,t)).query(original[path])
    ordered = isotonic_regression(t[nearest]).x
    target = guide(original,site,.85*ordered+.15*arc/arc[-1])
    return (original[path]+strength*(target-original[path])-points[path])/limit


def relax_site(points, original, ref, faces, weights, site, strength, limit):
    delta = requested_shift(points,original,site,strength,limit)
    loss, gradient = objective(weights,site["path"],faces,delta)
    bounds = constraints(points,original,ref,weights,faces,limit)
    result = minimize(loss,np.zeros(3*weights.shape[1]),jac=gradient,constraints=bounds,method="SLSQP",
                      options=dict(maxiter=250,ftol=1e-10))
    if not result.success:
        raise ValueError(f"Constrained relaxation failed at {site['name']}: {result.message}")
    displacement = limit*weights@result.x.reshape(-1,3)
    moved,alpha,reason = guarded_step(points,displacement,ref,original,faces,limit)
    crossings = intersection_report(mesh(points+displacement,faces))["pair_count"]
    return moved,dict(iterations=int(result.nit),accepted_fraction=alpha,guard=reason,proposed_crossings=crossings)


def relax_sites(model, ref, curves, sites, strength, pinned, limit, diagonal):
    original, faces = model[:2]
    points, report = original.copy(), {}
    field = field_matrix(len(points),curves)
    for site in sites:
        protected = {v for other in sites if other != site for v in other["path"]+other["flanks"]}
        weights = local_weights(original,faces,site,field,pinned,protected,.04*diagonal)
        points,report[site["name"]] = relax_site(points,original,ref,faces,weights,site,strength,limit)
    return points,report
