"""Paper-guided non-manifold link tests and a conservative local tolerance-volume variant."""
from collections import Counter, defaultdict
import numpy as np
from common import incidence, mesh, intersection_report
from phase2_collapse import Complex
from render import load_ma


def planes(xyz, faces):
    tri = xyz[faces]
    normals = np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    normals /= np.linalg.norm(normals,axis=1)[:,None]
    return np.column_stack((normals,-np.einsum("ij,ij->i",normals,tri[:,0])))


def quadrics(xyz, faces):
    p = planes(xyz,faces)
    q = np.zeros((len(xyz),4,4))
    for ids in faces.T:
        np.add.at(q,ids,p[:,:,None]*p[:,None,:])
    return q


def singular_neighbors(state, vertex):
    valence = Counter(k for edge in state.links[vertex] for k in edge)
    return {k:n for k,n in valence.items() if n!=2}


def augmented_link(state, u, shell):
    vertices = state.neighbors[u] | ({-1} if shell else set())
    edges = state.links[u] | {(-1,k) for k in shell}
    return vertices,edges


def connected_link(graph, omit=None):
    todo = set(graph)-{omit}
    if not todo:
        return False
    stack = [todo.pop()]
    while stack:
        visit = graph[stack.pop()] & todo
        stack.extend(visit)
        todo.difference_update(visit)
    return not todo


def regular_star(state,u,poles):
    graph = defaultdict(set)
    for a,b in state.links[u]:
        graph[a].add(b)
        graph[b].add(a)
    if graph.keys()!=state.neighbors[u] or not connected_link(graph):
        return False
    return all(connected_link(graph,p) for p in poles)


def strata_ok(state, u, v):
    a,b = singular_neighbors(state,u),singular_neighbors(state,v)
    if a and (len(a)!=2 or len(set(a.values()))!=1 or v not in a):
        return False
    if a.keys() & b.keys() or not regular_star(state,u,a):
        return False
    ua,ea = augmented_link(state,u,a)
    ub,eb = augmented_link(state,v,b)
    opposite = {n for edge in state.links[u] if v in edge for n in edge if n!=v}
    return ua & ub == opposite | ({-1} if v in a else set()) and ea.isdisjoint(eb)


class Policy(Complex):
    def __init__(self, model, tol, locked):
        super().__init__(model)
        self.tol = tol
        self.locked = locked
        self.position = np.zeros(len(model[0]))
        self.scalar = np.zeros_like(self.position)
        self.ids = np.column_stack((model[0],np.ones(len(model[0]))))
        self.q = quadrics(*model[:2])

    def options(self):
        edges = np.array([(a,b) for a in sorted(self.live) for b in sorted(self.neighbors[a])],int)
        u,v = edges.T
        cost = self.cost(u,v)
        order = np.lexsort((v,u,cost))
        return edges[order[cost[order]<=self.tol]]

    def reduce_to_tolerance(self):
        while True:
            old = len(self.live)
            for u,v in self.options():
                if u in self.locked or v in self.locked or v not in self.neighbors[u] or self.cost(u,v)>self.tol:
                    continue
                if self.link_ok(u,v) and self.permitted(u,v) and self.embedding_ok(u,v):
                    self.merge(u,v)
                    self.contract(u,v)
            if len(self.live)==old:
                return


class Vivodtzev(Policy):
    permitted = strata_ok

    def cost(self,u,v):
        point = self.ids[v]
        error = np.einsum("...i,...ij,...j->...",point,self.q[u]+self.q[v],point)
        return np.sqrt(np.maximum(0,error)) + 1e-8*np.linalg.norm(self.points[u]-self.points[v],axis=-1)

    def merge(self,u,v):
        self.q[v] += self.q[u]


class Gueziec(Policy):
    def bounds(self,u,v):
        travel = np.linalg.norm(self.points[u]-self.points[v],axis=-1)
        return (np.maximum(self.position[v],self.position[u]+travel),
                np.maximum(self.scalar[v],self.scalar[u]+abs(self.radii[u]-self.radii[v])))

    def cost(self,u,v):
        return np.maximum(*self.bounds(u,v))

    def permitted(self,u,v):
        return True

    def merge(self,u,v):
        self.position[v],self.scalar[v] = self.bounds(u,v)


class Combined(Gueziec):
    permitted = strata_ok


def reduce_guarded(model,method,tol,path):
    factory = {"Vivodtzev":Vivodtzev,"Gueziec":Gueziec,"Combined":Combined}[method]
    return checked_reduction(factory,model,tol,path)


def checked_reduction(factory,model,tol,path):
    locks = set()
    attempts = 0
    while True:
        state = factory(model,tol,locks)
        state.reduce_to_tolerance()
        state.save(path)
        points,faces,*_ = load_ma(path)
        report = intersection_report(mesh(points,faces))
        attempts += 1
        if not report["pair_count"]:
            return dict(attempts=attempts,locked=len(locks))
        offenders = np.unique(faces[np.asarray(report["examples"]).ravel()])
        marked = set(np.array(sorted(state.live))[offenders])
        locks.update(expand_locks(marked,state.moves,locks))


def expand_locks(marked,moves,prior):
    for removed,survivor in reversed(moves):
        if survivor in marked:
            marked.add(removed)
    if not marked-prior:
        raise ValueError("Collision replay could not isolate new vertices.")
    return marked-prior
