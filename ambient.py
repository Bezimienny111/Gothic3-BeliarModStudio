"""Experimental terrain sky visibility for the in-memory XLMP preview."""
import numpy as np

from formats import check

RADIUS = 20000  # centimetres
NEAR = 50  # cm, second estimate skips intersections close to the surface
COSINE = (np.arange(256)+.5)/256


def hierarchy(triangles):
    """Split on the widest centroid axis. Pad to a complete tree by repeating faces."""
    count = len(triangles)
    size = 1 << (count-1).bit_length()
    centers = triangles.mean(1)
    ids = (np.arange(size)*count//size).reshape(1,-1)
    while ids.shape[1]>2:
        mid = ids.shape[1]//2
        xyz = centers[ids]
        axes = np.ptp(xyz,axis=1).argmax(1)
        values = xyz[np.arange(len(ids)),:,axes]
        ids = np.take_along_axis(ids,values.argpartition(mid,axis=1),axis=1).reshape(-1,mid)
    faces = triangles[ids.ravel()]
    lo,hi = faces.min(1),faces.max(1)
    levels = []
    while len(lo)>1:
        levels.append((lo,hi))
        lo = lo.reshape(-1,2,3).min(1)
        hi = hi.reshape(-1,2,3).max(1)
    return faces,levels[::-1]


def blocked(tree,positions,directions,compare=False,limit=RADIUS):
    """Keep distant hits even when the same ray first crosses a nearby face."""
    faces,levels = tree
    count,steps = directions.shape[:2]
    rays = directions.reshape(-1,3)
    inverse = 1/np.where(abs(rays)<1e-12,1e-12,rays)
    ray = np.arange(len(rays))
    face = np.zeros(len(ray),int)
    for lower,upper in levels:
        ray = ray.repeat(2)
        face = face.repeat(2)*2
        face[1::2] += 1
        entry,leave = 0,limit
        vertex = ray//steps
        for axis in range(3):
            start = positions[vertex,axis]
            slope = inverse[ray,axis]
            t1 = (lower[face,axis]-start)*slope
            t2 = (upper[face,axis]-start)*slope
            entry = np.maximum(entry,np.minimum(t1,t2))
            leave = np.minimum(leave,np.maximum(t1,t2))
        keep = entry<=leave
        face,ray = face[keep],ray[keep]

    # Two-sided Möller–Trumbore test on the surviving ray/triangle pairs.
    def dot(x,y):
        return np.einsum('ij,ij->i',x,y)
    a,b,c = faces[face].astype(float).transpose(1,0,2)
    origin = positions[ray//steps]-a
    vector = rays[ray]
    ab,ac = b-a,c-a
    p,q = np.cross(vector,ac),np.cross(origin,ab)
    det = dot(ab,p)
    f = np.divide(1,det,out=np.zeros_like(det),where=abs(det)>1e-9)
    u,v = dot(origin,p)*f,dot(vector,q)*f
    depth = dot(ac,q)*f
    hit = (u>=0)&(v>=0)&(u+v<=1)&(depth>0)&(depth<=limit)
    def mask(matches):
        result = np.zeros(len(rays),bool)
        result[ray[matches]] = True
        return result.reshape(count,steps)
    return (mask(hit),mask(hit & (depth>NEAR))) if compare else mask(hit)


def hemisphere(normals):
    # Fibonacci sampling with equal solid angle. Avoid an axis parallel to the normal.
    # Keep a nearly horizontal surface's pattern stable across small brush edits.
    basis = np.eye(3)[np.where(abs(normals[:,0])<.95,0,2)]
    u = np.cross(normals,basis)
    u /= np.linalg.norm(u,axis=1,keepdims=True)
    v = np.cross(normals,u)
    angle = np.pi*(3-np.sqrt(5))*(np.arange(len(COSINE))+.5)
    radius = np.sqrt(1-COSINE**2)
    return (COSINE[None,:,None]*normals[:,None,:]+
            (radius*np.sin(angle))[None,:,None]*u[:,None,:]+
            (radius*np.cos(angle))[None,:,None]*v[:,None,:])


def terrain_tree(lib,points,changed):
    lo,hi = points.min(0)-RADIUS,points.max(0)+RADIUS
    groups = []
    for lower,upper,name in lib.landscape_cells():
        if name not in changed and (lower<=hi).all() and (upper>=lo).all():
            groups.append(lib.cell(name))
    groups.extend(changed.values())
    nearby = [tri[((tri.max(1)>=lo)&(tri.min(1)<=hi)).all(1)] for tri in groups]
    check(any(map(len,nearby)),'XLMP · missing terrain for ambient preview.')
    return hierarchy(np.concatenate(nearby))


def unit_normals(normals):
    normal = normals.astype(float)
    length = np.linalg.norm(normal,axis=1,keepdims=True)
    check(np.isfinite(normal).all() and (length>1e-6).all(),'XLMP · invalid surface for ambient preview.')
    return normal/length


def alpha_from_hits(hits):
    # Empirical fit on GOG terrain. Cannot reproduce dark samples below 178.
    return np.rint(255-77.4*np.average(hits,weights=COSINE**.6,axis=-1)).astype(int)


def estimate(lib,points,normals,changed,compare=False):
    """Estimate alpha on unique surface samples, using edited faces in place of originals."""
    check(np.isfinite(points).all(),'XLMP · invalid surface for ambient preview.')
    tree = terrain_tree(lib,points,changed)
    unique,index = np.unique(np.column_stack((points,normals)),axis=0,return_inverse=True)
    xyz = unique[:,:3].astype(float)
    normal = unit_normals(unique[:,3:])
    alpha = np.empty((2 if compare else 1,len(unique)),int)
    for i in range(0,len(unique),24):
        axis = normal[i:i+24]
        hits = blocked(tree,xyz[i:i+24]+axis,hemisphere(axis),compare)
        alpha[:,i:i+24] = alpha_from_hits(hits)
    return alpha[:,index.ravel()] if compare else alpha[0,index.ravel()]


def transfer(stored,before,after):
    """Blend the two predicted changes using only the source alpha for calibration."""
    full,far = before
    # Empirical transition, four alpha steps either side of the source range.
    # Keep the same weights after editing so unchanged geometry gives zero delta.
    weight = np.clip((stored.astype(float)-full+4)/(far-full+8),0,1)
    delta,filtered = after-before
    correction = .75*(delta+weight*(filtered-delta))
    return np.clip(np.rint(stored+correction),0,255).astype(int)
