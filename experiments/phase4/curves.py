"""Arclength spline coordinates and transported cross-section frames on frozen graph paths."""
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.spatial.transform import Rotation

from cgal_loft.guide import arclength, chains, unit
from cgal_loft.loft import build_group, segments
from cgal_loft.sections import cutter, profile
from inputs import crossed, save_chart, span
from phase0 import to_vtk
from sheets import closest_faces
from phase1_extract import signed_distance


def spline_stations(points, closed, step):
    p = points[np.r_[True,np.linalg.norm(np.diff(points,axis=0),axis=1)>1e-11]]
    if len(p) < (4 if closed else 2):
        raise ValueError("Too few distinct guide nodes")
    knots = arclength(p)
    spline = CubicSpline(knots,p,axis=0,bc_type="periodic" if closed else "natural")
    dense = np.linspace(0,knots[-1],max(513,8*len(p)))
    length = arclength(spline(dense))
    s = np.linspace(0,length[-1],max(9 if closed else 3,int(np.ceil(length[-1]/step))+1))
    t = np.interp(s,length,dense)
    tangent = np.array([unit(v) for v in spline(t,1)])
    return s,spline(t),tangent


def transport(u, a, b):
    v = np.cross(a,b)
    dot = np.clip(a@b,-1,1)
    if dot < -1+1e-10:
        raise ValueError("Antiparallel tangents leave discrete transport ambiguous")
    return unit(u + np.cross(v,u) + np.cross(v,np.cross(v,u))/(1+dot))


def transported(s, centers, tangents, cloud, closed):
    offset = cloud - centers[0]
    radial = offset - (offset @ tangents[0])[:,None]*tangents[0]
    power = np.linalg.norm(radial,axis=1)
    anchor = np.flatnonzero(power >= power.max()*(1-1e-10))[0]
    u = [unit(radial[anchor])]
    for a,b in zip(tangents,tangents[1:]):
        u.append(transport(u[-1],a,b))
    angle = np.arctan2(np.cross(u[-1],u[0])@tangents[0],u[-1]@u[0]) if closed else 0.
    fixed = Rotation.from_rotvec(tangents*(angle*s/s[-1])[:,None]).apply(u)
    return np.stack((fixed,np.cross(tangents,fixed)),axis=1),float(angle)


def get_section(cut, c, t, axes):
    item = profile(cut,c,t,32)
    if item is None:
        return None
    offset = np.asarray(item["uv"]) @ item["axes"]
    item.update(uv=(offset @ axes.T).tolist(), axes=axes.tolist())
    return item


def ring_properties(uv):
    width = np.ptp(uv,axis=0)
    eig,vectors = np.linalg.eigh(np.cov(uv.T))
    gap = (eig[-1]-eig[0])/max(eig[-1],1e-20)
    twist = np.arctan2(vectors[1,-1],vectors[0,-1]) % np.pi if gap >= .02 else np.nan
    return [*width,twist]


def section_arrays(items, centers, axes):
    contours = np.full((len(items),32,2),np.nan)
    measures = np.full((len(items),3),np.nan)
    for i, section in enumerate(items):
        if section is not None:
            contours[i] = section["uv"]
            measures[i] = ring_properties(contours[i])
    world = centers[:,None,:] + contours @ axes
    return contours,measures,world


def curve_geometry(groups, centers, length):
    solids, edits = [], []
    for group in groups:
        solids.append(build_group(group))
        sections = []
        for section in group["sections"]:
            weight = np.exp(-np.linalg.norm(np.asarray(section["center"])-centers[len(centers)//2])**2/(.16*length)**2)
            uv = np.asarray(section["uv"])*[1+.10*weight,1]
            sections.append(dict(section,uv=uv))
        edits.append(build_group(dict(group,sections=sections)))
    return solids,edits


def assemble(parts):
    if not parts:
        return None
    import trimesh
    joined = trimesh.util.concatenate(parts)
    return crossed(joined.vertices,joined.faces)


def measure_path(surface, region, rid, path, cloud, cut, out, key):
    closed = np.array_equal(path[0],path[-1])
    s,c,t = spline_stations(path,closed,span(surface.vertices)/32)
    axes,angle = transported(s,c,t,cloud,closed)
    use = slice(None,-1) if closed else slice(None)
    items = [get_section(cut,p,n,uv) for p,n,uv in zip(c[use],t[use],axes[use])]
    contours,measures,world = section_arrays(items,c[use],axes[use])
    valid = np.isfinite(measures[:,0])
    owners = closest_faces(surface,world[valid].reshape(-1,3)).reshape(-1,32) if valid.any() else []
    wrong = int(np.sum(np.any(region[owners] != rid,axis=1))) if len(owners) else 0
    tag = save_chart(out,key,s=s,centers=c,tangents=t,axes=axes,contours=contours,measures=measures)
    solids,edits = curve_geometry(segments(items,closed),c,s[-1])
    score = path_score(items,s,axes,closed,angle,wrong,tag)
    score["outside_guide"] = int(np.sum(signed_distance(surface)(np.vstack((c,(c[:-1]+c[1:])/2)))>1e-7))
    return score,solids,edits


def path_score(items,s,axes,closed,angle,wrong,tag):
    return dict(geometry=tag,closed=bool(closed),length=float(s[-1]),stations=len(items),
                missing=sum(i is None for i in items),outside=sum(bool(i["center_outside"]) for i in items if i),
                wrong_region_stations=wrong,multiple_loops=sum(i["closed_loops"]>1 for i in items if i),
                holonomy_deg=float(np.degrees(angle)),seam_frame_error=float(np.linalg.norm(axes[0]-axes[-1])) if closed else None)


def curve_region(surface,region,rid,graph,owners,out,key):
    nodes, all_edges, mapping = graph
    edges = all_edges[np.all(owners[all_edges] == rid,axis=1)]
    paths,_ = chains(edges)
    cloud = surface.vertices[np.unique(surface.faces[region == rid])]
    cut = cutter(to_vtk(surface))
    return measure_paths(surface,region,rid,nodes,paths,cloud,cut,out,key,edges,mapping)


def measure_paths(surface,region,rid,nodes,paths,cloud,cut,out,key,edges,mapping):
    results,solids,edits = [],[],[]
    for i,path in enumerate(paths):
        try:
            result,base,changed = measure_path(surface,region,rid,nodes[path],cloud,cut,out,f"{key}-p{i}")
            solids.extend(base)
            edits.extend(changed)
        except ValueError as error:
            result = dict(error=str(error))
        results.append(dict(result,nodes=[int(x) for x in path]))
    mask = region == rid
    owned = np.isin(mapping[surface.faces[mask]],edges).mean(axis=1)
    return dict(paths=results,edges=len(edges),source_coverage=float(np.average(owned,weights=surface.area_faces[mask])),
                solid_crossings=assemble(solids),edited_crossings=assemble(edits))
