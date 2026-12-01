#!/usr/bin/env python3
"""CPU research baselines: cMCF + edge-collapse quotient, and raw interior sampled Voronoi.
Neither implements CGAL MCF, MATTopo or a certified MAT. All coordinates in input frame.
"""
import argparse,json,math,subprocess,time,sys,os
from pathlib import Path
import numpy as np
import scipy
from scipy.sparse import coo_matrix,diags
from scipy.sparse.linalg import spsolve
from scipy.spatial import cKDTree
from sampled_voronoi import extract
from scipy.sparse.csgraph import connected_components
import vtk
from phase0 import load,mesh,save,to_vtk,write_json,samples


def area_mass(x,f):
    t=x[f];a=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)/2
    return a,np.bincount(f.ravel(),weights=np.repeat(a/3,3),minlength=len(x))

def stiffness(x,f):
    t=x[f];den=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)
    if np.any(den<=0):raise ValueError('degenerate input triangles')
    i=[];j=[];w=[]
    for a,b,c in [(0,1,2),(1,2,0),(2,0,1)]:
        v=np.einsum('ij,ij->i',t[:,b]-t[:,a],t[:,c]-t[:,a])/den/2
        i.extend([f[:,b],f[:,c],f[:,b],f[:,c]]);j.extend([f[:,b],f[:,c],f[:,c],f[:,b]]);w.extend([v,v,-v,-v])
    return coo_matrix((np.concatenate(w),(np.concatenate(i),np.concatenate(j))),shape=(len(x),len(x))).tocsc()

def signed_distance(m):
    # VTK pseudonormal sign, on Phase 0 closed consistently oriented surfaces.
    d=vtk.vtkImplicitPolyDataDistance();d.SetInput(to_vtk(m))
    def query(x):return np.fromiter((d.EvaluateFunction(p) for p in x),float,count=len(x))
    return query

def edges_of(f):
    return np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0) if len(f) else np.empty((0,2),int)

def write_ma(path,v,r,e,f):
    e=np.asarray(e,int).reshape(-1,2);f=np.asarray(f,int).reshape(-1,3);v=np.asarray(v,float);r=np.asarray(r,float)
    if not np.isfinite(v).all() or not np.isfinite(r).all() or (r<0).any():raise ValueError('invalid MA data')
    with path.open('w') as s:
        s.write(f'{len(v)} {len(e)} {len(f)}\n')
        for p,rr in zip(v,r):s.write('v '+' '.join(f'{a:.15g}' for a in (*p,rr))+'\n')
        for a,b in e:s.write(f'e {a} {b}\n')
        for a,b,c in f:s.write(f'f {a} {b} {c}\n')

def complex_stats(v,r,e,f):
    e=np.asarray(e,int).reshape(-1,2);f=np.asarray(f,int).reshape(-1,3)
    es=edges_of(f);e=np.unique(np.concatenate([np.sort(e,axis=1),es]),axis=0)
    n=len(v);deg=np.bincount(e.ravel(),minlength=n);cc=connected_components(coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n,n)).tocsr(),directed=False)[0] if n else 0
    # Euler for full simplicial complex; only graph cycle rank computed (not sheet beta1).
    return dict(vertices=n,edges=len(e),faces=len(f),components=int(cc),isolated=int(np.sum(deg==0)),free_edges=len(e)-len(es),euler=int(n-len(e)+len(f)),graph_cycle_rank=int(len(e)-n+cc) if not len(f) else None,graph_endpoints=int(np.sum(deg==1)) if not len(f) else None,graph_junctions=int(np.sum(deg>2)) if not len(f) else None,radius_p10_p50_p90=np.quantile(r,[.1,.5,.9]).tolist() if len(r) else None)

