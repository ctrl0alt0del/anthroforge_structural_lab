"""Topology-checked contraction with one-sided footprint preservation in the construction view."""
import numpy as np
import shapely as geo
from contractions import Gueziec, Vivodtzev, checked_reduction
from enclosing import footprint


class EnclosingCollapse(Gueziec):
    def __init__(self,model,tol,locked,axes):
        super().__init__(model,tol,locked)
        self.xy = (self.points@axes)[:,:2]
        self.slack = footprint(self.xy,model[1],0.).area*1e-12/len(self.points)
        self.original = np.sort(model[1],axis=1)
        self.projections = geo.polygons(self.xy[self.original])
        self.tree = geo.STRtree(self.projections)

    def supported_elsewhere(self,loss,u):
        if loss.area<=self.slack:
            return True
        nearby = self.tree.query(loss,predicate="intersects")
        kept = [i for i in nearby if self.unchanged(self.original[i],u)]
        return bool(kept) and loss.difference(geo.union_all(self.projections[kept])).area<=self.slack

    def unchanged(self,face,removed):
        a,b,c = face
        return removed not in face and (b,c) in self.links[a]

    def permitted(self,u,v):
        surviving = [edge for edge in self.links[u]|self.links[v] if u not in edge and v not in edge]
        supported = {p for edge in surviving for p in edge}
        if (self.neighbors[u]|self.neighbors[v])-{u,v} != supported or not surviving:
            return False
        old = np.asarray([(u,a,b) for a,b in self.links[u]])
        new = np.asarray([(v,a,b) for a,b in surviving])
        before = footprint(self.xy,old,0.)
        after = footprint(self.xy,new,0.)
        return self.supported_elsewhere(before.difference(after),u)


class QuadricEnclosure(EnclosingCollapse):
    def cost(self,u,v):
        shape = Vivodtzev.cost(self,u,v)
        scalar = self.bounds(u,v)[1]
        move = np.linalg.norm(self.points[u]-self.points[v],axis=-1)
        return np.maximum(np.maximum(shape,scalar),move/6)

    def merge(self,u,v):
        super().merge(u,v)
        self.q[v] += self.q[u]


def enclosing_collapse(model,axes,tolerance,path,quadric):
    policy = QuadricEnclosure if quadric else EnclosingCollapse
    def factory(source,tol,locks):
        return policy(source,tol,locks,axes)
    return checked_reduction(factory,model,tolerance,path)
