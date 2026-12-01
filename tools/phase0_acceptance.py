#!/usr/bin/env python3
"""Verify the complete benchmark, compute a thickness scale, and publish provisional gates."""
import argparse, json, sys
from pathlib import Path
import numpy as np
import vtk
from phase0 import load, to_vtk, write_json, mesh, transform
from inventory import ROOT, inventory_status, hash_file
EXPECTED={'femur':[1,0,1],'rib':[1,0,1],'scapula':[1,0,1],'pelvis':[1,2,1],'curved_tube':[1,0,1],'bent_plate':[1,0,1],'branch':[1,0,1],'ring':[1,2,1]}
VARIANTS={'baseline','isotropic_remesh','decimated','subdivided','rotated','rescaled','noise_low','noise_high','bump_small','bump_large','smoothed','damaged_open'}

def thickness(m, seed, n=4096):
    """Area-weighted inward face-normal first-hit distance; not true local feature size."""
    rng=np.random.default_rng(seed);inds=rng.choice(len(m.faces),n,p=m.area_faces/m.area);uv=rng.random((n,2));uv[uv.sum(axis=1)>1]=1-uv[uv.sum(axis=1)>1];t=m.triangles[inds];pts=t[:,0]+uv[:,0,None]*(t[:,1]-t[:,0])+uv[:,1,None]*(t[:,2]-t[:,0]);normals=m.face_normals[inds]
    loc=vtk.vtkStaticCellLocator();loc.SetDataSet(to_vtk(m));loc.BuildLocator();diag=float(np.linalg.norm(m.extents));eps=1e-8*diag
    values=[];t=vtk.reference(0.);x=[0.,0.,0.];pc=[0.,0.,0.];sid=vtk.reference(0);cid=vtk.reference(0);cell=vtk.vtkGenericCell()
    for p,normal,index in zip(pts,normals,inds):
        if loc.IntersectWithLine(p-normal*eps,p-normal*diag*1.01,1e-10*diag,t,x,pc,sid,cid,cell) and int(cid)!=index:
            dist=float(np.linalg.norm(np.asarray(x)-p))
            if dist>eps:values.append(dist)
    if not values:raise ValueError('no valid inward hits')
    return dict(samples=n,valid_hits=len(values),hit_fraction=len(values)/n,method='area_weighted_inward_face_normal_first_hit',p01=float(np.quantile(values,.01)),p10=float(np.quantile(values,.1)),median=float(np.median(values)),p90=float(np.quantile(values,.9)))

