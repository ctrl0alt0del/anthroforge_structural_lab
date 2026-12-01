#!/usr/bin/env python3
"""Measure opposing-surface collapse and compare raw extraction outputs visually.
Uses original material coordinates (triangle barycentrics); not a certified medial thickness measure.
"""
import argparse,json,math,csv
from pathlib import Path
import numpy as np
import vtk
from scipy.spatial import cKDTree
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection,PolyCollection
from phase0 import load,to_vtk,write_json,mesh
from render import surface,load_ma,VIEWS
from phase1_extract import signed_distance

BONES=['rib','femur','scapula','pelvis'];CONTROLS=['curved_tube','bent_plate','branch','ring']

def opposing_pairs(m,n=4096):
 rng=np.random.default_rng(20261201);f=np.asarray(m.faces);x=np.asarray(m.vertices);inds=rng.choice(len(f),n,p=m.area_faces/m.area);uv=rng.random((n,2));mask=uv.sum(axis=1)>1;uv[mask]=1-uv[mask];bary=np.c_[1-uv.sum(axis=1),uv];t=x[f[inds]];pts=np.einsum('ij,ijk->ik',bary,t);normals=m.face_normals[inds];diag=np.linalg.norm(m.extents);eps=diag*1e-8;loc=vtk.vtkStaticCellLocator();loc.SetDataSet(to_vtk(m));loc.BuildLocator();tt=vtk.reference(0.);hit=[0.,0.,0.];pc=[0.,0.,0.];sid=vtk.reference(0);cid=vtk.reference(0);cell=vtk.vtkGenericCell();out=[]
 for i,(p,normal,index) in enumerate(zip(pts,normals,inds)):
  if loc.IntersectWithLine(p-normal*eps,p-normal*diag*1.01,diag*1e-10,tt,hit,pc,sid,cid,cell) and int(cid)!=index:
   k=int(cid);dist=np.linalg.norm(np.asarray(hit)-p)
   if dist>eps and np.dot(normal,m.face_normals[k])<=-.7:
    q=np.array([1-pc[0]-pc[1],pc[0],pc[1]]);err=np.linalg.norm(q@x[f[k]]-hit)
    if err<diag*1e-7:out.append((int(index),bary[i],k,q,dist))
 if not out:raise ValueError('no opposing pairs')
 a=np.array([i[0] for i in out]);b=np.array([i[2] for i in out]);wa=np.array([i[1] for i in out]);wb=np.array([i[3] for i in out]);dist=np.array([i[4] for i in out]);return a,b,wa,wb,dist

def analyze_contraction(run):
 m=load(run/'input.obj');x=np.asarray(m.vertices);f=np.asarray(m.faces);a,b,wa,wb,dist=opposing_pairs(m);thin=dist<=np.quantile(dist,.25);stage=json.loads((run/'stages.json').read_text());hist=[];query=signed_distance(m)
 for r in stage['history']:
  y=np.load(run/'stages'/f'{r["step"]:02d}.npy');p=np.einsum('ij,ijk->ik',wa,y[f[a]]);q=np.einsum('ij,ijk->ik',wb,y[f[b]]);ratio=np.linalg.norm(p-q,axis=1)/dist;mid=(p+q)/2;outside=query(mid[thin])>1e-9
  hist.append({**r,'opposing_chord_ratio_p50':float(np.median(ratio)),'thin_chord_ratio_p50':float(np.median(ratio[thin])),'thin_chord_ratio_p90':float(np.quantile(ratio[thin],.9)),'thin_midpoint_outside_fraction':float(outside.mean())})
 candidates=[r for r in hist if r['thin_chord_ratio_p50']<=.2 and r['extent_ratio']>=.8 and r['thin_midpoint_outside_fraction']<=.05];eligible=[r for r in hist if r['extent_ratio']>=.8];best=min(eligible,key=lambda r:r['thin_chord_ratio_p50']);selected=candidates[0] if candidates else best
 return {'method':'area-weighted inward first hits, face-normal dot <= -0.7, thinnest quartile of valid chords; material barycentrics traced through cMCF','valid_pairs':len(a),'thin_pairs':int(thin.sum()),'candidate_gate':'thin chord median <= 0.20, extent >= 0.80, thin midpoint outside <= 0.05; provisional screening, not validated anatomy','candidate_found':bool(candidates),'display_stage':selected,'history':hist}

