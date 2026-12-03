"""Validate the actual exported triangle coordinates of a workspace edit."""
import base64
import numpy as np
from inputs import crossed


def array(value,dtype):
    return np.frombuffer(base64.b64decode(value),dtype=dtype).reshape(-1,3)


def number(value,low,high):
    if type(value) not in (int,float) or not np.isfinite(value) or not low<=value<=high:
        raise ValueError("Edit control is outside its range.")
    return float(value)


def blend(geometry,target,weight):
    points = array(geometry["points"],"<f4").astype(float)
    return points+(array(target,"<f4")-points)*weight


def modify_ring(points,path,station,control):
    axes = np.asarray(path["axes"][station])
    delta = points-np.asarray(path["centres"][station])
    uv = delta@axes.T
    width = number(control["width"],60,150)/100
    height = number(control["height"],60,150)/100
    shift = number(control["offset"],-50,50)/100*np.ptp(uv[:,0])
    points += ((width-1)*uv[:,0]+shift)[:,None]*axes[0]+((height-1)*uv[:,1])[:,None]*axes[1]


def curve_parts(paths,weight,edits):
    if not isinstance(edits,dict) or len(edits)>1000:
        raise ValueError("Invalid station edit list.")
    for i,path in enumerate(paths):
        geometry = path["loft"]
        if not geometry:
            continue
        points = blend(geometry,geometry["edited"],weight).astype("<f4").astype(float)
        for ring,station in enumerate(path["order"]):
            key = f"{i}/{station}"
            if key in edits:
                modify_ring(points[32*ring:32*(ring+1)],path,station,edits[key])
        yield points,array(geometry["faces"],"<u4")


def pieces(result,controls):
    weight = (number(controls["size"],100,110)-100)/10
    if result["kind"]=="curve":
        return list(curve_parts(result["paths"],weight,controls["stations"]))
    geometry = result["geometry"]
    if result["kind"]=="compact":
        points = blend(geometry,result["edited"],weight)
    else:
        points = blend(geometry,result["bend"],number(controls["bend"],0,100)/100)
        points += (array(result["thick"],"<f4").astype(float)-array(geometry["points"],"<f4"))*weight
    return [(points,array(geometry["faces"],"<u4"))]


def check_displayed(result,controls):
    parts = pieces(result,controls)
    if not parts:
        raise ValueError("No coordinate mesh is available for this check.")
    points,faces,offset = [],[],0
    for coords,indices in parts:
        points.append(coords.astype("<f4"))
        faces.append(indices+offset)
        offset += len(coords)
    count = crossed(np.vstack(points),np.vstack(faces))
    return dict(crossings=count,triangles=sum(map(len,faces)))
