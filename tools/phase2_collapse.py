"""Directed edge contractions with a full simplicial link test in dimensions 0–2."""
import numpy as np

from phase1_extract import write_ma


class Complex:
    def __init__(self, model):
        self.points, faces, free, _, self.radii = model
        self.live = set(range(len(self.points)))
        self.neighbors = [set() for _ in self.points]
        self.links = [set() for _ in self.points]
        self.moves = []
        for f in faces:
            self.face(tuple(map(int,f)), True)
        for a,b in free:
            self.edge(int(a),int(b))

    def edge(self, a, b):
        self.neighbors[a].add(b)
        self.neighbors[b].add(a)

    def face(self, triangle, add):
        for a,b,c in (triangle,triangle[1:]+triangle[:1],triangle[2:]+triangle[:2]):
            pair = tuple(sorted((b,c)))
            if add:
                self.links[a].add(pair)
                self.edge(a,b)
            else:
                self.links[a].remove(pair)

    def link_ok(self, u, v):
        opposite = {b if a==v else a for a,b in self.links[u] if v in (a,b)}
        return self.neighbors[u] & self.neighbors[v] == opposite and self.links[u].isdisjoint(self.links[v])

    def embedding_ok(self, u, v):
        for a,b in self.links[u]:
            if v in (a,b):
                continue
            edge = self.points[b]-self.points[a]
            old = np.cross(edge,self.points[u]-self.points[a])
            new = np.cross(edge,self.points[v]-self.points[a])
            if np.dot(old,new) <= 1e-12*np.dot(old,old):
                return False
        return True

    def contract(self, u, v):
        for a,b in tuple(self.links[u]):
            self.face((u,a,b),False)
            if v not in (a,b):
                self.face((v,a,b),True)
        for a in tuple(self.neighbors[u]):
            self.neighbors[a].remove(u)
            if a != v:
                self.edge(v,a)
        self.neighbors[u].clear()
        self.live.remove(u)
        self.moves.append((u,v))

    def candidates(self, score):
        edges = [(a,b) for a in self.live for b in self.neighbors[a] if a<b]
        directed = [(a,b) if (score[a],-a)<(score[b],-b) else (b,a) for a,b in edges]
        return sorted(directed,key=lambda e:(score[e[0]],np.linalg.norm(self.points[e[0]]-self.points[e[1]]),e))

    def reduce(self, score, target):
        while len(self.live)>target:
            before = len(self.live)
            for u,v in self.candidates(score):
                if v in self.neighbors[u] and self.link_ok(u,v) and self.embedding_ok(u,v):
                    self.contract(u,v)
                    if len(self.live)==target:
                        return
            if before==len(self.live):
                return

    def save(self, path):
        ids = sorted(self.live)
        index = {v:i for i,v in enumerate(ids)}
        edges = [(index[u],index[v]) for u in ids for v in sorted(self.neighbors[u]) if u<v]
        faces = [(index[u],index[v],index[w]) for u in ids for v,w in sorted(self.links[u]) if u<v<w]
        write_ma(path,self.points[ids],self.radii[ids],edges,faces)