def plot_overview(root,analysis,path):
 names=BONES;fig,axs=plt.subplots(4,5,figsize=(15,11.5),facecolor='#f5f6f8');cols=['Reference surface','Best retained extent\ncMCF stage','Curve graph\nselected contraction','Raw Voronoi\ninterior vertices','Interior pole candidates'];c=VIEWS[3][1]
 for j,title in enumerate(cols):axs[0,j].set_title(title,fontsize=12,fontweight='semibold',color='#23354b',pad=10)
 for i,name in enumerate(names):
  cp=root/'cmcf'/name;vp=root/'voronoi'/name;m=load(cp/'input.obj');x=np.asarray(m.vertices);f=np.asarray(m.faces);diag=float(np.linalg.norm(m.extents));o=x@c;center=(o.max(axis=0)+o.min(axis=0))/2;h=max(np.ptp(o[:,:2],axis=0))*.58
  for j,ax in enumerate(axs[i]):
   ax.set_facecolor('#f5f6f8');ax.set_xlim(center[0]-h,center[0]+h);ax.set_ylim(center[1]-h,center[1]+h);ax.set_aspect('equal');ax.set_xticks([]);ax.set_yticks([]);[s.set_visible(False) for s in ax.spines.values()]
   surface(ax,(x,f),c,'#8799ad',1 if j==0 else .075)
   if j==1:
    r=analysis[name]['display_stage'];y=np.load(cp/'stages'/f'{r["step"]:02d}.npy');surface(ax,(y,f),c,'#559ac7',.90);ax.text(.5,.01,f'Step {r["step"]}  |  {r["extent_ratio"]:.0%} extent',transform=ax.transAxes,ha='center',fontsize=9,color='#40536b')
   if j==2:
    v,_,e,_,_=load_ma(cp/'result.ma');z=v@c;ax.add_collection(LineCollection(z[e][:,:,:2],colors='#be5c32',linewidths=1.8,zorder=4));ax.scatter(*z[:,:2].T,s=7,c='#be5c32',zorder=5);meta=json.loads((cp/'metrics.json').read_text());ax.text(.5,.01,f'{len(v)} nodes  |  {meta["selected_stage"]["extent_ratio"]:.0%} extent',transform=ax.transAxes,ha='center',fontsize=9,color='#40536b')
   if j in (3,4):
    if not (vp/'result.ma').exists():continue
    v,_,_,_,r=load_ma(vp/('result.ma' if j==3 else 'poles.ma'));z=v@c;keep=np.random.default_rng(12).choice(len(v),min(len(v),22000),replace=False);order=keep[np.argsort(z[keep,2])];ax.scatter(z[order,0],z[order,1],c=r[order]/diag,s=1.25 if j==3 else 2.4,cmap='viridis',vmin=0,vmax=np.quantile(r,.95)/diag,alpha=.74,linewidths=0);ax.text(.5,.01,f'{len(v):,} points',transform=ax.transAxes,ha='center',fontsize=9,color='#40536b')
  axs[i,0].set_ylabel(name.capitalize(),fontsize=13,fontweight='bold',color='#23354b',labelpad=8)
 fig.suptitle('AnthroForge · Phase 1 / CPU extraction baselines',x=.045,y=.995,ha='left',fontsize=19,fontweight='bold',color='#18243a');fig.text(.045,.015,'Actual computed geometry · Common orthographic camera and scale within each row · Point color indicates local radius, relative within each panel. Raw clouds display up to 22,000 points.',fontsize=9,color='#40536b');fig.subplots_adjust(left=.06,right=.985,top=.91,bottom=.05,wspace=.05,hspace=.16);fig.savefig(path,dpi=170,facecolor=fig.get_facecolor());plt.close(fig)

def plot_contraction(root,analysis,path):
 names=['scapula','pelvis','bent_plate','rib'];fig,ax=plt.subplots(2,2,figsize=(10,7),facecolor='#f5f6f8');
 for a,name in zip(ax.ravel(),names):
  h=analysis[name]['history'];s=[r['step'] for r in h];a.plot(s,[r['extent_ratio'] for r in h],color='#526a88',label='Extent retained',lw=2);a.plot(s,[r['thin_chord_ratio_p50'] for r in h],color='#218ba1',label='Thin chord median',lw=2);a.plot(s,[r['area_ratio'] for r in h],color='#d07f44',label='Surface area',lw=2);a.axhline(.8,ls='--',color='#526a88',alpha=.5);a.axhline(.2,ls='--',color='#218ba1',alpha=.5);a.axvline(analysis[name]['display_stage']['step'],ls=':',color='#666');a.set_title(name.replace('_',' ').title(),loc='left',fontweight='bold');a.set_ylim(-.02,1.08);a.set_xlabel('Contraction step');a.grid(alpha=.18);a.spines[['top','right']].set_visible(False);a.set_facecolor('#f5f6f8')
 handles,labels=ax[0,0].get_legend_handles_labels();fig.legend(handles,labels,loc='lower center',ncol=3,frameon=False);fig.suptitle('Does thickness collapse before structural extent?',x=.06,ha='left',fontsize=16,fontweight='bold');fig.tight_layout(rect=[0,.06,1,.94]);fig.savefig(path,dpi=170,facecolor=fig.get_facecolor());plt.close(fig)

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False);result={name:analyze_contraction(a.run/'cmcf'/name) for name in BONES+CONTROLS};write_json(a.out/'opposing_chords.json',result);plot_overview(a.run,result,a.out/'overview.png');plot_contraction(a.run,result,a.out/'contraction_curves.png');
 for name,r in result.items():print(name,'gate',r['candidate_found'],'best',r['display_stage'])
if __name__=='__main__':main()
