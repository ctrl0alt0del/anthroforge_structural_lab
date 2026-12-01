#!/usr/bin/env python3
"""Render the actual anatomical baseline meshes in the four diagnostic views."""
import argparse,json
from pathlib import Path
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from render import VIEWS,surface,load_surface

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--dataset',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();m=json.loads((a.dataset/'manifest.json').read_text());rows={r['specimen']:r for r in m['records'] if r['kind']=='anatomical' and r['variant']=='baseline'};order=['rib','femur','scapula','pelvis'];fig,ax=plt.subplots(4,4,figsize=(10.5,10),facecolor='#f3f5f8');fig.suptitle('AnthroForge | Anatomical reference inventory',fontsize=18,fontweight='bold',x=.06,ha='left',y=.98,color='#18243a')
    for i,n in enumerate(order):
        r=rows[n];v,f=load_surface(a.dataset/r['path']);
        for j,(label,T) in enumerate(VIEWS):
            x=ax[i,j];x.set_facecolor('#f3f5f8');x.set_aspect('equal');x.set_xlim(-.56,.56);x.set_ylim(-.56,.56);x.set_xticks([]);x.set_yticks([])
            for spine in x.spines.values():spine.set_visible(False)
            surface(x,(v,f),T,'#8495a8')
            if i==0:x.set_title(label,fontsize=10,color='#40536b')
            if j==0:x.set_ylabel(f'{n.title()}\n{len(f):,} faces',fontsize=10,fontweight='bold',color='#40536b')
    fig.text(.06,.025,'BodyParts3D atlas · exact imported STL geometry, welded and normalized · independent bone scales',fontsize=9,color='#40536b');fig.subplots_adjust(left=.12,right=.99,top=.91,bottom=.06,wspace=.03,hspace=.06);a.out.parent.mkdir(parents=True,exist_ok=True);fig.savefig(a.out,dpi=150,facecolor=fig.get_facecolor());plt.close(fig)
if __name__=='__main__':main()
