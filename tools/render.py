#!/usr/bin/env python3
"""Headless mesh/MAT comparison report: four aligned orthographic views."""
import argparse
from pathlib import Path
import sys
import numpy as np
import trimesh
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection, LineCollection
from matplotlib.lines import Line2D
from matplotlib.patches import Patch


def load_surface(path):
    # Geometry only: preserve the source file and ignore materials.
    mesh = trimesh.load(path, force='mesh', process=False)
    if not isinstance(mesh, trimesh.Trimesh) or len(mesh.vertices) == 0 or len(mesh.faces) == 0:
        raise ValueError(f'expected a nonempty triangle mesh: {path}')
    verts, faces = np.asarray(mesh.vertices), np.asarray(mesh.faces)
    if not np.all(np.isfinite(verts)):
        raise ValueError(f'non-finite vertices in {path}')
    return verts, faces


def load_ma(path, base=0):
    with path.open(encoding='utf-8') as f:
        rows = [line.split() for line in f if line.strip()]
    if not rows or len(rows[0]) != 3:
        raise ValueError('invalid MA header')
    nv, ne, nf = map(int, rows[0])
    if min(nv, ne, nf) < 0 or len(rows) != 1 + nv + ne + nf:
        raise ValueError('MA header counts do not match contents')
    v, e, t = rows[1:1+nv], rows[1+nv:1+nv+ne], rows[1+nv+ne:]
    for records, tag, count in [(v, 'v', 5), (e, 'e', 3), (t, 'f', 4)]:
        if any(len(r) != count or r[0] != tag for r in records):
            raise ValueError(f'invalid MA {tag} record')
    data = np.array([r[1:] for r in v], dtype=float).reshape(-1, 4)
    edges = np.array([r[1:] for r in e], dtype=int).reshape(-1, 2) - base
    faces = np.array([r[1:] for r in t], dtype=int).reshape(-1, 3) - base
    if not np.all(np.isfinite(data)) or np.any(data[:,3] < 0):
        raise ValueError('invalid MA coordinate or radius')
    for indices in (edges, faces):
        if indices.size and (indices.min() < 0 or indices.max() >= nv or any(len(set(row)) != len(row) for row in indices)):
            raise ValueError('invalid MA indices; check --one-based')
    sheet_edges = {tuple(sorted((int(f[i]),int(f[(i+1)%3])))) for f in faces for i in range(3)}
    all_edges = {tuple(sorted(map(int, e))) for e in edges} | sheet_edges
    free = np.array(sorted(all_edges - sheet_edges), dtype=int).reshape(-1,2)
    incident = {v for e in all_edges for v in e}
    isolated = np.array([i for i in range(nv) if i not in incident], dtype=int)
    return data[:,:3], faces, free, isolated, data[:,3]


def camera(horizontal, vertical):
    h, v = np.asarray(horizontal, float), np.asarray(vertical, float)
    h /= np.linalg.norm(h)
    v -= h * np.dot(h, v)
    v /= np.linalg.norm(v)
    return np.stack([h, v, np.cross(h, v)], axis=1)


VIEWS = [('Front · XZ', camera([1,0,0],[0,0,1])),
         ('Side · YZ', camera([0,1,0],[0,0,1])),
         ('Top · XY', camera([1,0,0],[0,1,0])),
         ('Isometric', camera([1,-1,0],[1,1,2]))]


def surface(ax, mesh, transform, color, alpha=1):
    verts, faces = mesh
    xyz = verts @ transform
    tris = xyz[faces]
    order = np.argsort(tris[:,:,2].mean(axis=1), kind='stable')
    normal = np.cross(tris[:,1]-tris[:,0], tris[:,2]-tris[:,0])
    length = np.linalg.norm(normal, axis=1)
    normal /= np.maximum(length[:,None], 1e-15)
    light = np.array([-.4,.6,1.]); light /= np.linalg.norm(light)
    illumination = .65 + .35*np.abs(normal @ light)
    rgb = np.asarray(matplotlib.colors.to_rgb(color))[None,:] * illumination[:,None]
    rgba = np.column_stack([rgb, np.full(len(rgb), alpha)])
    # Back-to-front painter ordering. This is a diagnostic view, not a z-buffer renderer.
    poly = PolyCollection(tris[order,:,:2], facecolors=rgba[order], edgecolors='none', linewidths=0, rasterized=True)
    ax.add_collection(poly)


