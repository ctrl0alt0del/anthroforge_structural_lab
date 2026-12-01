#!/usr/bin/env python3
"""Deterministic Phase 0 dataset generation and evaluation. No skeleton extraction."""
import argparse,csv,json,math,platform,sys,time
from pathlib import Path
import numpy as np
import scipy
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra,connected_components
from scipy.spatial.transform import Rotation
import trimesh,vtk,skimage
from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray,vtk_to_numpy
from skimage.measure import marching_cubes
from inventory import ROOT,inventory_status,resolve,hash_file
from intersections import intersection_report
from isotropic import isotropic
PROJECT=Path(__file__).resolve().parents[1]
SEED=20261201

def write_json(p,x):p.write_text(json.dumps(x,indent=2,allow_nan=False)+'\n',encoding='utf-8')
def mesh(v,f):return trimesh.Trimesh(vertices=np.asarray(v,float),faces=np.asarray(f,np.int64),process=False)
def load(p):
    m=trimesh.load(p,force='mesh',process=False)
    if not isinstance(m,trimesh.Trimesh) or not len(m.faces) or not len(m.vertices) or not np.isfinite(m.vertices).all():raise ValueError('invalid mesh')
    return m

def weld(m):
    # STL is a triangle soup: merge exactly identical coordinates only.
    v,i=np.unique(np.asarray(m.vertices),axis=0,return_inverse=True);q=mesh(v,i[m.faces]);q.remove_unreferenced_vertices();return q

def transform(m,T):return mesh(np.asarray(m.vertices)@T[:3,:3].T+T[:3,3],m.faces)
def normalize(m):
    c=m.bounds.mean(axis=0);d=float(np.linalg.norm(m.extents))
    if d<=0:raise ValueError('zero extent')
    T=np.eye(4);T[:3,:3]/=d;T[:3,3]=-c/d;return transform(m,T),T,d