def check(a):
    root=a.dataset.resolve();manifest=json.loads((root/'manifest.json').read_text());records=manifest['records'];lookup={(r['specimen'],r['variant']):r for r in records};fail=[];notes=[];per={}
    inv=inventory_status(a.inventory)
    if inv['errors'] or inv['pending_kinds']:fail.append({'inventory':inv['errors'],'pending':inv['pending_kinds']})
    if len(records)!=96 or set(lookup)!={(n,v) for n in EXPECTED for v in VARIANTS}:fail.append({'error':'incomplete/duplicate benchmark matrix'})
    if manifest['failures']:fail.extend(manifest['failures'])
    for name,betti in EXPECTED.items():
        if (name,'baseline') not in lookup:continue
        r=lookup[name,'baseline'];base=load(root/r['path']);b=r['stats'];source=json.loads((root/'meshes'/name/'source.json').read_text());scale=source['source_diagonal'];th=thickness(base,manifest['seed']);source_units=source['units'];d=th['p10'];per[name]={'source_units':source_units,'source_diagonal':scale,'thickness_normalized':th,'thickness_source_units':{k:th[k]*scale for k in ('p01','p10','median','p90')},'phase1_provisional_targets':{'fine_surface_p95_normalized':min(.005,.25*d),'medium_surface_p95_normalized':min(.01,.5*d),'significant_topology':'same connected components and solid tunnels; compare surface Betti on valid closed reconstructions','shape_stability':'report matched structural paths/sheets across pose/scale, remesh and perturbation; numerical structure thresholds after algorithm baseline'}}
        if b['surface_betti']!=betti or not b['watertight'] or not b['winding_consistent'] or b['signed_volume']<=0 or th['hit_fraction']<.95:fail.append({'specimen':name,'error':'baseline validation failed'})
        for variant in sorted(VARIANTS):
            if (name,variant) not in lookup:continue
            q=lookup[name,variant];path=(root/q['path']).resolve();st=q['stats'];dist=q['distance_in_reference_normalized_coordinates'];issues=[]
            if root not in path.parents or hash_file(path)[0]!=q['sha256']:issues.append('hash/path mismatch')
            if not q['topology_test_passed'] or not q['embedding_test_passed']:issues.append('topology/embedding check failed')
            if variant!='damaged_open' and (not st['watertight'] or st['surface_betti']!=betti or st['signed_volume']<=0):issues.append('unexpected topology/winding')
            if variant=='damaged_open' and (st['boundary_edges']!=3 or st['watertight']):issues.append('damage test did not create one opening')
            if variant in ('baseline','rotated','rescaled','subdivided') and dist['sampled_hausdorff']>1e-9:issues.append('exact-equivalence distance too high')
            if variant=='isotropic_remesh':
                # Fixed input-quality limits, not Phase 1 model acceptance.
                if dist['p95']>.005:issues.append('remesh p95 exceeds 0.5% of diagonal')
                if st['edge_cv']>=b['edge_cv'] and b['edge_cv']>.2:issues.append('edge length variation did not improve')
                if dist['p95']>.25*d:notes.append({'specimen':name,'variant':variant,'warning':'p95 exceeds one quarter of inward-thickness p10; do not use for fine-detail claims'})
                per[name]['remesh']={'edge_cv_before':b['edge_cv'],'edge_cv_after':st['edge_cv'],'p95_normalized':dist['p95'],'p95_source_units':dist['p95']*scale}
            if variant=='decimated':
                if st['faces']>=b['faces'] or dist['p95']>.025:issues.append('invalid low-resolution stress variant')
                per[name]['decimation']={'actual_reduction':1-st['faces']/b['faces'],'p95_normalized':dist['p95']}
            if variant.startswith('bump') or variant.startswith('noise'):
                # Same vertex correspondence, so measure actual local displacement without relying on random surface samples.
                moved=load(path);shift=np.linalg.norm(np.asarray(moved.vertices)-np.asarray(base.vertices),axis=1);mx=float(shift.max())
                if mx<=0:issues.append('no geometric perturbation')
                per[name].setdefault('perturbations',{})[variant]={'max_displacement_normalized':mx,'moved_vertices':int(np.count_nonzero(shift>1e-13))}
            if issues:fail.append({'specimen':name,'variant':variant,'errors':issues})
        perturb=per[name].get('perturbations',{})
        if all(k in perturb for k in ('bump_small','bump_large')) and perturb['bump_large']['max_displacement_normalized']<=perturb['bump_small']['max_displacement_normalized']:fail.append({'specimen':name,'error':'large bump is not larger than small bump'})
    report={'schema_version':1,'dataset_manifest_sha256':hash_file(root/'manifest.json')[0],'status':'passed' if not fail else 'failed','records_checked':len(records),'failures':fail,'warnings':notes,'specimens':per,'limitations':['Thickness proxy is an inward face-normal ray distance, not a medial thickness field; highly concave regions may hit far surfaces.','Thresholds are provisional engineering targets, not anatomical ground truth.','Input quality checks use sampled distances and a floating-point intersection diagnostic, not certified exact predicates.','Small/large bumps are controlled geometric candidates; actual structural significance remains a Phase 2 hypothesis.']}
    write_json(a.out,report);print(json.dumps({'status':report['status'],'records_checked':len(records),'failures':fail,'warnings':notes,'thickness_p10_mm':{k:v['thickness_source_units']['p10'] for k,v in per.items() if v['source_units']=='mm'}},indent=2));return 0 if not fail else 1
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--dataset',type=Path,required=True);p.add_argument('--inventory',type=Path,default=ROOT);p.add_argument('--out',type=Path,required=True);sys.exit(check(p.parse_args()))
