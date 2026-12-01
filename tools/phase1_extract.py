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
from scipy.spatial import Voronoi,QhullError,cKDTree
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

def voronoi(m,out):
    x=np.asarray(m.vertices);scale=float(np.linalg.norm(np.ptp(x,axis=0)));d=signed_distance(m);joggle=False
    try:vo=Voronoi(x)
    except QhullError:vo=Voronoi(x,qhull_options='Qbb Qc Qz QJ');joggle=True
    vv=vo.vertices;inside=np.zeros(len(vv),bool);r0=np.zeros(len(vv));bbox=(np.all(vv>=m.bounds[0]-1e-10*scale,axis=1)&np.all(vv<=m.bounds[1]+1e-10*scale,axis=1));idx=np.flatnonzero(bbox);sd=d(vv[idx]);inside[idx]=sd< -1e-10*scale;r0[idx]=np.maximum(-sd,0)
    # Finite ridge polygons only; sorting by angle is independent of Qhull list order.
    ed=set();faces=set();rejected_infinite=0;partial=0;bad=0
    for sites,ids in zip(vo.ridge_points,vo.ridge_vertices):
        if min(ids)<0 or max(sites)>=len(x):rejected_infinite+=1;continue
        ids=np.asarray(ids,int)
        if not inside[ids].any():continue
        pp=vv[ids];n=x[sites[1]]-x[sites[0]];nn=np.linalg.norm(n)
        if nn==0:bad+=1;continue
        n/=nn;u=pp[0]-pp.mean(axis=0);u-=n*np.dot(u,n);un=np.linalg.norm(u)
        if un<1e-14*scale:bad+=1;continue
        u/=un;w=np.cross(n,u);c=pp-pp.mean(axis=0);ids=ids[np.argsort(np.arctan2(c@w,c@u))]
        for a,b in zip(ids,np.roll(ids,-1)):
            if a!=b and inside[a] and inside[b]:ed.add(tuple(sorted((int(a),int(b)))))
        if inside[ids].all():
            for i in range(1,len(ids)-1):
                t=tuple(sorted((int(ids[0]),int(ids[i]),int(ids[i+1]))));
                if len(set(t))==3:faces.add(t)
        else:partial+=1
    # Approximate embeddedness screening. No claim of exact clipping/certified MAT.
    e=np.array(sorted(ed),int).reshape(-1,2);f=np.array(sorted(faces),int).reshape(-1,3)
    if len(e):e=e[d(vv[e].mean(axis=1))<=1e-10*scale]
    if len(f):
        keep=d(vv[f].mean(axis=1))<=1e-10*scale
        for a,b in [(0,1),(1,2),(2,0)]:keep&=d((vv[f[:,a]]+vv[f[:,b]])/2)<=1e-10*scale
        f=f[keep]
    ids=np.flatnonzero(inside);index=np.full(len(vv),-1,int);index[ids]=np.arange(len(ids));v=vv[ids];r=r0[ids];e=index[e];f=index[f]
    # Remove numerically degenerate faces, retain their surviving edges, and keep every interior vertex.
    if len(f):f=f[np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)>1e-15*scale**2]
    e=np.unique(np.concatenate([e,edges_of(f)]),axis=0);write_ma(out/'result.ma',v,r,e,f)
    # Surface sample -> farthest interior Voronoi vertex (interior pole candidate) diagnostic, not a connected MAT.
    pole=np.full(len(x),-1,int)
    for i,regid in enumerate(vo.point_region[:len(x)]):
        z=np.array([k for k in vo.regions[regid] if k>=0 and inside[k]],int)
        if len(z):pole[i]=index[z[np.argmax(np.linalg.norm(vv[z]-x[i],axis=1))]]
    np.save(out/'surface_to_pole.npy',pole);poles=np.unique(pole[pole>=0]);write_ma(out/'poles.ma',v[poles],r[poles],[],[])
    # Sampled boundary distance to union of balls (nearest 32 centres, approximation, not reconstruction distance).
    rng=np.random.default_rng(20261201);p=samples(m,2048,rng);tree=cKDTree(v);dd,ii=tree.query(p,k=min(32,len(v)));gap=(dd-r[ii]).min(axis=1) if dd.ndim>1 else dd-r[ii]
    meta=complex_stats(v,r,e,f);meta.update(backend='Qhull finite interior Voronoi complex; not certified MAT',sites=len(x),voronoi_vertices=len(vv),interior_vertices=len(v),poles=len(poles),pole_correspondence_coverage=float(np.mean(pole>=0)),joggled=joggle,unbounded_ridges_omitted=rejected_infinite,partial_ridges=partial,degenerate_ridges=bad,surface_ball_gap_p95=float(np.quantile(gap,.95)),radius_note='distance to actual mesh triangles, not nearest site; nearest-32-centres ball gap diagnostic only',inside_screen='VTK pseudonormal signed distance at vertices, edge midpoints and face centroids; not certified containment')
    write_json(out/'metrics.json',meta);return meta

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--input',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--method',choices=['cmcf','voronoi'],required=True);ap.add_argument('--graph-exe',type=Path,default=Path(__file__).resolve().parents[1]/'build/aflab_contract_graph');ap.add_argument('--steps',type=int,default=22);a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True);m=load(a.input);start=time.perf_counter();meta=cmcf(m,a.out,a.graph_exe.resolve(),a.steps) if a.method=='cmcf' else voronoi(m,a.out);meta['elapsed_seconds']=time.perf_counter()-start
    try:
        import resource
        meta['peak_rss_bytes']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024)
    except ImportError:meta['peak_rss_bytes']=None
    write_json(a.out/'metrics.json',meta);print(json.dumps(meta),flush=True)
if __name__=='__main__':main()