def graph(m):
    e=m.edges_unique;w=m.edges_unique_length
    return coo_matrix((np.r_[w,w],(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(len(m.vertices),len(m.vertices))).tocsr()

def stats(m):
    v=np.asarray(m.vertices);f=np.asarray(m.faces);e,c=np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0,return_counts=True)
    nc,_=connected_components(graph(m),directed=False);dup=len(f)-len(np.unique(np.sort(f,axis=1),axis=0));deg=int(np.count_nonzero(m.area_faces<=1e-18*max(1.,float(np.linalg.norm(m.extents))**2)))
    # Vertex-link manifold test: each link is a single cycle or boundary path.
    links=[[] for _ in v]
    for a,b,c0 in f:links[a].append((b,c0));links[b].append((a,c0));links[c0].append((a,b))
    bad=0
    for pairs in links:
        adj={}
        for a,b in pairs:adj.setdefault(a,[]).append(b);adj.setdefault(b,[]).append(a)
        degrees=[len(x) for x in adj.values()]
        if not adj or any(x not in (1,2) for x in degrees) or degrees.count(1) not in (0,2):bad+=1;continue
        seen=set();stack=[next(iter(adj))]
        while stack:
            x=stack.pop()
            if x in seen:continue
            seen.add(x);stack.extend(adj[x])
        bad+=int(len(seen)!=len(adj))
    chi=int(len(v)-len(e)+len(f));boundary=int(np.count_nonzero(c==1));nonman=int(np.count_nonzero(c>2));winding=bool(m.is_winding_consistent)
    closed=boundary==0 and nonman==0 and bad==0 and dup==0 and deg==0
    betti=[int(nc),int(2*nc-chi),int(nc)] if closed and winding else None
    w=m.edges_unique_length
    return dict(vertices=len(v),faces=len(f),edges=len(e),components=int(nc),euler=chi,boundary_edges=boundary,nonmanifold_edges=nonman,nonmanifold_vertices=bad,duplicate_faces=int(dup),degenerate_faces=deg,watertight=bool(closed),winding_consistent=winding,surface_betti=betti,signed_volume=float(m.volume) if closed and winding else None,surface_area=float(m.area),bounds=m.bounds.tolist(),edge_length_quantiles=np.quantile(w,[0,.05,.5,.95,1]).tolist(),edge_cv=float(w.std()/max(w.mean(),1e-30)),self_intersections=intersection_report(m))

def to_vtk(m):
    p=vtk.vtkPolyData();points=vtk.vtkPoints();points.SetData(numpy_to_vtk(np.ascontiguousarray(m.vertices),deep=True));p.SetPoints(points)
    f=np.asarray(m.faces,np.int64);cells=vtk.vtkCellArray();cells.SetData(numpy_to_vtkIdTypeArray(np.arange(0,3*(len(f)+1),3,dtype=np.int64),deep=True),numpy_to_vtkIdTypeArray(f.ravel(),deep=True));p.SetPolys(cells);return p

def from_vtk(p):
    if not p.GetNumberOfPolys():raise ValueError('empty VTK output')
    o=vtk_to_numpy(p.GetPolys().GetOffsetsArray());c=vtk_to_numpy(p.GetPolys().GetConnectivityArray())
    if not np.all(np.diff(o)==3):raise ValueError('nontriangle output')
    return mesh(vtk_to_numpy(p.GetPoints().GetData()).copy(),c.reshape(-1,3).copy())

def refine(m):
    f=vtk.vtkAdaptiveSubdivisionFilter();f.SetInputData(to_vtk(m));f.SetMaximumEdgeLength(float(np.quantile(m.edges_unique_length,.7)));f.SetMaximumTriangleArea(1e10);f.SetMaximumNumberOfPasses(4);f.SetMaximumNumberOfTriangles(max(1000,12*len(m.faces)));f.Update();return from_vtk(f.GetOutput())

def decimate(m,report=None):
    attempts=[]
    for reduction in (.65,.55,.45,.35,.25,.15):
        f=vtk.vtkDecimatePro();f.SetInputData(to_vtk(m));f.SetTargetReduction(reduction);f.PreserveTopologyOn();f.SplittingOff();f.BoundaryVertexDeletionOff();f.Update();q=from_vtk(f.GetOutput());n=intersection_report(q)['pair_count'];valid=q.is_watertight and q.is_winding_consistent and q.euler_number==m.euler_number and n==0
        attempts.append(dict(requested_reduction=reduction,actual_reduction=1-len(q.faces)/len(m.faces),intersection_pairs=n,accepted=bool(valid)))
        if valid and len(q.faces)<len(m.faces):
            if report is not None:report.update(attempts=attempts,accepted_reduction=reduction,actual_reduction=1-len(q.faces)/len(m.faces))
            return q
    raise ValueError(f'no valid decimation: {attempts}')

def samples(m,n,rng):
    i=rng.choice(len(m.faces),n,p=m.area_faces/m.area);uv=rng.random((n,2));mask=uv.sum(axis=1)>1;uv[mask]=1-uv[mask];t=m.triangles[i];return t[:,0]+uv[:,0,None]*(t[:,1]-t[:,0])+uv[:,1,None]*(t[:,2]-t[:,0])

def distance(a,b,seed,n):
    def directed(x,y,seed):
        pts=samples(x,n,np.random.default_rng(seed));loc=vtk.vtkStaticCellLocator();loc.SetDataSet(to_vtk(y));loc.BuildLocator();out=[];cp=[0.,0.,0.];cid=vtk.reference(0);sid=vtk.reference(0);d2=vtk.reference(0.)
        for p in pts:loc.FindClosestPoint(p,cp,cid,sid,d2);out.append(math.sqrt(max(0.,float(d2))))
        return np.array(out)
    ab=directed(a,b,seed);ba=directed(b,a,seed+1);x=np.r_[ab,ba]
    return dict(samples_per_direction=n,mean=float(x.mean()),rms=float(np.sqrt(np.mean(x*x))),p95=float(np.quantile(x,.95)),sampled_hausdorff=float(x.max()),reference_to_variant_mean=float(ab.mean()),variant_to_reference_mean=float(ba.mean()))

def variants(m,seed):
    I=np.eye(4);rng=np.random.default_rng(seed);v=np.asarray(m.vertices);normal=m.vertex_normals
    # Factories evaluated individually, so one failure cannot suppress later variants.
    yield 'baseline',lambda:m,I,{},'preserve'
    iso_params={'iterations_requested':4,'max_faces':16000,'min_faces':2500}
    def uniform():
        q,report=isotropic(m,to_vtk,from_vtk,mesh,iterations=4,max_faces=16000);iso_params.update(report);return q
    yield 'isotropic_remesh',uniform,I,iso_params,'preserve'
    decimation_params={'target_face_reduction':.65,'preserve_topology':True,'backoff_if_intersecting':True}
    yield 'decimated',lambda:decimate(m,decimation_params),I,decimation_params,'preserve'
    yield 'subdivided',lambda:mesh(*trimesh.remesh.subdivide(v,m.faces)),I,{'iterations':1},'preserve'
    T=I.copy();T[:3,:3]=Rotation.from_euler('xyz',[31,67,19],degrees=True).as_matrix();yield 'rotated',lambda T=T:transform(m,T),T,{'degrees_xyz':[31,67,19]},'preserve'
    T=I.copy();T[:3,:3]*=3.7;yield 'rescaled',lambda T=T:transform(m,T),T,{'scale':3.7},'preserve'
    e=m.edges_unique;w=m.edges_unique_length;s=np.bincount(e.ravel(),weights=np.repeat(w,2),minlength=len(v));c=np.bincount(e.ravel(),minlength=len(v));local=s/np.maximum(c,1)
    for k,amp in [('noise_low',.04),('noise_high',.12)]:
        off=np.clip(rng.normal(size=len(v)),-2,2)*np.minimum(local*amp,amp*.01)
        yield k,lambda off=off:mesh(v+normal*off[:,None],m.faces),I,{'normal_noise_fraction_of_local_edge':amp,'max_sigma_global_diagonal_fraction':amp*.01},'preserve'
    idx=int(rng.integers(len(v)));d=dijkstra(graph(m),directed=False,indices=idx);radius=max(.025,4*float(np.median(w)));fall=np.maximum(0,1-(d/radius)**2)**2
    for k,amp in [('bump_small',.10),('bump_large',.40)]:
        h=amp*radius;yield k,lambda h=h:mesh(v+normal*(h*fall)[:,None],m.faces),I,{'center_vertex':idx,'radius':radius,'height':h,'affected_vertices':int(np.count_nonzero(fall))},'preserve'
    def smooth():
        q=m.copy();trimesh.smoothing.filter_taubin(q,lamb=.5,nu=.53,iterations=10);return q
    yield 'smoothed',smooth,I,{'method':'Taubin','iterations':10,'lambda':.5,'nu':.53},'preserve'
    def damage():
        q=mesh(v,np.asarray(m.faces)[1:]);q.remove_unreferenced_vertices();return q
    yield 'damaged_open',damage,I,{'removed_face_index':0},'break'

def save(m,p):p.write_text(trimesh.exchange.obj.export_obj(m,include_normals=False,include_color=False,include_texture=False,digits=17)+'\n',encoding='utf-8')

def controls(out):
    out.mkdir(parents=True,exist_ok=True)
    for name in ['curved_tube','bent_plate']:
        p=PROJECT/'examples'/'fixtures'/f'{name}.obj';(out/p.name).write_bytes(p.read_bytes());(out/p.with_suffix('.ma').name).write_bytes(p.with_suffix('.ma').read_bytes())
    # Implicit union of capsules: known generating Y graph, not exact MAT.
    nodes=np.array([[0,0,-.9],[0,0,0],[-.65,0,.7],[.65,0,.7]]);edges=[(0,1),(1,2),(1,3)];rad=.16
    g=np.linspace(-1.15,1.15,90);pts=np.stack(np.meshgrid(g,g,g,indexing='ij'),axis=-1);field=np.full(pts.shape[:-1],np.inf)
    for a,b in edges:
        aa=nodes[a];ab=nodes[b]-aa;t=np.clip(np.sum((pts-aa)*ab,axis=-1)/np.dot(ab,ab),0,1);field=np.minimum(field,np.linalg.norm(pts-(aa+t[...,None]*ab),axis=-1)-rad)
    v,f,_,_=marching_cubes(field,level=0,spacing=(g[1]-g[0],)*3,allow_degenerate=False);q=mesh(v+g[0],f);q.fix_normals();save(q,out/'branch.obj');(out/'branch.ma').write_text('4 3 0\n'+''.join(f'v {a} {b} {c} {rad}\n' for a,b,c in nodes)+''.join(f'e {a} {b}\n' for a,b in edges))
    torus=trimesh.creation.torus(major_radius=.7,minor_radius=.18,major_sections=80,minor_sections=32);save(torus,out/'ring.obj');n=80;angles=np.linspace(0,2*np.pi,n,endpoint=False);(out/'ring.ma').write_text(f'{n} {n} 0\n'+''.join(f'v {.7*np.cos(t)} {.7*np.sin(t)} 0 .18\n' for t in angles)+''.join(f'e {i} {(i+1)%n}\n' for i in range(n)))
    meta={name:{'expected_surface_betti':[1,2,1] if name=='ring' else [1,0,1],'ground_truth':description} for name,description in [('curved_tube','analytic generating center curve; radii indicative'),('bent_plate','analytic generating sheet; not exact MAT'),('branch','capsule union generating graph; not exact MAT'),('ring','torus center circle')]};write_json(out/'ground_truth.json',meta);return meta

def montage(root,rows):
    import matplotlib;matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from render import surface,VIEWS
    names=sorted({r['specimen'] for r in rows});chosen=['baseline','isotropic_remesh','decimated','noise_high','bump_small','bump_large','damaged_open']
    if not names:return
    fig,axes=plt.subplots(len(names),len(chosen),figsize=(17,2.65*len(names)),squeeze=False);lookup={(r['specimen'],r['variant']):r for r in rows};T=VIEWS[-1][1]
    for i,name in enumerate(names):
        for j,k in enumerate(chosen):
            ax=axes[i,j];r=lookup.get((name,k));ax.set_aspect('equal');ax.axis('off');ax.set_xlim(-.58,.58);ax.set_ylim(-.58,.58)
            if r:
                m=load(root/r['path']);surface(ax,(m.vertices,m.faces),T,'#8298b5');ax.set_title((name.replace('_',' ').title()+'\n' if j==0 else '')+k.replace('_',' ')+'\n'+f"{r['stats']['faces']:,} faces",fontsize=9)
    fig.suptitle('Phase 0 benchmark variants — common normalized scale; not skeletonization results',fontsize=13);fig.tight_layout();fig.savefig(root/'overview.png',dpi=130,bbox_inches='tight');plt.close(fig)

def prepare(a):
    root=a.out.resolve();root.mkdir(parents=True,exist_ok=False);start=time.time();rows=[];fail=[];inv=inventory_status(a.inventory);sources=[]
    fail.extend(inv['errors'])
    if a.require_all and inv['pending_kinds']:fail.append({'error':'missing anatomy: '+', '.join(inv['pending_kinds'])})
    if not a.synthetic_only:
        for rec in inv['records']:sources.append((rec['id'],resolve(a.inventory,rec['id']),rec['sha256'],rec['units'],None,'anatomical'))
    if not a.anatomy_only:
        for name,truth in controls(root/'synthetic_source').items():
            p=root/'synthetic_source'/f'{name}.obj';sources.append((name,p,hash_file(p)[0],'synthetic_units',truth,'synthetic'))
    for name,path,digest,units,truth,kind in sources:
        folder=root/'meshes'/name;folder.mkdir(parents=True)
        try:
            raw=load(path);indexed=weld(raw);base,T,d=normalize(indexed);ss=stats(base)
            if truth and ss['surface_betti']!=truth['expected_surface_betti']:raise ValueError(f'ground truth topology mismatch: {ss["surface_betti"]}')
            write_json(folder/'source.json',dict(id=name,kind=kind,sha256=digest,units=units,raw_vertex_count=len(raw.vertices),raw_face_count=len(raw.faces),exact_welded_stats=stats(indexed),normalization=T.tolist(),inverse_normalization=np.linalg.inv(T).tolist(),source_diagonal=d,ground_truth=truth))
            for variant,create,A,params,policy in variants(base,a.seed):
                try:
                    t=time.perf_counter();m=create();q=stats(m);p=folder/(variant+'.obj');save(m,p);delta=distance(base,transform(m,np.linalg.inv(A)),a.seed,a.samples);composed=A@T
                    same=all(q[k]==ss[k] for k in ['surface_betti','components','boundary_edges','nonmanifold_edges','nonmanifold_vertices','euler','winding_consistent','duplicate_faces','degenerate_faces'])
                    ok=q['boundary_edges']>ss['boundary_edges'] if policy=='break' else same
                    embedded=q['self_intersections']['pair_count']==0
                    if not embedded:fail.append({'specimen':name,'variant':variant,'error':'self-intersection detected','pairs':q['self_intersections']['pair_count']})
                    if variant=='isotropic_remesh' and q['edge_cv']>=ss['edge_cv'] and ss['edge_cv']>.2:fail.append({'specimen':name,'variant':variant,'error':'edge uniformity did not improve'})
                    r=dict(specimen=name,kind=kind,variant=variant,path=p.relative_to(root).as_posix(),sha256=hash_file(p)[0],source_sha256=digest,seed=a.seed,parameters=params,transform_original_to_variant=composed.tolist(),inverse_coordinate_transform=np.linalg.inv(composed).tolist(),geometry_deformation_is_invertible=variant in ('baseline','rotated','rescaled'),stats=q,expected_topology_policy=policy,topology_test_passed=bool(ok),embedding_test_passed=bool(embedded),distance_in_reference_normalized_coordinates=delta,seconds=time.perf_counter()-t)
                    rows.append(r);write_json(folder/(variant+'.json'),r)
                    if not ok:fail.append({'specimen':name,'variant':variant,'error':'topology expectation failed'})
                except Exception as exc:fail.append({'specimen':name,'variant':variant,'error':str(exc)})
        except Exception as exc:fail.append({'specimen':name,'error':str(exc)})
        print(f'{name}: {sum(r["specimen"]==name for r in rows)} variants',flush=True)
    report={'schema_version':1,'seed':a.seed,'environment':{'python':sys.version,'platform':platform.platform(),'numpy':np.__version__,'trimesh':trimesh.__version__,'vtk':vtk.vtkVersion.GetVTKVersion(),'scipy':scipy.__version__,'skimage':skimage.__version__},'inventory_pending_kinds':inv['pending_kinds'],'inventory_records':inv['records'],'records':rows,'failures':fail,'limitations':['Self intersections use double-precision BVH/SAT with small inward trim for incident triangles; not certified exact predicates','Surface Betti numbers only for closed orientable manifold; not volume homology','Distances are sampled point-to-triangle estimates, not certified bounds','Approximate isotropic remeshing with target edge length and surface projection; invalid passes rejected'],'elapsed_seconds':time.time()-start};write_json(root/'manifest.json',report)
    with (root/'summary.csv').open('w',newline='',encoding='utf-8') as f:
        cols=['specimen','kind','variant','vertices','faces','components','euler','boundary_edges','nonmanifold_edges','nonmanifold_vertices','watertight','winding_consistent','surface_betti','topology_test_passed','embedding_test_passed','mean','p95','sampled_hausdorff','edge_cv'];w=csv.DictWriter(f,fieldnames=cols);w.writeheader()
        for r in rows:
            merged={**r,**r['stats'],**r['distance_in_reference_normalized_coordinates']};w.writerow({k:merged.get(k) for k in cols})
    if not a.no_render:montage(root,rows)
    print(json.dumps({'out':str(root),'specimens':len(sources),'variants':len(rows),'failures':fail,'pending_anatomy':inv['pending_kinds']},indent=2));return 1 if fail else 0

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--inventory',type=Path,default=ROOT);p.add_argument('--out',type=Path,required=True);p.add_argument('--seed',type=int,default=SEED);p.add_argument('--samples',type=int,default=2048);p.add_argument('--require-all',action='store_true');p.add_argument('--no-render',action='store_true');g=p.add_mutually_exclusive_group();g.add_argument('--synthetic-only',action='store_true');g.add_argument('--anatomy-only',action='store_true');a=p.parse_args()
    if a.samples<=0:p.error('--samples must be positive')
    if a.synthetic_only and a.require_all:p.error('cannot require anatomy for synthetic-only run')
    return prepare(a)
if __name__=='__main__':sys.exit(main())
