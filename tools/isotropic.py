"""Approximate isotropic remeshing with split/collapse/flip/tangential relaxation.
Topology, embedding and reference error are checked by the benchmark harness.
This is a CPU experimental implementation, not an exact-predicate CAD mesher.
"""
import numpy as np
import vtk
from intersections import intersection_report

def topology(f,n):
    directed=np.stack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]],axis=1).reshape(-1,2)
    edges, inv, counts=np.unique(np.sort(directed,axis=1),axis=0,return_inverse=True,return_counts=True)
    inv=inv.reshape(-1,3); order=np.argsort(inv.ravel(),kind='stable'); starts=np.r_[0,np.cumsum(counts)]
    incident=[[] for _ in range(n)];neighbors=[set() for _ in range(n)]
    for i,tri in enumerate(f):
        for x in tri:incident[x].append(i)
    for a,b in edges:neighbors[a].add(b);neighbors[b].add(a)
    return edges,inv,counts,order,starts,incident,neighbors

def normals(v,f):
    t=v[f];return np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])

def projector(m,to_vtk):
    locator=vtk.vtkStaticCellLocator();locator.SetDataSet(to_vtk(m));locator.BuildLocator()
    def project(v):
        result=np.empty_like(v);cp=[0.,0.,0.];cid=vtk.reference(0);sid=vtk.reference(0);d2=vtk.reference(0.)
        for i,p in enumerate(v):locator.FindClosestPoint(p,cp,cid,sid,d2);result[i]=cp
        return result
    return project

def split_long(v,f,target):
    directed=np.stack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]],axis=1).reshape(-1,2)
    edges,inv=np.unique(np.sort(directed,axis=1),axis=0,return_inverse=True);inv=inv.reshape(-1,3)
    selected=np.linalg.norm(v[edges[:,0]]-v[edges[:,1]],axis=1)>4*target/3
    new=np.full(len(edges),-1,dtype=np.int64);new[selected]=np.arange(len(v),len(v)+selected.sum())
    nv=np.vstack([v,(v[edges[selected,0]]+v[edges[selected,1]])*.5]);mids=new[inv];result=[]
    # Rotate all cases into canonical orientation, preserving winding.
    mask=mids>=0;num=mask.sum(axis=1);result.append(f[num==0]);ids=np.where(num==3)[0]
    if len(ids):
        a,b,c=f[ids].T;x,y,z=mids[ids].T
        result.extend([np.column_stack(t) for t in [(a,x,z),(x,b,y),(z,y,c),(x,y,z)]])
    for k in range(3):
        ids=np.where((num==1)&mask[:,k])[0]
        if len(ids):
            a,b,c=f[ids][:,[k,(k+1)%3,(k+2)%3]].T;x=mids[ids,k]
            result.extend([np.column_stack(t) for t in [(a,x,c),(x,b,c)]])
        ids=np.where((num==2)&(~mask[:,(k+2)%3]))[0]
        if len(ids):
            a,b,c=f[ids][:,[k,(k+1)%3,(k+2)%3]].T;x,y=mids[ids][:,[k,(k+1)%3]].T
            result.extend([np.column_stack(t) for t in [(a,x,c),(x,y,c),(x,b,y)]])
    return nv,np.vstack(result),int(selected.sum())

def collapse_short(v,f,target,project):
    edges,inv,counts,order,starts,inc,neighbors=topology(f,len(v));length=np.linalg.norm(v[edges[:,0]]-v[edges[:,1]],axis=1);short=np.where((length<.8*target)&(counts==2))[0];short=short[np.argsort(length[short],kind='stable')];mid=project((v[edges[short,0]]+v[edges[short,1]])*.5);old_norm=normals(v,f);blocked=np.zeros(len(v),bool);parent=np.arange(len(v));nv=v.copy();removed=np.zeros(len(f),bool);n=0
    for ix,k in enumerate(short):
        a,b=edges[k]
        if blocked[a] or blocked[b]:continue
        around=order[starts[k]:starts[k+1]]//3;opp=set(f[around].ravel())-{a,b}
        # Link condition: only the two opposite vertices are common neighbors.
        if len(opp)!=2 or neighbors[a]&neighbors[b]!=opp:continue
        # Tetrahedron exception: collapsing would create duplicate triangles.
        if len(neighbors[a])==3 and len(neighbors[b])==3:continue
        changed=np.array(sorted((set(inc[a])|set(inc[b]))-set(around)),dtype=int)
        if not len(changed):continue
        t=v[f[changed]].copy();t[(f[changed]==a)|(f[changed]==b)]=mid[ix]
        new=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);old=old_norm[changed];d=np.einsum('ij,ij->i',new,old);scale=np.linalg.norm(new,axis=1)*np.linalg.norm(old,axis=1)
        if np.any(d<=.15*scale) or np.any(np.linalg.norm(new,axis=1)<1e-14):continue
        parent[b]=a;nv[a]=mid[ix];removed[around]=True;blocked[list(neighbors[a]|neighbors[b]|{a,b})]=True;n+=1
    nf=parent[f[~removed]];used,rev=np.unique(nf,return_inverse=True);return nv[used],rev.reshape(-1,3),n

