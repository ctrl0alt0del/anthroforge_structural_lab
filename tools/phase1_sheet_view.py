#!/usr/bin/env python3
"""Broadside view of actual remeshed-input Voronoi complexes, without pruning."""
import argparse,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection,LineCollection
from phase0 import load
from render import load_ma,surface
from phase1_extract import area_mass

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();fig,axs=plt.subplots(2,3,figsize=(12,8.5),facecolor='#f5f6f8');names=['scapula','pelvis'];titles=['Reference surface','Raw Voronoi complex','Interior pole candidates']
 for j,t in enumerate(titles):axs[0,j].set_title(t,color='#23354b',fontsize=13,fontweight='bold')
 for i,n in enumerate(names):
  d=a.run/'voronoi'/n;m=load(d/'input.obj');x=np.asarray(m.vertices);f=np.asarray(m.faces);_,w=area_mass(x,f);mean=np.average(x,axis=0,weights=w);y=x-mean;_,q=np.linalg.eigh((y*w[:,None]).T@y);c=q[:,[1,2,0]];c[:,0]*=1 if c[0,0]>=0 else -1;c[:,1]*=1 if c[2,1]>=0 else -1;c[:,2]=np.cross(c[:,0],c[:,1]);xx=x@c;center=(xx.max(axis=0)+xx.min(axis=0))/2;h=max(np.ptp(xx[:,:2],axis=0))*.60
  v,faces,free,iso,r=load_ma(d/'result.ma');z=v@c;pv,_,_,_,pr=load_ma(d/'poles.ma');pz=pv@c;norm=plt.Normalize(0,max(np.quantile(r,.95),1e-12));cmap=plt.get_cmap('viridis')
  for j,ax in enumerate(axs[i]):
   ax.set_facecolor('#f5f6f8');ax.set_xlim(center[0]-h,center[0]+h);ax.set_ylim(center[1]-h,center[1]+h);ax.set_aspect('equal');ax.set_xticks([]);ax.set_yticks([]);[s.set_visible(False) for s in ax.spines.values()];surface(ax,(x,f),c,'#8799ad',1 if j==0 else .08)
  ax=axs[i,1];t=z[faces];order=np.argsort(t[:,:,2].mean(axis=1));colors=cmap(norm(r[faces].mean(axis=1)));colors[:,3]=.75;ax.add_collection(PolyCollection(t[order,:,:2],facecolors=colors[order],edgecolors='none',linewidths=0,rasterized=True,zorder=3));ax.add_collection(LineCollection(z[free][:,:,:2],colors='#ce743a',linewidths=.5,zorder=4));ax.scatter(z[iso,0],z[iso,1],s=4,c='#be5c32',zorder=4);ax.text(.5,.015,f'{len(faces):,} triangles · unpruned',transform=ax.transAxes,ha='center',fontsize=10,color='#40536b');ax=axs[i,2];order=np.argsort(pz[:,2]);ax.scatter(pz[order,0],pz[order,1],s=2.6,c=pr[order],cmap=cmap,norm=norm,linewidths=0,alpha=.8);ax.text(.5,.015,f'{len(pv):,} points',transform=ax.transAxes,ha='center',fontsize=10,color='#40536b');axs[i,0].set_ylabel(n.capitalize(),fontsize=13,fontweight='bold',color='#23354b')
 fig.suptitle('Thin and mixed-dimensional bones / broadside comparison',x=.04,y=.99,ha='left',fontsize=17,fontweight='bold',color='#18243a');fig.text(.04,.02,'Actual computed complexes from Phase 0 isotropic remesh variants. Area-weighted principal-plane view; common camera and scale within each row. Colors encode radius relative to each bone.',fontsize=8.5,color='#40536b');fig.subplots_adjust(left=.07,right=.985,top=.90,bottom=.055,wspace=.035,hspace=.08);fig.savefig(a.out,dpi=160,facecolor=fig.get_facecolor());plt.close(fig)
if __name__=='__main__':main()