def medial(ax, model, transform):
    verts, faces, free, isolated, _ = model
    xyz = verts @ transform
    if len(faces):
        tris = xyz[faces]; order = np.argsort(tris[:,:,2].mean(axis=1), kind='stable')
        ax.add_collection(PolyCollection(tris[order,:,:2], facecolors='#65b8df', edgecolors='#245f91', linewidths=.35, alpha=.7, zorder=4))
    if len(free):
        ax.add_collection(LineCollection(xyz[free][:,:,:2], colors='#c65d26', linewidths=2.2, capstyle='round', zorder=5))
        points = np.unique(free)
        ax.scatter(*xyz[points,:2].T, s=7, c='#c65d26', zorder=6, linewidths=0)
    if len(isolated):
        ax.scatter(*xyz[isolated,:2].T, s=36, c='#458967', edgecolors='white', linewidths=.5, zorder=7)


def render(reference, mat, reconstruction, out, title):
    rows = [('Reference', 'reference')]
    if mat is not None: rows += [('Medial complex', 'medial'), ('Overlay', 'overlay')]
    if reconstruction is not None: rows += [('Reconstruction', 'reconstruction')]
    arrays = [reference[0]] + ([mat[0]] if mat is not None and len(mat[0]) else []) + ([reconstruction[0]] if reconstruction is not None else [])
    all_points = np.concatenate(arrays)
    center = (all_points.max(axis=0) + all_points.min(axis=0)) / 2
    # Common world scale across every panel, including all orientations.
    half = max(float(np.linalg.norm(all_points-center,axis=1).max()) * 1.08, 1e-6)
    fig, axes = plt.subplots(len(rows),4, figsize=(12, 2.55*len(rows)+.7), squeeze=False, facecolor='#f3f5f8')
    fig.suptitle(title, x=.04, y=.98, ha='left', fontsize=17, fontweight='bold', color='#18243a')
    for i,(label, kind) in enumerate(rows):
        for j,(name, transform) in enumerate(VIEWS):
            ax=axes[i,j]; ax.set_facecolor('#f3f5f8'); ax.set_aspect('equal'); ax.set_xticks([]); ax.set_yticks([])
            for spine in ax.spines.values(): spine.set_visible(False)
            if i == 0: ax.set_title(name, fontsize=10, color='#40536b', pad=2)
            if j == 0: ax.set_ylabel(label, rotation=90, fontsize=10, fontweight='bold', color='#40536b', labelpad=9)
            origin = center @ transform
            ax.set_xlim(origin[0]-half, origin[0]+half); ax.set_ylim(origin[1]-half, origin[1]+half)
            if kind == 'reference': surface(ax,reference,transform,'#8495a8')
            if kind == 'overlay': surface(ax,reference,transform,'#a4b1bf',.13)
            if kind in ('medial','overlay'): medial(ax,mat,transform)
            if kind == 'reconstruction': surface(ax,reconstruction,transform,'#6fa493')
    handles=[Patch(facecolor='#8495a8',label='Reference')]
    if mat is not None: handles += [Patch(facecolor='#65b8df',label='Medial sheets'),Line2D([0],[0],color='#c65d26',lw=2,label='Free curve edges'),Line2D([0],[0],marker='o',color='#458967',lw=0,label='Isolated vertices')]
    if reconstruction is not None: handles += [Patch(facecolor='#6fa493',label='Reconstruction')]
    fig.legend(handles=handles,loc='lower center',ncol=len(handles),frameon=False,fontsize=9)
    fig.subplots_adjust(left=.07,right=.985,top=.88 if len(rows)<3 else .91,bottom=.11 if len(rows)<3 else .08,wspace=.06,hspace=.12)
    out.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out,dpi=160,facecolor=fig.get_facecolor()); plt.close(fig)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference',type=Path,required=True,help='original surface mesh (OBJ/STL/PLY etc.)')
    parser.add_argument('--medial',type=Path,help='MAT .ma complex, not OBJ (OBJ loaders may drop free edges)')
    parser.add_argument('--reconstruction',type=Path,help='optional reconstructed surface mesh in same frame')
    parser.add_argument('--one-based',action='store_true',help='use 1-based MA indices instead of default 0-based')
    parser.add_argument('--out',type=Path,required=True,help='output PNG')
    parser.add_argument('--title',default='AnthroForge | Structural extraction')
    args=parser.parse_args()
    try:
        if args.out.suffix.lower() != '.png': raise ValueError('output must be a PNG')
        # Do not let the visualization tool overwrite any original or derived inputs.
        if args.out.exists(): raise ValueError(f'output already exists: {args.out}; choose a new filename')
        if any(args.out.resolve() == p.resolve() for p in [args.reference,args.medial,args.reconstruction] if p): raise ValueError('output cannot be an input')
        render(load_surface(args.reference),load_ma(args.medial,int(args.one_based)) if args.medial else None,load_surface(args.reconstruction) if args.reconstruction else None,args.out,args.title)
        print(args.out.resolve());return 0
    except (OSError,ValueError,TypeError) as exc:
        print(f'render: {exc}',file=sys.stderr);return 1

if __name__=='__main__': sys.exit(main())