def cmcf(m,out,graph_exe,steps=22):
    x0=np.asarray(m.vertices).copy();x=x0.copy();f=np.asarray(m.faces);S=stiffness(x,f);a0,m0=area_mass(x,f);d=signed_distance(m);A=float(a0.sum());scale=float(np.linalg.norm(np.ptp(x,axis=0)));history=[];selected=None;sd=out/'stages';sd.mkdir()
    # Fixed initial cotangent stiffness, current lumped mass. Log-spaced steps in squared diagonal units.
    times=np.geomspace(1e-7,0.012,steps)*scale**2;elapsed=0;tree=cKDTree(x0)
    for i in range(steps+1):
        if i:
            mass=np.maximum(mass,m0*1e-10);dt=times[i-1];x=spsolve(diags(mass,format='csc')+dt*S,mass[:,None]*x);elapsed+=dt
        a,mass=area_mass(x,f);ar=float(a.sum()/A);extent=float(np.linalg.norm(np.ptp(x,axis=0))/scale)
        displacement=np.linalg.norm(x-x0,axis=1);record=dict(step=i,time=float(elapsed/scale**2),area_ratio=ar,extent_ratio=extent,displacement_p95=float(np.quantile(displacement,.95)/scale))
        # Save all positions losslessly; identical face order and vertex correspondence.
        np.save(sd/f'{i:02d}.npy',x);history.append(record)
        if i and selected is None and ar<=.08:selected=i
        if ar<.005 or extent<.12:break
    if selected is None:selected=len(history)-1
    write_json(out/'stages.json',dict(history=history,graph_stage=selected,stage_rule='first area ratio <= 0.08, else last',source_vertex_order='input OBJ vertex order',formula='(M_t + dt*S_0) X_(t+1) = M_t X_t'))
    # Save a conventional mesh and contraction coordinates, not incorrectly labeling doubled sheets as MAT.
    xx=np.load(sd/f'{selected:02d}.npy');save(mesh(xx,f),out/'contracted.obj')
    tmp=out/'collapse-input.txt';tmp2=out/'collapse-output.txt'
    with tmp.open('w') as g:
        g.write(f'{len(xx)} {len(f)}\n');np.savetxt(g,xx,fmt='%.17g');np.savetxt(g,f,fmt='%d')
    subprocess.run([str(graph_exe),str(tmp),str(tmp2)],check=True)
    with tmp2.open() as g:
        nv,ne,no=map(int,g.readline().split());v=np.array([list(map(float,g.readline().split())) for _ in range(nv)]);e=np.array([list(map(int,g.readline().split())) for _ in range(ne)],int).reshape(-1,2);assignment=np.array([int(g.readline()) for _ in range(no)],int)
    tmp.unlink();tmp2.unlink();np.save(out/'surface_to_graph.npy',assignment)
    s=d(v);r=np.maximum(-s,0);empty=np.empty((0,3),int);write_ma(out/'result.ma',v,r,e,empty)
    meta=complex_stats(v,r,e,empty);meta.update(outside_vertices=int(np.sum(s>1e-9)),selected_stage=history[selected],stages=len(history),radius_note='triangle pseudonormal signed distance; zero for outside',correspondence_coverage=float(len(assignment)/len(x0)),backend='cMCF plus greedy geometric edge-collapse quotient; not CGAL')
    write_json(out/'metrics.json',meta);return meta

def coverage_gap(surface, vertices, radii):
    points = samples(surface, 2048, np.random.default_rng(20261201))
    distances, ids = cKDTree(vertices).query(points, k=min(32,len(vertices)))
    gap = distances - radii[ids]
    return float(np.quantile(gap.min(axis=1) if gap.ndim > 1 else gap,.95))


def store_voronoi(out, vertices, radii, edges, faces, mapping):
    edges = np.unique(np.concatenate([edges, edges_of(faces)]), axis=0)
    write_ma(out/'result.ma', vertices, radii, edges, faces)
    np.save(out/'surface_to_pole.npy', mapping)
    poles = np.unique(mapping[mapping >= 0])
    write_ma(out/'poles.ma', vertices[poles], radii[poles], [], [])
    metrics = complex_stats(vertices, radii, edges, faces)
    metrics.update(poles=len(poles), pole_correspondence_coverage=float(np.mean(mapping>=0)))
    return metrics


def voronoi(m, out, sites=None):
    sites = np.asarray(m.vertices if sites is None else sites)
    scale = float(np.linalg.norm(m.extents))
    v, r, e, f, mapping, stats = extract(sites, m.bounds, signed_distance(m), scale)
    meta = store_voronoi(out, v, r, e, f, mapping)
    meta.update(stats, backend='Qhull finite interior Voronoi complex; not certified MAT',
                sites=len(sites), interior_vertices=len(v), surface_ball_gap_p95=coverage_gap(m,v,r),
                radius_note='distance to actual mesh triangles; nearest-32-centres ball gap diagnostic only',
                inside_screen='VTK signed distance at vertices, edge midpoints and face centroids')
    write_json(out/'metrics.json', meta)
    return meta


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--input',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--method',choices=['cmcf','voronoi'],required=True);ap.add_argument('--graph-exe',type=Path,default=Path(__file__).resolve().parents[1]/'build/aflab_contract_graph');ap.add_argument('--steps',type=int,default=22);a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True);m=load(a.input);start=time.perf_counter();meta=cmcf(m,a.out,a.graph_exe.resolve(),a.steps) if a.method=='cmcf' else voronoi(m,a.out);meta['elapsed_seconds']=time.perf_counter()-start
    try:
        import resource
        meta['peak_rss_bytes']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024)
    except ImportError:meta['peak_rss_bytes']=None
    write_json(a.out/'metrics.json',meta);print(json.dumps(meta),flush=True)
if __name__=='__main__':main()
