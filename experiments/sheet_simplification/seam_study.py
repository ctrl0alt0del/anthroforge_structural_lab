"""Replay the marked hip outline experiment on the archived bump-reduced medial sheet."""
import argparse
import json
from pathlib import Path
from zipfile import ZipFile
import numpy as np
from scipy.spatial import cKDTree
from common import case, checked_ma, save
from detail_curves import arclength
from detail_run import STORE, angle_footprints, check_output, compare, write_json
from seam_flap import certify_flap
from seam_relax import field_matrix, guide, relax_sites
from turn_audit import interp
from turn_run import inputs, sparse_rows

# stage, strength, pin shared points, remove the verified patch, cumulative displacement / diagonal
SETTINGS = (("previous",0,False,False,.015),("pinned",1,True,False,.015),("half",.5,False,False,.015),
            ("strong",1,False,False,.015),("flap",0,False,True,.015),("strong-flap",1,False,True,.015),
            ("wide-keep",1,False,False,.03),("wide",1,False,True,.03))


def camera(axes, angles):
    yaw,pitch = angles
    right = np.cos(yaw)*axes[:,0]+np.sin(yaw)*axes[:,2]
    depth = -np.sin(yaw)*axes[:,0]+np.cos(yaw)*axes[:,2]
    up = np.cos(pitch)*axes[:,1]-np.sin(pitch)*depth
    return np.column_stack((right,up,np.cross(right,up)))


def sample(points, step):
    arc = arclength(points)
    return interp(points,arc,np.linspace(0.,arc[-1],int(np.ceil(arc[-1]/step))+1))


def heights(points, original, sites, axes, diagonal):
    result = {}
    for site in sites:
        path = site["path"]
        line = sample(points[path],.0004*diagonal)
        curve = guide(original,site,np.linspace(0.,1.,4097))
        planar = axes[:,:2]
        result[site["name"]] = dict(height=float(cKDTree(curve).query(line)[0].max()/diagonal),
                                    projected=float(cKDTree(curve@planar).query(line@planar)[0].max()/diagonal),
                                    length=float(arclength(points[path])[-1]/diagonal))
    return result


def load_study():
    marks = json.loads((STORE/"hip-seam-sites.json").read_text())
    name = marks["specimen"]
    info = json.loads((STORE/"detail-cleanup.json").read_text())["bones"][name]
    digest = json.loads((STORE/"bump-fit.json").read_text())["bones"][name]["rows"][0]["sha256"]
    with ZipFile(STORE/"bump-fit.zip") as archive:
        base = checked_ma(archive,name+"/bumps.ma",digest)
    _,ref,lineage,_ = inputs(name)
    axes = np.asarray(info["axes"])
    return dict(base=base,ref=ref,curves=lineage["curves"],marks=marks,axes=axes,diagonal=info["diagonal"],
                camera=camera(axes,marks["screenshot_camera_radians"]),sha256=digest)


def model_for(study, setting):
    _,strength,pin,remove,limit = setting
    base = study["base"]
    ids = np.arange(len(base[1]))
    if remove:
        if not study["flap"]["accepted"]:
            raise ValueError("The requested flap removal did not qualify")
        ids = np.delete(ids,study["flap"]["faces"])
    model = base[0],base[1][ids],[],[],base[-1]
    if not strength:
        return base[0].copy(),ids,{}
    points,log = relax_sites(model,study["ref"][0],study["curves"],study["marks"]["sites"],
                             strength,pin,limit*study["diagonal"],study["diagonal"])
    return points,ids,log


def write_model(folder, key, study, points, faces):
    src = study["base"]
    ids,local = np.unique(src[1][faces],return_inverse=True)
    model = points[ids],local.reshape(-1,3),[],[],src[-1][ids]
    save(folder/(key+".ma"),model[0],model[1],model[-1])
    fields = field_matrix(len(points),study["curves"])[ids]
    controls = np.flatnonzero(fields.any(axis=0))
    cage = np.column_stack((points[controls],src[-1][controls]))
    np.testing.assert_allclose(fields[:,controls]@cage,np.column_stack((model[0],model[-1])),rtol=0,atol=2e-14)
    write_json(folder/(key+".json"),dict(source_vertices=ids.tolist(),source_faces=faces.tolist(),
               handles=controls.tolist(),cage=cage.tolist(),mesh_weights=sparse_rows(fields[:,controls])))
    return model,ids


def measure_stage(folder, study, setting):
    key,strength,pin,remove,limit = setting
    points,faces,log = model_for(study,setting)
    model,ids = write_model(folder,key,study,points,faces)
    d = study["diagonal"]
    travel = float(np.linalg.norm(points[ids]-study["ref"][0][ids],axis=1).max()/d)
    if travel > limit+1e-11:
        raise ValueError("Cumulative displacement exceeds the experiment setting")
    checks = check_output(folder/(key+".ma"),model,[1,1,0])
    views = angle_footprints(model,study["axes"])
    geometry = {k:compare(m,model,proj,views,d) for k,m,proj in study["contexts"]}
    bumps = heights(points,study["base"][0],study["marks"]["sites"],study["camera"],d)
    return dict(stage=key,strength=strength,pinned=pin,trimmed=remove,limit=limit,travel=travel,sites=bumps,
                solver=log,**checks,**geometry)


def run(work):
    s = load_study()
    folder = work/s["marks"]["specimen"]
    folder.mkdir(parents=True,exist_ok=True)
    s["flap"] = certify_flap(s["base"],s["marks"]["flap_edge"],s["diagonal"])
    _,_,original,_,_ = case(s["marks"]["specimen"])
    s["contexts"] = [(k,m,angle_footprints(m,s["axes"])) for k,m in (("baseline",s["base"]),("original",original))]
    rows = [measure_stage(folder,s,setting) for setting in SETTINGS]
    write_json(folder/"scores.json",dict(rows=rows,source_sha256=s["sha256"],flap=s["flap"],marks=s["marks"],
               camera=s["camera"].tolist(),diagonal=s["diagonal"]))
    for row in rows:
        print(row["stage"],row["triangles"],[round(e["height"]*100,2) for e in row["sites"].values()])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work",type=Path)
    run(parser.parse_args().work)
