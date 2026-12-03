"""Independent two-way checks, including face interiors and original curve identity."""
import numpy as np
from common import closest, incidence, interpolate
from sheet_curves import directed_lines, match_curves


def probes(model,spacing):
    v,f,_,_,r = model
    tri = v[f]
    longest = np.linalg.norm(tri-np.roll(tri,1,axis=1),axis=2).max(axis=1)
    levels = np.maximum(1,np.ceil(longest/spacing).astype(int))
    for n in np.unique(levels):
        weights = np.array([(i,j,n-i-j) for i in range(n+1) for j in range(n+1-i)])/n
        ids = np.flatnonzero(levels==n)
        for batch in np.array_split(ids,max(1,int(np.ceil(len(weights)*len(ids)/60000)))):
            yield (weights @ tri[batch]).reshape(-1,3),(r[f[batch]] @ weights.T).ravel()


def directed_surface(model,other,spacing):
    pos,field,n = 0.,0.,0
    for pts,radius in probes(model,spacing):
        distance,values = interpolate(pts,other[0],other[1],other[-1])
        pos = max(pos,float(distance.max()))
        field = max(field,float(abs(radius-values).max()))
        n += len(pts)
    return pos,field,n


def curve_fields(model):
    edges,_,counts = incidence(model[1])
    return edges[counts==1],edges[counts>2]


def errors(original, result, diag):
    spacing = .0025*diag
    directions = [directed_surface(x,y,spacing) for x,y in ((original,result),(result,original))]
    rim,junction = [],[]
    for x,y in ((original,result),(result,original)):
        for col,a,b in zip((rim,junction),curve_fields(x),curve_fields(y)):
            col.append(directed_lines(x[0],a,y[0],b,spacing))
    matched = match_curves(original,result,spacing)
    return dict(sheet=max(d[0] for d in directions)/diag,radius=max(d[1] for d in directions)/diag,
                rim=max(rim)/diag,junction=max(junction)/diag,matched=None if matched is None else matched/diag,
                samples=sum(d[2] for d in directions))
