"""Disk charts with inherited mesh edges, explicit boundaries and duplicated seam IDs."""
import numpy as np
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import connected_components, dijkstra, laplacian
from scipy.sparse.linalg import eigsh, spsolve

from cgal_loft.guide import arclength, chains
from phase0 import mesh
from phase1_extract import area_mass, stiffness
from inputs import crossed, p95


def boundary(faces):
    directed = faces[:, [0,1,1,2,2,0]].reshape(-1,2)
    edges, counts = np.unique(np.sort(directed,axis=1), axis=0, return_counts=True)
    rim = edges[counts == 1]
    if counts.max() > 2 or not len(rim) or np.any(np.unique(rim, return_counts=True)[1] != 2):
        return None
    loops, _ = chains(rim)
    chi = len(np.unique(faces)) - len(edges) + len(faces)
    if len(loops) == 1 and chi == 1:
        return np.array(loops[0][:-1])
    return None


def face_graph(vertices, faces):
    a, b = mesh(vertices, faces).face_adjacency.T
    rows, cols = np.r_[a,b], np.r_[b,a]
    return coo_matrix((np.ones(len(rows)),(rows,cols)),shape=(len(faces),len(faces))).tocsr()


def disk_parts(vertices, faces, ids):
    graph = face_graph(vertices, faces[ids])
    n, part = connected_components(graph, directed=False)
    if n > 1:
        for i in range(n):
            yield from disk_parts(vertices, faces, ids[part == i])
    elif boundary(faces[ids]) is not None:
        yield ids
    else:
        dist = dijkstra(graph, indices=0, unweighted=True)
        ends = dijkstra(graph, indices=int(dist.argmax()), unweighted=True)
        other = dijkstra(graph, indices=int(ends.argmax()), unweighted=True)
        for mask in (ends <= other, ends > other):
            yield from disk_parts(vertices, faces, ids[mask])


def rim_map(vertices, rim):
    arc = arclength(vertices[np.r_[rim, rim[0]]])
    angle = arc[:-1] * (2*np.pi/arc[-1])
    return np.column_stack((np.cos(angle), np.sin(angle)))


def dirichlet(matrix, vertices, rim):
    interior = np.setdiff1d(np.arange(len(vertices)), rim)
    uv = np.zeros((len(vertices),2))
    uv[rim] = rim_map(vertices, rim)
    if len(interior):
        uv[interior] = spsolve(matrix[interior][:,interior], -(matrix[interior][:,rim] @ uv[rim]))
    return uv


def spectral(matrix, mass):
    if len(mass) < 4:
        raise ValueError("Fewer than four vertices for two nonconstant modes")
    diagonal = diags(mass)
    _, vectors = eigsh(matrix,k=3,M=diagonal,sigma=-1e-8,which="LM",v0=np.linspace(1.,2.,len(mass)))
    return vectors[:,1:3]


def parameterize(vertices, faces, method):
    rim = boundary(faces)
    if method == "uniform":
        edge = mesh(vertices,faces).edges_unique
        a, b = edge.T
        graph = coo_matrix((np.ones(2*len(edge)),(np.r_[a,b],np.r_[b,a])),shape=(len(vertices),)*2)
        return dirichlet(laplacian(graph).tocsc(), vertices, rim)
    matrix = stiffness(vertices,faces)
    if method == "harmonic":
        return dirichlet(matrix,vertices,rim)
    _, mass = area_mass(vertices,faces)
    return spectral(matrix, mass)


def quality(vertices, faces, uv):
    xy = uv[faces]
    a, b = xy[:,1]-xy[:,0], xy[:,2]-xy[:,0]
    signed = a[:,0]*b[:,1] - a[:,1]*b[:,0]
    scale = max(float(np.linalg.norm(np.ptp(uv,axis=0))),1e-15)
    signed *= np.sign(signed.sum()) or 1
    area = mesh(vertices,faces).area_faces
    ratio = np.abs(signed)/area
    normal = np.average(ratio,weights=area)
    plane = np.column_stack((uv,np.zeros(len(uv))))
    return dict(flips=int(np.sum(signed < -1e-12*scale**2)), collapsed=int(np.sum(abs(signed)<=1e-12*scale**2)),
                overlaps=crossed(plane,faces), area_distortion_p95=p95(np.abs(np.log(np.maximum(ratio/normal,1e-30)))))


def aligned_error(first, second):
    a, b = first-first.mean(axis=0), second-second.mean(axis=0)
    a, b = a/np.linalg.norm(a), b/np.linalg.norm(b)
    u, _, v = np.linalg.svd(b.T @ a)
    return float(np.linalg.norm(b @ (u@v)-a))