def flip_edges(v,f,target):
    edges,inv,counts,order,starts,inc,neighbors=topology(f,len(v));val=np.array([len(x) for x in neighbors]);newf=f.copy();blocked=np.zeros(len(v),bool);old=normals(v,f);n=0
    for k,(a,b) in enumerate(edges):
        if counts[k]!=2 or blocked[a] or blocked[b]:continue
        t0,t1=order[starts[k]:starts[k+1]]//3
        tri=f[t0];j=int(np.flatnonzero(tri==a)[0]);
        if tri[(j+1)%3]!=b:a,b=b,a;j=int(np.flatnonzero(tri==a)[0])
        c=tri[(j+2)%3];d=next(x for x in f[t1] if x!=a and x!=b)
        if c==d or blocked[c] or blocked[d] or d in neighbors[c]:continue
        ids=[a,b,c,d];before=np.sum((val[ids]-6)**2);after=np.sum((val[ids]+[-1,-1,1,1]-6)**2)
        oldlen=np.linalg.norm(v[a]-v[b]);newlen=np.linalg.norm(v[c]-v[d]);
        if newlen>1.6*target or newlen<.55*target or after>before or (after==before and abs(newlen-target)>=abs(oldlen-target)*.95):continue
        cand=np.array([[c,d,b],[d,c,a]]);nn=normals(v,cand);ref=old[t0]+old[t1]
        if np.any(nn@ref<=.25*np.linalg.norm(nn,axis=1)*np.linalg.norm(ref)):continue
        newf[t0],newf[t1]=cand;blocked[ids]=True;n+=1
    return newf,n

def relax(v,f,project,amount=.45):
    e=np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0)
    sumv=np.zeros_like(v);np.add.at(sumv,e[:,0],v[e[:,1]]);np.add.at(sumv,e[:,1],v[e[:,0]]);val=np.bincount(e.ravel(),minlength=len(v));delta=sumv/np.maximum(val,1)[:,None]-v
    fn=normals(v,f);vn=np.zeros_like(v)
    for k in range(3):np.add.at(vn,f[:,k],fn)
    vn/=np.maximum(np.linalg.norm(vn,axis=1),1e-30)[:,None];delta-=np.einsum('ij,ij->i',delta,vn)[:,None]*vn
    for i in range(7):
        q=project(v+amount*(.5**i)*delta);nn=normals(q,f)
        if np.all(np.einsum('ij,ij->i',fn,nn)>.1*np.linalg.norm(fn,axis=1)*np.linalg.norm(nn,axis=1)) and np.all(np.linalg.norm(nn,axis=1)>1e-14):return q
    return v

def isotropic(m,to_vtk,from_vtk,mesh,iterations=4,max_faces=20000,min_faces=2500):
    project=projector(m,to_vtk);n_goal=max(min_faces,min(max_faces,len(m.faces)));target=float(np.sqrt(4*m.area/(np.sqrt(3)*n_goal)));base=m
    if len(m.faces)>max_faces:
        d=vtk.vtkDecimatePro();d.SetInputData(to_vtk(m));d.SetTargetReduction(1-max_faces/len(m.faces));d.PreserveTopologyOn();d.SplittingOff();d.BoundaryVertexDeletionOff();d.Update();q=from_vtk(d.GetOutput());
        if q.is_watertight and q.is_winding_consistent and q.euler_number==m.euler_number and intersection_report(q)['pair_count']==0:base=q
    v=np.array(base.vertices);f=np.array(base.faces);history=[]
    for i in range(iterations):
        # Commit each stage only if it preserves topology and embedding.
        record=dict(iteration=i+1,stages=[])
        def accept(a,b,stage,operations):
            q=mesh(a,b);inter=intersection_report(q)['pair_count'];valid=q.is_watertight and q.is_winding_consistent and q.euler_number==m.euler_number and inter==0
            record['stages'].append(dict(stage=stage,operations=operations,faces=len(b),intersection_pairs=inter,accepted=bool(valid)))
            return bool(valid)
        a,b,count=split_long(v,f,target)
        if accept(a,b,'split',count):v,f=a,b
        a,b,count=collapse_short(v,f,target,project)
        if accept(a,b,'collapse',count):v,f=a,b
        b,count=flip_edges(v,f,target)
        if accept(v,b,'flip',count):f=b
        a=relax(v,f,project)
        if accept(a,f,'relax',int(np.count_nonzero(np.any(a!=v,axis=1)))):v=a
        record['accepted']=any(st['accepted'] and st['operations'] for st in record['stages']);record['faces']=len(f);history.append(record)
    q=mesh(v,f);report=dict(method='split_long_collapse_short_flip_tangential_relax_project',target_edge=target,target_faces=n_goal,iterations_requested=iterations,predecimated_faces=len(base.faces),iterations=history,edge_cv_before=float(m.edges_unique_length.std()/m.edges_unique_length.mean()),edge_cv_after=float(q.edges_unique_length.std()/q.edges_unique_length.mean()))
    if not any(x['accepted'] for x in history):raise ValueError(f'no valid isotropic iteration: {history}')
    return q,report
