"""Reference distances, compact frames and invariance checks."""
import json
import io
import subprocess
import sys
from pathlib import Path
import numpy as np
import vtk
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree
from vtk.util.numpy_support import numpy_to_vtk

from inputs import ROOT, ROT, SHIFT, crossed, p95, principal, save_chart
from charts import aligned_error
from phase0 import graph, mesh, to_vtk
from phase1_extract import signed_distance
from render import load_ma


def compact(surface, rid, ids, out, tag):
    vids, inverse = np.unique(surface.faces[ids],return_inverse=True)
    center, eig, axes = principal(surface,ids)
    local = (surface.vertices[vids]-center) @ axes
    gap = abs(np.diff(eig))/max(eig[0],1e-20)
    faces = inverse.reshape(-1,3)
    moved = center + 1.10*local @ axes.T
    key = save_chart(out,tag,center=center,axes=axes,eigenvalues=eig,local=local,source_vertices=vids,
                     faces=faces,edited=moved)
    return dict(geometry=key,axis_gaps=gap.tolist(),ambiguous=bool(np.any(gap<.02)),
                center_distance=float(signed_distance(surface)([center])[0]),edited_crossings=crossed(moved,faces))


def reeb_graph(part):
    adjacency = graph(part)
    first = int(np.argmax(dijkstra(adjacency,indices=0)))
    field = dijkstra(adjacency,indices=first)
    order = np.lexsort((np.arange(len(field)),np.round(field/field.max(),12)))
    rank = np.empty(len(field))
    rank[order] = np.arange(len(field))
    model = vtk.vtkReebGraph()
    code = model.Build(to_vtk(part),numpy_to_vtk(rank,deep=True))
    if code < 0:
        return dict(error=f"VTK Reeb build {code}")
    return dict(nodes=model.GetNumberOfVertices(),edges=model.GetNumberOfEdges(),
                cycle_rank=model.GetNumberOfEdges()-model.GetNumberOfVertices()+1)


def reeb(surface, ids):
    vertices, inverse = np.unique(surface.faces[ids],return_inverse=True)
    buffer = io.BytesIO()
    np.savez(buffer,vertices=surface.vertices[vertices],faces=inverse.reshape(-1,3))
    try:
        run = subprocess.run([sys.executable,str(Path(__file__))],input=buffer.getvalue(),
                             capture_output=True,timeout=20,check=True)
        return json.loads(run.stdout)
    except subprocess.TimeoutExpired:
        return dict(error="VTK Reeb diagnostic exceeded 20 seconds")
    except subprocess.CalledProcessError as error:
        return dict(error=f"VTK Reeb diagnostic exited {error.returncode}")


def analytic_guide(name):
    base = ROOT/"benchmarks/phase0-v2"
    path = base/"synthetic_source"/(name+".ma")
    if not path.is_file():
        return None
    points, faces, edges, _, _ = load_ma(path)
    matrix = np.array(json.loads((base/"meshes"/name/"source.json").read_text())["normalization"])
    return points @ matrix[:3,:3].T+matrix[:3,3],faces,edges


def sampled_edges(points, edges):
    t = np.linspace(0,1,65)[:,None]
    return np.vstack([points[a]*(1-t)+points[b]*t for a,b in edges])


def control_error(name, rec, out):
    guide = analytic_guide(name)
    if guide is None:
        return {}
    p,f,e = guide
    if len(e) and rec["dimension"] == 1:
        arrays = [np.load(out/(i["geometry"]+".npz"))["centers"] for i in rec["paths"] if "geometry" in i]
        if arrays:
            actual = np.vstack([sampled_edges(a,np.column_stack((np.arange(len(a)-1),np.arange(1,len(a))))) for a in arrays])
            expected = sampled_edges(p,e)
            return dict(to_guide_p95=p95(cKDTree(expected).query(actual)[0]),from_guide_p95=p95(cKDTree(actual).query(expected)[0]))
    if len(f) and rec["dimension"] == 2 and rec["charts"]:
        mids = np.vstack([np.load(out/(c["geometry"]+".npz"))["mid"] for c in rec["charts"]])
        return dict(to_guide_p95=p95(abs(signed_distance(mesh(p,f))(mids))))
    return {}


def load_pair(out, one, two, key):
    return (np.load(out/(row[key]+".npz")) for row in (one,two))


def curve_stability(out, first, second):
    if [p["nodes"] for p in first["paths"]] != [p["nodes"] for p in second["paths"]]:
        return dict(same_paths=False)
    path_errors, frame_errors = [], []
    for a,b in zip(first["paths"],second["paths"]):
        if "geometry" not in a or "geometry" not in b:
            return dict(same_paths=False)
        with np.load(out/(a["geometry"]+".npz")) as x, np.load(out/(b["geometry"]+".npz")) as y:
            if x["s"].shape != y["s"].shape:
                return dict(same_paths=False)
            path_errors.append(np.linalg.norm((y["centers"]-SHIFT)@ROT-x["centers"],axis=1).max())
            frame_errors.append(np.max(abs(y["axes"]@ROT-x["axes"])))
    return dict(same_paths=bool(path_errors),path_error=float(max(path_errors,default=0)),frame_error=float(max(frame_errors,default=0)))


def sheet_stability(out, first, second):
    old, new = first["charts"],second["charts"]
    errs = {m:[] for m in ("uniform","harmonic","spectral")}
    mid_errors = []
    if len(old) != len(new):
        return dict(same_charts=False)
    for a,b in zip(old,new):
        x,y = load_pair(out,a,b,"geometry")
        if not np.array_equal(x["source_faces"],y["source_faces"]):
            return dict(same_charts=False)
        mid_errors.append(np.linalg.norm((y["mid"]-SHIFT)@ROT-x["mid"],axis=1).max())
        compare_uv(out,a,b,errs)
        x.close()
        y.close()
    return dict(same_charts=bool(old),mid_error=float(max(mid_errors,default=0)),uv_error={m:max(v,default=None) for m,v in errs.items()})


def compare_uv(out, a, b, errs):
    for m in errs:
        if all("coordinates" in c["methods"][m] for c in (a,b)):
            x,y = load_pair(out,a["methods"][m],b["methods"][m],"coordinates")
            errs[m].append(aligned_error(x["uv"],y["uv"]))
            x.close()
            y.close()


def compact_stability(out, a, b):
    x,y = load_pair(out,a,b,"geometry")
    alignment = np.abs(np.diag(x["axes"].T @ ROT.T @ y["axes"]))
    result = dict(center_error=float(np.linalg.norm((y["center"]-SHIFT)@ROT-x["center"])),
                  eigen_error=float(np.max(abs(x["eigenvalues"]-y["eigenvalues"]))),axis_cosines=alignment.tolist())
    x.close()
    y.close()
    return result


if __name__ == "__main__":
    with np.load(io.BytesIO(sys.stdin.buffer.read())) as saved:
        print(json.dumps(reeb_graph(mesh(saved["vertices"],saved["faces"]))))
