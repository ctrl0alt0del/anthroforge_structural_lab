"""Run the author kernel per manifold patch, then rejoin identical source-indexed interfaces."""
import json
import sys
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from common import BONES, LEVELS, case, incidence, interpolate, off, save
from patches import has_interior_edge, local_patch, manifold_patches


def prep_patch(root, index, v, f, diag, protected):
    origin, local = local_patch(v,f,protected)
    if not has_interior_edge(local):
        return []
    key = f"patch{index}"
    off(root/(key+".off"),v[origin],local)
    factor = 100*diag/np.linalg.norm(np.ptp(v[origin], axis=0))
    jobs = [[key,round(t*factor,12),"locked"] for t in LEVELS]
    return jobs + ([[key,round(.01*factor,12),"native"]] if index==0 else [])


def prepare(name, root):
    root.mkdir(exist_ok=True, parents=True)
    _,bone,(v,f,_,_,_),_,_ = case(name)
    diag = np.linalg.norm(bone.extents)
    protected = seams(f)
    np.savetxt(root/"locked.xyz",v[np.unique(list(protected))],fmt="%.17g")
    off(root/"whole.off",v,f)
    jobs = [["whole",round(diag/np.linalg.norm(np.ptp(v,axis=0)),12),"native"]]
    for index, ids in enumerate(manifold_patches(f)):
        jobs.extend(prep_patch(root,index,v,f[ids],diag,protected))
    (root/"jobs.json").write_text(json.dumps(jobs))


def seams(f):
    edges,_,counts = incidence(f)
    return set(map(tuple,edges[counts!=2]))


def load_off(path):
    from trimesh import load
    m = load(path,force="mesh",process=False)
    return np.asarray(m.vertices), np.asarray(m.faces)


def remapped_patch(v, r, origin, faces, file, offset):
    xyz, tri = load_off(file)
    dist, near = cKDTree(v[origin]).query(xyz)
    old, new = dist<1e-10, dist>=1e-10
    ids = np.empty(len(xyz),int)
    ids[old], ids[new] = origin[near[old]], np.arange(new.sum())+offset
    bound,_,degree = incidence(faces)
    out,_,valence = incidence(tri)
    before = set(map(tuple,np.sort(origin[bound[degree==1]], axis=1)))
    after = set(map(tuple,np.sort(ids[out[valence==1]],axis=1)))
    if before != after or (valence>2).any():
        raise ValueError("Patch seam changed in author output.")
    radius = interpolate(xyz[new],v[origin],faces,r[origin])[1] if new.any() else np.empty(0)
    return xyz[new],ids[tri],radius


def join(name, root, level, output):
    _,_,(v,f,_,_,r),_,_ = case(name)
    points,radii,faces,protected = [v],[r],[],seams(f)
    records = json.loads((root/"status.json").read_text())
    stats = dict(patches=0,attempted=0,failed=0,replaced=0)
    for i,ids in enumerate(manifold_patches(f)):
        jobs = [j for j in records if j["key"]==f"patch{i}" and j["mode"]=="locked"]
        stats["patches"]+=1
        if jobs and join_one(root,jobs[level],v,f[ids],r,points,radii,faces,stats,protected):
            continue
        faces.append(f[ids])
    tri = np.vstack(faces)
    keep, inverse = np.unique(tri,return_inverse=True)
    save(output,np.vstack(points)[keep],inverse.reshape(-1,3),np.concatenate(radii)[keep])
    return stats


def join_one(root,job,v,f,r,points,radii,faces,stats,protected):
    stats["attempted"]+=1
    if job["exit"]!=0:
        stats["failed"]+=1
        return False
    file = root/(job["key"]+"-"+str(job["tolerance"])+"-locked.off")
    origin, local = local_patch(v,f,protected)
    xyz,tri,radius = remapped_patch(v,r,origin,local,file,sum(map(len,points)))
    points.append(xyz)
    radii.append(radius)
    faces.append(tri)
    stats["replaced"]+=int(len(tri)<len(f))
    return True


if __name__=="__main__":
    for bone in BONES:
        prepare(bone,Path(sys.argv[1])/bone)
