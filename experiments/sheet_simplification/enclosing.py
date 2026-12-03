"""Build an enclosing projected sheet and a layered variant on the original 3D medial faces."""
import numpy as np
import shapely as geo
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient


def footprint(points, faces, grid):
    triangles = geo.polygons(np.ascontiguousarray(points[faces, :2]))
    return geo.union_all(triangles, grid_size=grid)


def offset_lines(raw, simple, outer):
    pts = np.asarray(raw.exterior.coords)[:-1]
    v = np.asarray(simple.exterior.coords)[:-1]
    index = {tuple(p):i for i,p in enumerate(pts)}
    sides = np.roll(v,-1,axis=0)-v
    normals = sides[:,[1,0]]*[-1,1]/np.linalg.norm(sides,axis=1)[:,None]
    values = []
    for p,end,normal in zip(v,np.roll(v,-1,axis=0),normals):
        i,j = index[tuple(p)],index[tuple(end)]
        chain = pts[(i+np.arange((j-i)%len(pts)+1))%len(pts)]
        distances = chain@normal
        values.append(distances.min() if outer else distances.max())
    return normals,np.asarray(values),v


def conservative_corner_fit(raw, step, outer):
    simple = orient(raw.simplify(step,preserve_topology=True),sign=1.)
    normals,offsets,v = offset_lines(raw,simple,outer)
    systems = np.stack((np.roll(normals,1,axis=0),normals),axis=1)
    right = np.column_stack((np.roll(offsets,1),offsets))
    good = abs(np.linalg.det(systems))>1e-8
    points = v.copy()
    points[good] = np.linalg.solve(systems[good],right[good,:,None])[:,:,0]
    far = np.linalg.norm(points-v,axis=1)>3*step
    points[far] = v[far]
    proposal = Polygon(points)
    if not proposal.is_valid:
        proposal = simple
    return raw.union(proposal) if outer else raw.intersection(proposal)


def bounded_ring(ring, step, outer):
    raw = orient(Polygon(ring),sign=1.)
    for scale in (1.,.5,.25,.125):
        poly = conservative_corner_fit(raw,step*scale,outer)
        if poly.geom_type=="Polygon" and not poly.is_empty and (outer or poly.area>=.95*raw.area):
            return poly
    return raw


def fit_polygon(raw, step):
    shell = bounded_ring(raw.exterior, step, True)
    holes = [bounded_ring(ring, step, False).exterior.coords for ring in raw.interiors
             if Polygon(ring).area > 1e-6*raw.area]
    result = Polygon(shell.exterior.coords, holes)
    if not result.is_valid or raw.difference(result).area > 1e-12*raw.area:
        raise ValueError("The enclosing rim failed the source coverage check")
    return result


def enclosing_polygon(raw, step, area_budget):
    for scale in (1., .5, .25, .125, .0625):
        candidate = fit_polygon(raw,step*scale)
        if candidate.area<=raw.area*(1+area_budget):
            return candidate
    return raw


def constrained_faces(polygon, spacing):
    import triangle
    rings = [np.asarray(r.coords)[:-1] for r in [polygon.exterior,*polygon.interiors]]
    points = np.vstack(rings)
    offsets = np.cumsum([0]+[len(r) for r in rings[:-1]])
    borders = [i+np.column_stack((np.arange(len(r)),np.roll(np.arange(len(r)),-1))) for i,r in zip(offsets,rings)]
    data = dict(vertices=points,segments=np.vstack(borders))
    if polygon.interiors:
        data["holes"] = [np.asarray(Polygon(r).representative_point().coords)[0] for r in polygon.interiors]
    mesh = triangle.triangulate(data, f"pQa{spacing**2/2:.14f}")
    return mesh["vertices"],mesh["triangles"]


def lift(xy, source, faces, radii):
    # Interpolate median depth across actual ray hits. For newly enclosed area use the nearest source triangle.
    from common import closest
    plane = np.column_stack((source[:,:2],np.zeros(len(source))))
    queries = np.column_stack((xy,np.zeros(len(xy))))
    _,ids,nearest = closest(queries,plane,faces)
    sample_xy = nearest[:,:2]
    z,r = ray_values(sample_xy, source, faces, radii, ids)
    return np.column_stack((xy,z)), r


def ray_sample(q,ids,projected,source,faces,radii,fallback):
    from trimesh.triangles import points_to_barycentric
    weights = points_to_barycentric(projected[ids],np.tile([*q,0.],(len(ids),1)))
    good = np.isfinite(weights).all(axis=1) & (weights.min(axis=1)>=-1e-7)
    if not np.any(good):
        return source[faces[fallback],2].mean(),radii[faces[fallback]].mean()
    fields = np.stack((source[faces[ids[good]],2],radii[faces[ids[good]]]),axis=-1)
    return np.median(np.einsum("ij,ijk->ik",weights[good],fields),axis=0)


def ray_values(xy, source, faces, radii, nearest):
    polygons = geo.polygons(np.ascontiguousarray(source[faces,:2]))
    projected = np.pad(source[faces,:2],((0,0),(0,0),(0,1)))
    tree = geo.STRtree(polygons)
    values = []
    for q,fallback in zip(xy,nearest):
        ids = tree.query(geo.Point(q).buffer(1e-11))
        values.append(ray_sample(q,ids,projected,source,faces,radii,fallback))
    return np.asarray(values).T


def chart(points,faces,radii,axes,diagonal,step,spacing):
    local = points@axes
    raw = footprint(local,faces,0.)
    blocks = [p for p in geo.get_parts(raw) if p.geom_type=="Polygon" and p.area>0]
    xyz,tri,rr = [],[],[]
    for p in blocks:
        fitted = enclosing_polygon(p,step*diagonal,2*step)
        poly = geo.set_precision(fitted,diagonal*1e-11).simplify(diagonal*1e-11)
        xy,indices = constrained_faces(poly,spacing*diagonal)
        lifted,values = lift(xy,local,faces,radii)
        tri.append(indices+sum(map(len,xyz)))
        xyz.append(lifted@axes.T)
        rr.append(values)
    return np.vstack(xyz),np.vstack(tri),np.concatenate(rr)
