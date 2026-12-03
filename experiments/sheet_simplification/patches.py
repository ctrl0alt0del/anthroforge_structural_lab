"""Cut the sheet into manifold face components across non-two-face edges."""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from common import incidence, orient_faces


def manifold_patches(faces):
    _, inverse, counts = incidence(faces)
    ids = inverse.ravel()
    hits = np.flatnonzero(counts[ids] == 2)
    sides = hits[np.argsort(ids[hits], kind="stable")].reshape(-1, 2) // 3
    graph = coo_matrix((np.ones(len(sides)), sides.T), shape=(len(faces),) * 2)
    n, label = connected_components(graph, directed=False)
    return sorted((np.flatnonzero(label == i) for i in range(n)), key=lambda x: -len(x))


def local_patch(xyz, faces, protected):
    from trimesh.graph import connected_component_labels
    edges, index, counts = incidence(faces)
    eligible = np.array([n==2 and tuple(edge) not in protected for edge,n in zip(edges,counts)])
    pairs = paired_corners(faces, index, eligible)
    graph = np.vstack((pairs, np.repeat(np.arange(faces.size)[:, None], 2, axis=1)))
    groups = connected_component_labels(graph)
    _, first, remap = np.unique(groups, return_index=True, return_inverse=True)
    original = faces.ravel()[first]
    return original, orient_faces(xyz[original], remap.reshape(-1, 3))


def paired_corners(faces, index, eligible):
    ids = np.flatnonzero(eligible[index.ravel()])
    a, b = ids[np.argsort(index.ravel()[ids], kind="stable")].reshape(-1, 2).T
    a1, b1 = a // 3 * 3 + (a + 1) % 3, b // 3 * 3 + (b + 1) % 3
    same = faces.ravel()[a] == faces.ravel()[b]
    return np.vstack((np.column_stack((a, np.where(same,b,b1))), np.column_stack((a1,np.where(same,b1,b)))))


def has_interior_edge(faces):
    edges, _, counts = incidence(faces)
    border = np.unique(edges[counts != 2])
    return bool((~np.isin(edges, border).any(axis=1)).any())
