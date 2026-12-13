"""Dr. Harlan Reeves, Stage 3. Run via build_human_blender.py -- --preset harlan_reeves.

Pattern pieces, fixtures and FK use metres in Godot space (+X right, +Y up,
-Z forward). Only MPFB extraction, Blender mesh creation and bakes use Z-up.
"""
import json
import math
from collections import defaultdict
from itertools import product
from pathlib import Path
import struct
import zipfile

import bpy
import bmesh
import numpy as np
from mathutils import Vector
import build_human_blender as P

DATA = Path(P.MPFB_DATA)
PBR = Path(P.TMP_CACHE).parent / "wp_pbr_cache"
TOYS = Path(P.REPO_ROOT).parent / "Blender Toys"
HEIGHT, EYE = 1.810, 1.695
# Godot positions the prop in the hand frame, then replaces its world basis.
# Calibrated with skinned palm and finger cross sections against the 42 mm band.
MUG_LOCAL = np.array([-.042, -.056, -.024])
HOLD_ROTATION = np.array([.1487533743, -.1945218988, .2307383487, .9416971270])
CUP_FROM_WRIST = np.array([.082, -.042, -.090])
GRIP_OFFSET = P.quat_rotate_vec(P.quat_conj(HOLD_ROTATION), CUP_FROM_WRIST) - MUG_LOCAL
HARLAN_MACRO_DETAILS = {
    "gender": 1.0, "age": .78, "muscle": .62, "weight": .56, "proportions": .55,
    "height": .68, "cupsize": .5, "firmness": .5,
    "race": {"caucasian": 1., "asian": 0., "african": 0.},
}
DETAILS = {
    "head/head-age-incr": .22, "head/head-rectangular": .18,
    "chin/chin-width-incr": .16, "chin/chin-prominent-incr": .12,
    "chin/chin-cleft-incr": .08, "mouth/mouth-laugh-lines-in": .32,
    "mouth/mouth-angles-up": .11, "nose/nose-point-width-incr": .10,
    "torso/measure-shoulder-dist-incr": .14,
}
for side in "lr":
    DETAILS.update({f"cheek/{side}-cheek-bones-incr": .20,
                    f"eyes/{side}-eye-height1-decr": .10, f"eyes/{side}-eye-bag-incr": .12})


def cached_human(base):
    """Reconstruct the same macro stack with MPFB's interpolation and 1% cutoff."""
    config = json.loads((DATA / "targets/macrodetails/macro.json").read_text())["macrotargets"]

    def components(key):
        for part in config[key]["parts"]:
            lo, hi = part["lowest"], part["highest"]
            v = HARLAN_MACRO_DETAILS[key]
            if lo < v < hi:
                t = (v - lo) / (hi - lo)
                for end, weight in (("low", 1-t), ("high", t)):
                    if part[end]:
                        yield part[end], round(weight, 4)

    out = base.copy()
    for prefix, keys in (("caucasian-", "gender age"), ("universal-", "gender age muscle weight"),
                         ("height/", "gender age muscle weight height"),
                         ("proportions/", "gender age muscle weight proportions")):
        for terms in product(*(components(k) for k in keys.split())):
            w = math.prod(t[1] for t in terms)
            if w > .01:
                name = prefix + "-".join(t[0] for t in terms)
                P.apply_target(out, P.load_target_gz(f"macrodetails/{name}.target.gz"), w)
    for name, w in DETAILS.items():
        P.apply_target(out, P.load_target_gz(name + ".target.gz"), w)
    return out


def anatomy(base):
    # Keep helper indices for joint cubes and mhclo. Never evaluate the Mask modifier.
    before = set(bpy.data.objects)
    try:
        import addon_utils
        ext = "bl_ext.blender_org.mpfb"
        if not addon_utils.check(ext)[1]:
            addon_utils.enable(ext, default_set=False)
        from bl_ext.blender_org.mpfb.services.humanservice import HumanService
        from bl_ext.blender_org.mpfb.services.targetservice import TargetService
        from bl_ext.blender_org.mpfb.services.locationservice import LocationService
        human = HumanService.create_human(mask_helpers=True, detailed_helpers=True,
                                         extra_vertex_groups=True, feet_on_ground=True,
                                         scale=.1, macro_detail_dict=HARLAN_MACRO_DETAILS)
        missing = {}
        for name, w in DETAILS.items():
            path = Path(LocationService.get_mpfb_data("targets")) / (name + ".target.gz")
            try:
                TargetService.load_target(human, str(path), weight=w)
            except (OSError, ValueError, RuntimeError) as exc:
                print(f"[MPFB] {name}: {exc}, using cached deltas")
                missing[name] = w
        bpy.context.view_layer.update()
        mix = human.shape_key_add(name="HarlanMix", from_mix=True)
        xyz = np.empty(base.shape, np.float32)
        mix.data.foreach_get("co", xyz.ravel())
        # Rotate native -Y to +Y by pi around Z. Recompute normals from rotated
        # geometry (proper rotation preserves winding). Recover MH dm for proxies.
        xyz[:, :2] *= -1
        dm = xyz[:, [0, 2, 1]] * np.array([-10., 10., 10.])
        for name, w in missing.items():
            P.apply_target(dm, P.load_target_gz(name + ".target.gz"), w)
        print("[MPFB] baked native macro and fine targets")
        return dm
    except Exception as exc:
        print(f"[MPFB] native extraction failed ({exc!r}), rebuilding from {DATA}")
        return cached_human(base)
    finally:
        for obj in set(bpy.data.objects) - before:
            bpy.data.objects.remove(obj, do_unlink=True)


class Fit:
    def __init__(self, assets):
        self.assets = assets
        base, self.uv, self.faces = P.parse_obj((DATA / "3dobjs/base.obj").read_text())
        self.groups = json.loads((DATA / "mesh_metadata/basemesh_vertex_groups.json").read_text())
        self.body = set(self.indices("body"))
        self.dm = anatomy(base)
        self.floor = self.dm[list(self.body), 1].min()
        eyes = [self.dm[self.indices(f"joint-{s}-eye")].mean(0) for s in "lr"]
        self.scale = (EYE - .034) / (np.mean(eyes, axis=0)[1] - self.floor)
        self.skin = self.metres(self.dm)
        self.eyes = self.metres(np.array(eyes))
        self.front = -self.eyes[:, 2].mean()
        self.blink = self.expression({"eye-left-closure": 1., "eye-right-closure": 1.})
        self.smile = self.expression({"mouth-corner-puller": .50, "mouth-upward-retraction": .20,
                                      "eye-left-slit": .24, "eye-right-slit": .24})
        rig = P.build_game_engine_rig(self.skin, self.groups, self.indices, self.floor)
        self.arm, self.order, self.parents, self.bones, self.weights = rig
        if len(self.order) != 53 or self.bones["hand_l"][0] >= 0:
            raise ValueError("Unexpected game_engine rig or handedness")
        # Keep the covered elbow skin and fabric on the same bend gradient.
        # Leave the exposed forearms, wrists and hands on the original rig.
        for side,sign in (("l",-1),("r",1)):
            span = elbow_span(self,self.skin,side)
            for i in np.flatnonzero((self.skin[:,0]*sign>.25)&(span>-.14)&(span<.105)):
                t = float((span[i]+.14)/.245)
                self.weights[i] = [("upperarm_"+side,1-t),("lowerarm_"+side,t)]
        print(f"[Fit] eye height {self.eyes[:, 1].mean():.4f}, forward depth {self.front:.4f}")

    def indices(self, group):
        return [i for a, b in self.groups[group] for i in range(a, b+1)]

    def expression(self, recipe):
        delta = np.zeros_like(self.dm)
        for name, weight in recipe.items():
            P.apply_target(delta, P.load_target_gz(f"expression/units/caucasian/{name}.target.gz"), weight)
        return delta

    def metres(self, dm, delta=False):
        out = dm * np.array([-self.scale, self.scale, -self.scale])
        if not delta:
            out[:, 1] += .034 - self.floor * self.scale
        return out

    def proxy(self, path, blink=False):
        raw, uv, faces = P.parse_obj(self.assets.read(path+".obj").decode("utf8", "ignore"))
        link = P.parse_mhclo(self.assets.read(path+".mhclo").decode("utf8", "ignore"))
        dm, moves = P.fit_mhclo_verts(link, self.dm, [self.blink] if blink else None)
        return self.metres(dm), uv, faces, link, moves

    def exposed(self, poly):
        for i, _ in poly:
            x, y, z = self.skin[i]
            if y > self.bones["neck_01"][1] - .125 and abs(x) < .118:
                return True
            side = "l" if x < 0 else "r"
            if abs(x) > .25 and y > .8 and elbow_span(self,self.skin[i],side) > -.060:
                return True
        return False


def unit(v):
    return v / max(np.linalg.norm(v), 1e-10)



X, Y, Z = np.eye(3)
TAU = math.tau


def frame(axis):
    a = unit(axis)
    u = unit(np.cross(a, Z if abs(a[2]) < .9 else X))
    return u, np.cross(a, u)


def circle(c, u, v, n):
    return np.array([c + math.cos(t)*u + math.sin(t)*v for t in np.arange(n)*TAU/n])


def transfer(fit, points):
    """Inverse-square blend over a local patch on the complete, unculled human."""
    ids = np.array(sorted(fit.body))
    body = fit.skin[ids]
    result = []
    for p in points:
        d = body - p
        d2 = np.einsum("ij,ij->i", d, d)
        weights = defaultdict(float)
        for j in np.argpartition(d2, 7)[:8]:
            for bone, w in fit.weights[ids[j]]:
                weights[bone] += w / (d2[j] + .00002)
        top = sorted(weights.items(), key=lambda item: -item[1])[:4]
        total = sum(w for _, w in top)
        result.append([(k, w/total) for k, w in top])
    return result


def elbow_span(fit, points, side):
    shoulder,elbow,wrist = (fit.bones[b+"_"+side] for b in ("upperarm","lowerarm","hand"))
    axis = unit(unit(elbow-shoulder)+unit(wrist-elbow))
    return (points-elbow)@axis


def shirt_weights(fit, points, weights):
    # Cloth bridges the armpit. Smooth the transferred influence field
    # over the sleeve head, including its coincident topstitching.
    pts = np.asarray(points)
    for side,sign in (("l",-1),("r",1)):
        upper,lower = "upperarm_"+side,"lowerarm_"+side
        span = elbow_span(fit,pts,side)
        lateral = pts[:,0]*sign
        ids = np.flatnonzero(((lateral>.105)|((lateral>0)&(pts[:,1]>1.43)))&(span<-.085))
        groups = sorted({b for i in ids for b,_ in weights[i]})
        table = np.zeros((len(ids),len(groups)))
        for j,i in enumerate(ids):
            for b,w in weights[i]:
                table[j,groups.index(b)] = w
        for i in ids:
            if lateral[i]<.13 and pts[i,1]<1.45:
                continue
            d = pts[ids]-pts[i]
            mix = np.exp(-np.einsum("ij,ij->i",d,d)/(.047**2))@table
            top = np.argsort(mix)[-4:][::-1]
            mix /= mix[top].sum()
            weights[i] = [(groups[k],float(mix[k])) for k in top if mix[k]>0]
        # Keep a monotone gradient through the bent elbow. A nearest-skin
        # transfer alone jumps between the two opposing sides of the fold.
        for i in np.flatnonzero((pts[:,0]*sign>.24)&(span>=-.15)):
            t = np.clip((span[i]+.14)/.245,0,1)
            blend = np.clip((span[i]+.15)/.065,0,1)*np.clip((abs(pts[i,0])-.24)/.038,0,1)
            row = {b:w*(1-blend) for b,w in weights[i]}
            row[upper] = row.get(upper,0.)+blend*(1-t)
            row[lower] = row.get(lower,0.)+blend*t
            top = sorted(row.items(),key=lambda item:-item[1])[:4]
            total = sum(w for _,w in top)
            weights[i] = [(b,float(w/total)) for b,w in top if w>0]


class Pattern:
    """One draw surface. Each panel gets a metrically scaled, padded UV island."""
    def __init__(self, name):
        self.name = name
        self.vertices, self.bindings, self.charts = [], [], []
        self.bind = None
        self.seams = {}

    def points(self, pts):
        start = len(self.vertices)
        self.vertices.extend(pts)
        self.bindings.extend([self.bind]*len(pts))
        return np.arange(start, start+len(pts))

    def chart(self, kind, faces, uv, size):
        self.charts.append((kind, faces, np.array(uv), np.maximum(size, .006)))

    def grid(self, kind, rows, wrap=False, reverse=False, caps=False, sewn=False):
        rows = np.array(rows)
        h, w, _ = rows.shape
        if sewn:
            # Independent texture islands can still share a single skinning
            # vertex. Match only the cut pattern, never trim or pocket relief.
            idx = np.empty((h,w),dtype=int)
            for j,i in np.ndindex(h,w):
                point = rows[j,i]
                key = tuple(np.round(point,8))
                if key not in self.seams:
                    self.seams[key] = len(self.vertices)
                    self.vertices.append(point)
                    self.bindings.append(self.bind)
                idx[j,i] = self.seams[key]
        else:
            idx = self.points(rows.reshape(-1, 3)).reshape(h, w)
        if wrap:
            idx = np.column_stack((idx, idx[:, 0]))
            rows = np.concatenate((rows, rows[:, :1]), axis=1)
        def lengths(axis):
            step = np.linalg.norm(np.diff(rows, axis=axis), axis=2).mean(axis=1-axis)
            return np.r_[0., np.cumsum(np.maximum(step, .0001))]
        u, v = lengths(1), lengths(0)
        uv = np.stack(np.meshgrid(u/u[-1], v/v[-1]), -1).reshape(-1, 2)
        f = []
        for j, i in product(range(h-1), range(idx.shape[1]-1)):
            face = [(idx[r, c], r*idx.shape[1]+c)
                    for r, c in ((j,i), (j,i+1), (j+1,i+1), (j+1,i))]
            f.append(face[::-1] if reverse else face)
        self.chart(kind, f, uv, (u[-1], v[-1]))
        if caps:
            for row, flip in ((0, not reverse), (-1, reverse)):
                poly = [(i,k) for k,i in enumerate(idx[row, :w])]
                # Project onto the two principal axes; works for non-round lasts.
                co = rows[row, :w] - rows[row, :w].mean(0)
                xy = co @ np.linalg.svd(co, full_matrices=False)[2][:2].T
                size = np.maximum(np.ptp(xy, axis=0), .0001)
                self.chart(kind, [poly[::-1] if flip else poly], (xy-xy.min(0))/size, size)

    def tube(self, kind, points, radius, n=5, caps=False):
        pts = np.asarray(points)
        rings = []
        for i, p in enumerate(pts):
            axis = unit(pts[min(i+1, len(pts)-1)] - pts[max(i-1, 0)])
            u = frame(axis)[0] if not i else unit(u-axis*np.dot(axis, u))
            rings.append(circle(p, u*radius, np.cross(axis, u)*radius, n))
        self.grid(kind, rings, wrap=True, caps=caps)

    def disk(self, kind, center, normal, radius, depth, n=12):
        offset = unit(normal)*depth*.5
        self.tube(kind, [center-offset, center+offset], radius, n, True)

    def box(self, kind, center, size, axes=(X,Y,Z)):
        a, b, c = (axis*length*.5 for axis, length in zip(axes, size))
        if np.dot(np.cross(a,b),c) < 0:
            c = -c
        self.grid(kind, [[center+d+s*a+t*b for s,t in ((-1,-1),(1,-1),(1,1),(-1,1))]
                         for d in (-c,c)], wrap=True, caps=True)

    def layout(self):
        # Shelf pack in pixels at ORM resolution. Small metal parts retain gutters.
        ordered = sorted(self.charts, key=lambda ch: -ch[3][1])
        density = 1500.
        while density > 10:
            x = y = shelf = 0
            rects = []
            for kind, faces, uv, size in ordered:
                w, h = np.maximum(4, np.ceil(size*density).astype(int)) + 8
                if x+w > 1024:
                    x, y, shelf = 0, y+shelf, 0
                if y+h > 1024 or w > 1024:
                    break
                rects.append((kind, x, y, w, h))
                x, shelf = x+w, max(shelf,h)
            else:
                break
            density *= .92
        else:
            raise ValueError(f"Unable to pack {self.name}")
        self.rects = rects
        coords, polys = [], []
        for (_, faces, uv, _), (_, x,y,w,h) in zip(ordered, rects):
            start = len(coords)
            coords.extend(((x+4,y+4) + uv*(w-8,h-8))/1024.)
            polys.extend([[(vi, start+ti) for vi, ti in p] for p in faces])
        return np.array(coords), polys

    def build(self, fit):
        coords, polys = self.layout()
        auto = iter(transfer(fit, [p for p,b in zip(self.vertices,self.bindings) if b is None]))
        weights = [next(auto) if b is None else ([(b,1.)] if isinstance(b,str) else b)
                   for b in self.bindings]
        if self.name == "Outfit_ShirtAndTee":
            shirt_weights(fit,self.vertices,weights)
        self.weights = weights
        obj, _ = P.create_blender_mesh_obj(self.name, np.array(self.vertices), coords, polys, weights, fit.arm)
        triangulate(obj)
        self.obj = obj
        return obj


def triangulate(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


# Cross sections measured on the macro fit. Front and back use distinct
# superellipses, with a flatter chest for the pocket bearers.
SECTIONS = np.array([
    # height, width/2, front, back, side depth
    [1.00,.180,.149,.108,-.026], [1.07,.168,.152,.087,-.033],
    [1.11,.169,.161,.084,-.036], [1.18,.162,.155,.087,-.031],
    [1.25,.164,.152,.095,-.028], [1.32,.178,.156,.101,-.022],
    [1.37,.192,.156,.104,-.018], [1.41,.202,.149,.104,-.015],
    [1.45,.210,.129,.100,-.014], [1.49,.218,.111,.090,-.011],
    [1.52,.211,.095,.076,-.012], [1.55,.188,.084,.057,-.012],
    [1.57,.118,.082,.048,-.012],
])


def panel(x, y, layer=0., back=False):
    width, front, rear, center = [np.interp(y, SECTIONS[:,0], col) for col in SECTIONS.T[1:]]
    r = min(1., abs(x)/(width+layer))
    fullness = max(0., 1.-r**(2.65 if not back else 2.25))**.46
    depth = center + ((rear+layer if back else -front-layer)-center)*fullness
    return np.array([x, y, depth])


CHEST_POCKET_X = .069
POCKET_Y = 1.329
PATCH_Y = POCKET_Y - .013
PATCH_RADIUS = .0175
POCKET_FACE = (-.37,.45)


def pocket(g, sign):
    """Two patch pockets with inset stitching, a folded flap and a horn button."""
    x = sign*CHEST_POCKET_X

    def point(u, v, lift):
        return panel(x+.091*u, POCKET_Y+.116*v)-Z*lift

    us = np.linspace(-.5,.5,9)
    pocket_rows = [[point(u, v+.06*(2*u)**4*(v<0), d) for u in us]
                   for v,d in ((-.51,0),(-.48,.005),(POCKET_FACE[0],.009),(POCKET_FACE[1],.009),(.49,.005))]
    g.grid("sage", pocket_rows, reverse=True)
    for i in (0,-1):
        edge = np.array([row[i] for row in pocket_rows[1:]])
        g.grid("sage",[edge,edge+.010*Z],reverse=i==0)
    seam = [point(-.46,.44,.0095)]
    seam += [point(u,-.44+.06*(2*u)**4,.009) for u in np.linspace(-.46,.46,9)]
    g.tube("thread", seam+[point(.46,.44,.0095)], .0008, 4)
    flap = [[point(u,v+.075*abs(2*u),lift) for u in us]
            for v,lift in ((.19,.009),(.19,.013),(.42,.014),(.50,.002))]
    g.grid("sage",flap,reverse=True)
    g.tube("thread",[point(u,.22+.075*abs(2*u),.0135) for u in us],.00075,4)
    g.disk("button",point(0,.29,.015),-Z,.0045,.003,10)


def torso(shirt, fit):
    """Cut two fronts and a continuous back. Share seam vertices across UV islands."""
    levels = [1.054,1.078,1.095,1.12,1.16,1.21,1.26,1.30,1.33,
              1.35,1.365,1.39,1.425,1.465,1.50,1.536]
    underarm = levels.index(1.35)
    neck = .084
    neckline = {}
    for sign, side in ((-1,"l"), (1,"r")):
        fronts, backs = [], []
        for j,y in enumerate(levels):
            gap = np.interp(y,[1.402,1.50,levels[-1]],[0.,.052,neck])
            width = np.interp(y,SECTIONS[:,0],SECTIONS[:,1])
            edge = width if j<underarm else (.1864,.183,.179,.177,.180,.186,.190)[j-underarm]
            # Ease from the closed side seam into the set-in sleeve opening.
            ease = np.clip((y-1.35)/.075,0.,1.)
            for back,rows in ((False,fronts),(True,backs)):
                start = neck if back else gap
                xs = list(np.linspace(0,neck,5,endpoint=False)) if back else []
                for t in np.linspace(0,1,11):
                    arc = (1-ease)*math.sin(t*math.pi/2)+ease*t
                    xs.append(start+(edge-start)*arc)
                row = []
                for x in xs:
                    yy = y - max(0,y-1.48)*.32*(x/.19)**2
                    p = panel(sign*x,yy,back=back)
                    if j<=underarm and x>=edge-1e-7:
                        p[2] = np.interp(yy,SECTIONS[:,0],SECTIONS[:,4])
                    # Keep the bottom edge inside the waistband even in flexion.
                    tuck = np.clip((1.112-y)/.037,0.,1.)
                    p[0] *= 1-.055*tuck
                    p[2] = -.033+(p[2]+.033)*(1-.09*tuck)
                    row.append(p)
                rows.append(np.array(row))
        shirt.grid("sage",fronts,reverse=sign>0,sewn=True)
        shirt.grid("sage",backs,reverse=sign<0,sewn=True)
        front, rear = fronts[-1], backs[-1][-len(fronts[-1]):]
        arch = []
        for angle in np.linspace(0,math.pi,9):
            t = .5-.5*math.cos(angle)
            rise = (.028+.005*np.cos(np.linspace(0,math.pi,len(front))))*math.sin(angle)
            arch.append((1-t)*front+t*rear+rise[:,None]*Y)
        shirt.grid("sage",arch,reverse=sign>0,sewn=True)
        # A dropped back yoke with a double row of topstitching.
        for offset in (0.,.003):
            seam = backs[levels.index(1.465)].copy()
            seam[:,1] += offset
            seam[:,2] += .0006
            shirt.tube("thread",seam,.00075,4)
        shirt.tube("thread",arch[4]+Y*.0005,.001,5)
        shirt.tube("thread",[row[0] for row in fronts if row[0,1]>=1.39],.001,4)
        neckline[sign] = ([row[0] for row in fronts[-2:]] +
                          [row[0] for row in arch[1:-1]] + list(backs[-1][5::-1]))
        # March from the armpit along the front, over the shoulder and
        # back down. The sleeve starts on this exact loop, with no end cap.
        hole = np.array([r[-1] for r in fronts[underarm:]] +
                        [r[-1] for r in arch[1:-1]] +
                        [r[-1] for r in reversed(backs[underarm+1:])])
        sleeve(shirt,fit,side,hole)
        pocket(shirt,sign)

    collar(shirt,neckline)
    placket = np.linspace(1.075,1.409,12)
    shirt.grid("sage",[[panel(x,y)-Z*.002 for x in (-.014,0,.014)] for y in placket],reverse=True)
    for x in (-.011,.011):
        shirt.tube("thread",[panel(x,y)-Z*.003 for y in placket],.00075,4)
    for y in np.linspace(1.095,1.396,5):
        shirt.disk("button",panel(0,y)-Z*.004,-Z,.005,.002,9)
    tee = [[panel(x,y+.020*(x/.065)**2)+Z*.004 for x in np.linspace(-.065,.065,13)]
           for y in np.linspace(1.39,1.488,6)]
    shirt.grid("tee",tee,reverse=True)
    shirt.tube("rib",tee[-1],.004,6)
    shirt.tube("tee",np.array(tee[-1])-Y*.005,.0012,4)


def collar(g,neckline):
    # Fit the stand to the actual neckline, then roll it back over itself.
    base = np.array(neckline[-1]+neckline[1][-2::-1])
    radial = base*[1,0,1]+.018*Z
    radial /= np.linalg.norm(radial,axis=1)[:,None]
    rise = .017+.013*np.clip((base[:,1]-1.50)/.045,0,1)
    # Keep the upper edge below the jaw. The front ends feed into the points.
    top = base.copy()
    top[:,1] = np.minimum(base[:,1]+rise,1.578)
    rolled = [base, top+.001*radial, top+.005*radial+.001*Y,
              top+.009*radial-.002*Y, base+.014*radial-.004*Y]
    g.grid("sage",rolled,sewn=True)
    g.tube("thread",rolled[-1],.0009,4)
    for sign, end in ((-1,0),(1,-1)):
        # The crease along the fold stands proud of the shirt front.
        rows = []
        for row in (((.031,1.449,.008),(.067,1.442,.012),(.096,1.435,.009)),
                    ((.029,1.462,.012),(.064,1.475,.020),(.101,1.479,.009)),
                    ((.043,1.495,.009),(.066,1.508,.019),(.096,1.519,.007)),
                    ((.055,1.519,.007),(.074,1.538,.011),(.084,1.542,.004))):
            rows.append([panel(sign*x,y)-Z*d for x,y,d in row])
        rows[-1][0] = rolled[2][end]
        g.grid("sage",rows,reverse=sign>0)
        edge = np.array(rows[0]+[row[-1] for row in rows[1:]])
        g.grid("sage",[edge,edge+.003*Z],reverse=sign<0)
        g.tube("thread",edge,.00085,4)


def sleeve(g,fit,side,hole):
    shoulder, elbow, wrist = (fit.bones[b+"_"+side] for b in ("upperarm","lowerarm","hand"))
    sign = -1 if side=="l" else 1
    a, b = unit(elbow-shoulder), unit(wrist-elbow)
    def section(center, axis, radius):
        u = unit(np.cross(axis,Z))
        return circle(center, sign*u*radius, np.cross(axis,u)*radius, len(hole))

    # More fabric over the deltoid than under the arm. Interpolate to a
    # slanted biceps ring with tangent continuity at the rounded shoulder.
    phase = np.arange(len(hole))*TAU/len(hole)
    t = .41+.13*np.cos(phase)
    biceps = section(shoulder,a,.066)+(elbow-shoulder)*t[:,None]
    tangent = sign*.041*X - (.010*np.cos(phase)+.005)[:,None]*Y
    control = hole+tangent
    control[:,2] -= .004*np.sin(phase)
    rings = []
    for u in np.linspace(0,1,6):
        rings.append((1-u)**3*hole + 3*u*(1-u)**2*control +
                     3*u*u*(1-u)*(biceps-.022*a) + u**3*biceps)
    rings += [section(shoulder+t*(elbow-shoulder),unit(a+max(0,t-.7)*3*b),r)
              for t,r in ((.63,.061),(.74,.058),(.82,.060),(.91,.056),(1,.062))]
    rings += [section(elbow+t*(wrist-elbow),unit(b+max(0,1-t*5)*a),r)
              for t,r in ((.10,.056),(.18,.058),(.24,.052),(.31,.053),(.44,.048))]
    g.grid("sage",rings,wrap=True,reverse=sign<0,sewn=True)
    g.tube("thread",np.vstack([hole,hole[0]]),.00115,5)
    cuff = [section(elbow+t*(wrist-elbow),b,r) for t,r in
            ((.27,.052),(.28,.058),(.33,.059),(.35,.056),(.37,.058),(.46,.053),(.48,.051),(.48,.044),(.42,.044))]
    g.grid("sage",cuff,wrap=True,reverse=sign<0)
    g.grid("thread",[cuff[5],cuff[5]+b*.002],wrap=True,reverse=sign<0)


def chinos(g,fit):
    pts, uv, faces, link, _ = fit.proxy("clothes/male_casualsuit04/male_casualsuit04")
    component = P.find_connected_components(len(pts), faces)[0]
    weights = P.transfer_mhclo_weights(link, fit.weights)
    ids = sorted(component)
    v = pts[ids].copy()
    x, y, z = v.T
    knee = fit.bones["calf_l"][1]
    # Relax the hem over the padded collar and stack a soft diagonal break.
    hem = np.clip((.29-y)/.17,0,1)
    x += .14*hem*(x-np.sign(x)*.18)
    y += hem*(.026 + .080*z + .005*np.sin(71*x))
    z += .004*np.sin(93*y+25*x)*np.exp(-((y-knee)/.09)**2)
    z += .003*np.sin(65*y-24*x)*np.exp(-((y-.83)/.10)**2)
    z += .003*hem*np.sin(127*y+32*x)
    idx = dict(zip(ids,g.points(v)))
    g.bindings[:] = [weights[i] for i in ids]
    polys = [[(idx[i],ti) for i,ti in p] for p in faces if p[0][0] in component]
    # Reuse the non-overlapping MakeHuman islands, cropped to the pants alone.
    used = np.array([ti for p in polys for i,ti in p])
    span = np.ptp(uv[used],axis=0)
    g.chart("slate",polys,np.clip((uv-uv[used].min(0))/span,0,1),span/span.max()*.98)
    for sign in (-1,1):
        def surface(x,y,back):
            d = (v[:,0]-sign*x)**2+(v[:,1]-y)**2
            d[(v[:,2]>-.017)!=back] = 100.
            ii = np.argpartition(d,4)[:5]
            return np.array([sign*x,y,np.average(v[ii,2],weights=1/(d[ii]+.00002)) + (.004 if back else -.004)])
        for back, seam in ((True,[(.032,.984),(.043,.899),(.094,.876),(.142,.905),(.135,.98),(.032,.984)]),
                           (False,[(.104,1.054),(.132,1.010),(.155,.968),(.174,.943)])):
            g.tube("trouser_seam",[surface(x,y,back) for x,y in seam],.0018,5)
        center = fit.bones["foot_l" if sign<0 else "foot_r"] + Y*.032 - Z*.009
        rim = circle(center,X*.066,-Z*.081,20)
        rim[:,1] += .08*rim[:,2]+.004*np.sin(rim[:,0]*71)
        g.grid("slate",[rim+Y*.012,rim,rim-(rim-center)*.065],wrap=True,reverse=True)
    # Leather belt with turned edges and spaced belt carriers.
    def band(t,y,r=0):
        return np.array([(.177+r)*math.sin(t),y,-.033-(.129+r)*math.cos(t)])
    g.grid("belt",[[band(t,y,r) for t in np.arange(36)*TAU/36]
                   for y,r in ((1.044,-.009),(1.044,.001),(1.047,.003),(1.081,.003),
                               (1.084,.001),(1.084,-.011))],wrap=True,reverse=True)
    for t in (-2.6,-1.35,-.38,.38,1.35,2.6):
        g.grid("slate",[[band(t+dt,y,r) for dt in (-.041,.041)]
                        for y,r in ((1.031,-.006),(1.044,.007),(1.084,.007),(1.092,-.007))],reverse=True)
    for s in (-1,1):
        g.box("brass",np.array([s*.030,1.064,-.168]),(.005,.043,.006))
        g.box("brass",np.array([0,1.064+s*.020,-.168]),(.059,.005,.006))
    g.box("brass",np.array([-.012,1.064,-.170]),(.039,.004,.004))


def boots(g,fit):
    for side in "lr":
        g.bind = "foot_"+side  # rigid last, including the tread used by contact IK
        ankle = fit.bones[g.bind]
        origin = ankle*X + ankle*Z

        def last(y, width, toe, heel, n=24):
            t = TAU*np.arange(n)/n
            # Rounded square toe box, narrower heel and instep.
            c, s = np.cos(t), np.sin(t)
            z = (heel-toe)/2 + (toe+heel)/2*np.sign(s)*abs(s)**.72
            x = width*np.sign(c)*abs(c)**.68*(.91-.09*s-.095*np.exp(-((z+.045)/.042)**2))
            return origin+np.column_stack([x,np.full(n,y),z])
        sole = [last(*section) for section in ((.008,.065,.210,.081),(.014,.069,.214,.083),
                                                (.033,.070,.213,.082),(.040,.067,.211,.081))]
        g.grid("rubber",sole,wrap=True,reverse=True,caps=True)
        for k,z in enumerate(np.linspace(-.191,.064,10)):
            width = .043 if k in (0,9) else (.055 if k<5 else .047)
            for sign in (-1,1):
                g.box("rubber", origin+np.array([sign*width*.52,.006,z+sign*.002]),(width,.012,.018))
        g.grid("welt",[last(.035,.071,.215,.084),last(.043,.071,.215,.084),
                       last(.046,.066,.210,.079)],wrap=True,reverse=True)
        g.grid("stitch",[last(.041,.0715,.216,.085),last(.0425,.0715,.216,.085)],wrap=True,reverse=True)
        upper = [last(*row) for row in ((.040,.067,.211,.081),(.059,.067,.207,.079),
                                         (.074,.065,.200,.077),(.086,.061,.180,.074),
                                         (.093,.059,.142,.073),(.105,.058,.113,.072),
                                         (.134,.056,.083,.070),(.164,.055,.062,.069),
                                         (.182,.057,.058,.066),(.188,.054,.054,.063))]
        g.grid("leather",upper,wrap=True,reverse=True,caps=True)
        # Raised toe shield follows the same last with a worn leading edge.
        g.grid("scuff",[(r[14:23]-origin)*[1.014,1.009,1.009]+origin for r in upper[:4]],reverse=True)
        g.tube("welt",upper[3][14:23]-Z*.001,.0017,4)
        g.grid("belt",[last(.168,.058,.062,.071),last(.181,.060,.061,.072),
                       last(.187,.058,.059,.068)],wrap=True,reverse=True)
        lace_path = np.array([[.091,-.164],[.098,-.140],[.108,-.115],[.124,-.098],
                              [.142,-.082],[.159,-.069],[.176,-.062]])
        tongue = [origin+Y*y+Z*z for y,z in lace_path]
        g.grid("belt",[[p+X*x+Z*(abs(x)*.18) for x in (-.033,0,.033)] for p in tongue],reverse=True)
        for sign in (-1,1):
            g.grid("leather",[[p+sign*x*X+Z*d for x,d in ((.021,-.002),(.034,.002),(.045,.015))]
                              for p in tongue],reverse=sign>0)
            for i,p in enumerate(tongue[:-1]):
                hook = p+sign*.024*X-.003*Z
                g.tube("brass",[hook+Z*.005,hook-Z*.003,hook-Z*.003-sign*.005*X],.0025,5)
                g.tube("lace",[hook-Z*.002,(p+tongue[i+1])*.5-Z*(.007+sign*.001),
                               tongue[i+1]-sign*.024*X-.005*Z],.0018,5)
            g.disk("brass",tongue[-1]+sign*.024*X-.003*Z,-Z,.004,.003,7)


def spectacles(frame_mesh,lenses,fit):
    frame_mesh.bind = lenses.bind = "head"
    depth = -fit.front-.028
    # Split the 5 mm tuck between lens centre and half-width, so the
    # inner rim, bridge and nose-pad contacts stay at their fitted positions.
    mid = abs(fit.eyes[0,0])+.0015
    radius = .0215
    for sign in (-1,1):
        def lens(t):
            c,s = math.cos(t),math.sin(t)
            x = sign*(mid+radius*math.copysign(abs(c)**.50,c))
            return np.array([x,EYE-.004+.014*math.copysign(abs(s)**.52,s),depth+1.35*x*x])
        rim = [lens(t) for t in np.linspace(-.13,math.pi+.13,15)]
        frame_mesh.tube("metal",rim,.00142,6,True)
        temple = [rim[0]+Y*.005]
        temple.extend(np.array([sign*x, EYE+y, z]) for x,y,z in (
            (.061,.001,depth+.009), (.068,.003,-.116), (.071,.004,-.094),
            (.073,.006,-.065), (.073,.008,-.044), (.072,.005,-.031), (.070,-.013,-.019)))
        frame_mesh.tube("metal",temple,.00124,6,True)
        pad = np.array([sign*.011,EYE-.008,depth+.012])
        frame_mesh.tube("metal",[rim[-1]+Y*.006,pad],.00085,5)
        frame_mesh.disk("pad",pad,unit(np.array([sign,.1,.45])),.004,.002,8)
        lenses.grid("glass",[[np.array([sign*(mid+(radius-.0003)*x), EYE-.004+.0138*y*(1-x**4)**.25,
                                         depth+1.35*(mid+(radius-.0003)*x)**2-.0016*(1-y*y)*(1-x*x)])
                               for x in np.linspace(-.999,.999,13)] for y in np.linspace(-1,1,5)],reverse=sign>0)
    frame_mesh.tube("metal",[np.array([x,EYE+.004-.004*(x/.010)**2,depth-.003+.002*(x/.010)**2])
                             for x in np.linspace(-mid+radius,mid-radius,7)],.00145,6)



def accessories(g,fit):
    # One shallow, sewn disc. Map the entire face to a generous atlas
    # island for the lettering, with screen right toward anatomical left.
    def surface(x,y):
        # Match the two lifted pocket rows. The underlying torso curves
        # away from their chord by several millimetres across the badge.
        lo,hi = (POCKET_Y+.116*v for v in POCKET_FACE)
        u = (y-lo)/(hi-lo)
        return (1-u)*panel(x,lo)+u*panel(x,hi)-.0105*Z

    center = surface(-CHEST_POCKET_X,PATCH_Y)
    right = unit(surface(-CHEST_POCKET_X-.010,PATCH_Y)-surface(-CHEST_POCKET_X+.010,PATCH_Y))
    n = 32
    ring = circle(center, right*PATCH_RADIUS,Y*PATCH_RADIUS,n)
    rim = np.array([surface(x,y) for x,y,_ in ring])
    g.grid("patch",[rim+.002*Z,rim],wrap=True)
    outline = g.points(rim)
    mid = g.points([center-.0003*Z])[0]
    uv = list(circle(np.array([.5,.5]),np.array([.49,0]),np.array([0,.49]),n))
    uv.append((.5,.5))
    faces = [[(mid,n),(outline[i],i),(outline[(i+1)%n],(i+1)%n)] for i in range(n)]
    g.chart("embroidery",faces,uv,(.138,.138))

    bones = fit.bones
    wrist, elbow = bones["hand_l"],bones["lowerarm_l"]
    axis = unit(wrist-elbow)
    radial = unit(-X+axis*axis[0])
    tangent = np.cross(axis,radial)
    cuff = wrist-.041*axis
    g.bind = [("lowerarm_l",.93),("hand_l",.07)]
    g.grid("olive",[circle(cuff+t*axis,radial*r,tangent*(r+.001),24) for t,r in
                    ((-.011,.024),(-.011,.028),(.011,.028),(.011,.024))],wrap=True)
    face = cuff + radial*.031
    g.disk("steel",face,radial,.021,.009,28)
    g.disk("ink",face+.005*radial,radial,.018,.002,28)
    for k in range(12):
        t = TAU*k/12
        along = math.cos(t)*axis+math.sin(t)*tangent
        g.box("ivory",face+.0063*radial+.015*along,(.0034,.0016,.0007),
              (along,np.cross(radial,along),radial))
    for t,length in ((-1.02,.009),(1.12,.013)):
        g.tube("ivory",[face+radial*.007,face+radial*.007+length*(axis*math.cos(t)+tangent*math.sin(t))],.00085,4)
    g.disk("gold",face+.007*radial,radial,.0018,.0015,8)
    g.disk("steel",face+.022*axis,axis,.003,.004,8)

    g.bind = "ring_01_l"
    base = bones[g.bind]
    axis = unit(bones["ring_02_l"]-base)
    u,v = frame(axis)
    # The joint cube sits off the shaft centre. Fit to the actual finger section.
    near = fit.skin[[i for i in fit.body if any(b==g.bind and w>.60 for b,w in fit.weights[i])]]
    pivot = base+.47*(bones["ring_02_l"]-base)
    rel = near-pivot
    section = rel[np.abs(rel@axis)<.005] @ np.stack([u,v],axis=1)
    offset = (section.max(0)+section.min(0))*.5
    pivot += u*offset[0]+v*offset[1]
    radius = np.percentile(np.linalg.norm(section-offset,axis=1),88)
    g.grid("gold",[circle(pivot+axis*t,u*(radius+d),v*(radius+d),20) for t,d in
                   ((-.003,-.001),(-.003,.0007),(-.002,.0013),(.002,.0013),(.003,.0007),(.003,-.001))],
           wrap=True)


def groom(fit):
    """Sample the actual scalp with rays. Sculpt a receding hairline and a low side part."""
    from mathutils.bvhtree import BVHTree
    faces = [[i for i,_ in p] for p in fit.faces if all(i in fit.body and fit.skin[i,1]>1.59 for i,_ in p)]
    tree = BVHTree.FromPolygons(fit.skin.tolist(),faces)
    origin = np.array([0.,EYE+.008,-fit.front+.073])
    def scalp(t,f):
        a = abs((t+math.pi)%TAU-math.pi)
        # Recede gently above the temples, then dip in front of each ear.
        low = np.interp(a,[0,.36,.64,.79,.94,1.07,1.16,1.28,1.40,1.52,1.65,1.94,2.35,math.pi],
                        [.401,.432,.516,.494,.265,-.084,-.236,-.246,.052,.157,.16,-.22,-.64,-.88])
        low += .021*math.sin(4*t)*math.exp(-(a/.94)**2)
        e = low+(math.pi/2-low)*f
        direction = unit(np.array([.076*math.sin(t)*math.cos(e),.106*math.sin(e),-.102*math.cos(t)*math.cos(e)]))
        hit,_,_,_ = tree.ray_cast(Vector(origin),Vector(direction))
        if hit is None:
            # A ray on the sagittal seam can miss both incident triangles.
            for epsilon in (1e-5, -1e-5):
                hit,_,_,_ = tree.ray_cast(Vector(origin),Vector(direction+epsilon*X))
                if hit is not None:
                    break
            else:
                raise ValueError(f"Scalp fit missed at {t}, {f}")
        p = np.array(hit)
        # Raise the forelock and round the anterior crown. Fade the asymmetric
        # sweep out before the pole, where all azimuths must meet at one point.
        root = min(1., .35+f*8)
        wave = math.exp(-((t-.16)/.70)**2-((f-.35)/.35)**2)
        roll = math.exp(-((t+.13)/.31)**2-((f-.23)/.24)**2)
        part = math.exp(-((t+.36-.14*f)/.10)**2-((f-.29)/.33)**2)
        sides = math.exp(-((a-1.28)/.65)**2-((f-.38)/.29)**2)
        fade = min(1., (1-f)/.30)
        loft = .015*math.exp(-((t-.08)/1.08)**2-((f-.29)/.34)**2)
        shell = .0036+.003*math.sin(f*math.pi/2)+fade*(.008*wave+.004*sides+.002*roll-.0015*part)
        p += direction*root*shell
        p += (.94*Y-.34*Z)*(loft+.002*roll)*root*fade
        p += X*.009*wave*math.sin(math.pi*f)
        return p

    n = 88
    levels = [0,.018,.037,.063,.095,.15,.22,.30,.39,.48,.57,.66,.75,.83,.9,.955]
    angles = np.linspace(-math.pi,math.pi,n,endpoint=False)
    volume = np.array([[scalp(t,f) for t in angles] for f in levels])
    # Gentle azimuthal smoothing retains the directional ridge at the part.
    volume = .60*volume+.20*(np.roll(volume,1,axis=1)+np.roll(volume,-1,axis=1))
    verts = list(volume.reshape(-1,3))+[scalp(0,1.)]
    uv = [(i/n,f) for f in levels for i in range(n+1)]
    polys = []
    for j,i in product(range(len(levels)-1),range(n)):
        polys.append([(r*n+c%n,r*(n+1)+c) for r,c in ((j,i),(j+1,i),(j+1,i+1),(j,i+1))])
    for i in range(n):
        k = (len(levels)-1)*(n+1)+i
        polys.append([(len(verts)-1-n+i,k),(len(verts)-1,len(uv)),(len(verts)-1-n+(i+1)%n,k+1)])
        uv.append(((i+.5)/n,1.))
    rng = np.random.default_rng(31159)
    cv,cu,cf = [],[],[]
    for k in range(80):
        t = rng.uniform(-.72,.72)
        start = rng.uniform(.014,.069) if k<40 else rng.uniform(.10,.63)
        length = min(rng.uniform(.24,.39), .91-start)
        drift = rng.uniform(.31,.47) if t>-.35 else rng.uniform(-.24,-.14)
        # Stagger the subregions of the strand texture to avoid a repeated
        # bright streak where adjacent cards overlap at the part.
        u0 = rng.uniform(.012,.31)
        base = len(cv)
        for j in range(6):
            u = j/5
            f = min(.985,start+length*u)
            for i in (-1,1):
                p = scalp(t+drift*math.sin(1.35*u)+i*.084*(1-.46*u),f)
                # Embed both ends in the continuous cap. Only the middle
                # catches the light, without free-standing tips on the crown.
                p += unit(p-origin)*(-.0015+.0044*math.sin(u*math.pi))
                if abs(p[0]) > .048:
                    p[0] = np.sign(p[0])*(.048+.008*math.tanh((abs(p[0])-.048)/.008))
                cv.append(p)
                cu.append((u0 if i<0 else u0+.67,u))
            if j:
                v = base+2*j
                cf.append([(i,i) for i in (v-2,v,v+1,v-1)])
    # Editable hair cards and scalp share one material and one draw surface.
    split = len(verts)
    v = np.array(verts+cv)
    # Only ~6 mm separates the skull apex from HEIGHT. Blend into a
    # curved envelope there, retaining the forelock lift further forward.
    crown = HEIGHT - 3.0*v[:,0]**2 - 1.85*(v[:,2]-origin[2])**2
    v[:,1] -= .002*np.logaddexp(0., (v[:,1]-crown)/.002)
    top = v[:split,1].max()
    v[:,1] += (HEIGHT-top)*np.clip((v[:,1]-EYE)/(top-EYE),0,1)**4
    v[split:,1] = np.minimum(v[split:,1], HEIGHT-.0002)
    coords = np.array(uv+cu)
    coords[:,0] = .003+.494*coords[:,0]
    coords[len(uv):,0] += .50
    polys.extend([[(i+split,j+len(uv)) for i,j in poly] for poly in cf])
    obj,_ = P.create_blender_mesh_obj("Hair",v,coords,polys,[[("head",1.)]]*len(v),fit.arm)
    obj.vertex_groups.new(name="HairCards").add(list(range(split,len(v))),1.,"REPLACE")
    triangulate(obj)
    return obj


# Swatch = reference sRGB, roughness, metallic, optional scanned substrate.
SWATCH = {
    "sage": ("848C78",.88,0,"Fabric036"), "thread": ("656C5B",.87,0),
    "tee": ("35383D",.91,0,"Fabric036"), "rib": ("292B30",.92,0,"Fabric036"),
    "button": ("665F4F",.53,0),
    "slate": ("3E3A36",.89,0,"Fabric066"), "trouser_seam": ("514841",.87,0),
    "belt": ("3D281B",.64,0,"Leather026"), "brass": ("9B7F46",.34,.82),
    "leather": ("6A3D22",.58,0,"Leather026"), "scuff": ("7E4F31",.62,0,"Leather026"),
    "rubber": ("1E1D1C",.90,0), "welt": ("432C21",.69,0,"Leather026"),
    "stitch": ("99755A",.79,0), "lace": ("30231C",.80,0),
    "metal": ("2C3034",.26,.65), "pad": ("BCADA0",.42,0),
    "patch": ("9B4326",.88,0,"Fabric036"), "embroidery": ("521E1B",.87,0,"Fabric036"),
    "ivory": ("F0EFEA",.34,0),
    "ink": ("1C2020",.38,0), "steel": ("969BA0",.28,.85),
    "olive": ("4B543E",.86,0,"Fabric036"), "gold": ("C29B48",.30,.90),
}


def rgb(code):
    return np.array(list(bytes.fromhex(code)),np.float32)/255.


def scan(name):
    def read(channel):
        filename = PBR/name/f"{name}_1K-JPG_{channel}.jpg"
        image = bpy.data.images.load(str(filename),check_existing=False)
        try:
            image.colorspace_settings.name = "Non-Color"
            return P.read_blender_image_top_down(image)[:,:,:3].copy()
        finally:
            bpy.data.images.remove(image)
    lum = read("Color").mean(2)
    rough = read("Roughness")[:,:,0]
    normal = read("NormalGL")
    if name == "Leather026":
        height = read("Displacement")[:,:,0]
        normal = P.blend_normals_udn_01(normal,P.height_to_normal_01(height,2.),.22)
        ao = np.clip(1.+.23*(height-height.mean()),.78,1.)
    else:
        ao = read("AmbientOcclusion")[:,:,0]
    return np.clip(lum/max(lum.mean(),.01),.54,1.54),normal,rough-rough.mean(),ao


def maps(obj,albedo,normal=None,orm=None,rough=.8,strength=.8,alpha=False):
    name = obj.name
    def pack(suffix,arr,data=True):
        return P.create_packed_blender_image("hr3_"+name+"_"+suffix,arr,is_data=data,
                                             jpeg_quality=94 if not (data or alpha) else None)
    mat = P.make_pbr_material("Mat_"+("Skin" if name=="Body" else name),
            pack("albedo",albedo,False),pack("normal",normal) if normal is not None else None,
            pack("orm",orm) if orm is not None else None,roughness=rough,
            normal_strength=strength,alpha_from_albedo=alpha,double_sided=name!="Body")
    obj.data.materials.append(mat)
    if alpha:
        mat.surface_render_method = "BLENDED" if name!="Hair" else "DITHERED"
    return next(n for n in mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED")


SCAN_REPEATS = {"Fabric036": 6, "Fabric066": 6, "Leather026": 2}


def repeat_scan(arr, resolution, tiles):
    """Box-filter each footprint in the periodically extended 1K scan."""
    step, remainder = divmod(1024 * tiles, resolution)
    if remainder or arr.shape[:2] != (1024, 1024):
        raise ValueError("Expected a 1K scan and integral texel footprints")
    # Six repeats cross a tile boundary inside a filter footprint. Wrap the
    # source indices before averaging so adjacent tiles have the same phase.
    if 1024 % step:
        indices = np.arange(resolution * step).reshape(resolution, step) % 1024
        rows = np.take(arr, indices, axis=0).mean(axis=1)
        return np.take(rows, indices, axis=1).mean(axis=2)
    edge = 1024 // step
    reduced = arr.reshape(edge, step, edge, step, *arr.shape[2:]).mean((1, 3))
    return np.tile(reduced, (tiles, tiles) + (1,) * (arr.ndim - 2))


def embroider(albedo, normal):
    """Satin stitch on the pocket disc, including the relief of the thread."""
    h,w = albedo.shape[:2]
    y,x = np.indices((h,w),np.float32)
    x = (x+.5-w/2)/(.49*(w-8))
    y = (h/2-y-.5)/(.49*(h-8))
    r,theta = np.hypot(x,y),np.arctan2(y,x)
    # Round-ended strokes retain their weight when the atlas is mipmapped.
    paths = [[(-.13,.18),(.13,.18)],[(0,.18),(0,-.18)]]
    glyphs = [(-.51,paths),(-.18,[[(-.08,.18),(.08,.18)],paths[1],[(-.08,-.18),(.08,-.18)]]),
              (.16,[[(.10,.15),(.06,.18),(-.07,.18),(-.11,.13),(-.10,.05),
                     (.10,-.04),(.11,-.13),(.06,-.18),(-.07,-.18),(-.11,-.15)]]),(.51,paths)]
    dist = np.ones_like(r)
    for offset,glyph in glyphs:
        for path in glyph:
            for (a,b),(c,d) in zip(path,path[1:]):
                dx,dy = c-a,d-b
                u = np.clip(((x-offset-a)*dx+(y-b)*dy)/(dx*dx+dy*dy),0,1)
                dist = np.minimum(dist,np.hypot(x-offset-a-u*dx,y-b-u*dy))
    letters = np.clip((.043-dist)*90,0,1)
    seam = np.clip((.021-abs(r-.846))*90,0,1)*np.clip(1+2*np.sin(42*theta),0,1)
    hem = np.clip((r-.76)*60,0,1)
    weave = albedo[:,:,0]/rgb("521E1B")[0]
    thread = .95+.05*np.cos(163*x+22*y)
    field = rgb("521E1B")+hem[:,:,None]*(rgb("9B4326")-rgb("521E1B"))
    field += (.90*letters+.45*seam)[:,:,None]*(rgb("E3DAC8")-field)
    albedo[:] = field*(weave*thread)[:,:,None]
    relief = (letters+.65*seam+.35*hem)*thread
    normal[:] = P.blend_normals_udn_01(normal,P.height_to_normal_01(relief),.52)


def surface_maps(g,scans,ao=None,baked=None):
    size = 2048 if g.name in ("Outfit_ShirtAndTee","Outfit_Chinos") else 1024
    alb = np.zeros((size,size,3),np.float32)
    orm = np.zeros((1024,1024,3),np.float32)
    orm[:,:,0] = 1 if ao is None else np.clip(ao,.14,1.)
    detail = np.empty_like(orm)
    detail[:] = (.5,.5,1.)
    # Downsample a repeat with a box filter before tiling, avoiding weave aliasing.
    for kind in sorted(set(r[0] for r in g.rects)):
        color,r,m,*source = SWATCH[kind]
        if source:
            lum,nrm,rough,occ = scans[source[0]]
            tile = SCAN_REPEATS[source[0]]
            tint = repeat_scan(lum, size, tile)
            bump = repeat_scan(nrm, 1024, tile)
            variance = repeat_scan(rough, 1024, tile)
            contact = repeat_scan(occ, 1024, tile)
        for label,x,y,w,h in g.rects:
            if kind != label:
                continue
            # Pattern origin is bottom-left. NumPy row zero is the top.
            q = np.s_[1024-y-h:1024-y,x:x+w]
            k = size//1024
            hi = np.s_[(1024-y-h)*k:(1024-y)*k,x*k:(x+w)*k]
            alb[hi] = rgb(color)
            orm[q][:,:,1:] = (r,m)
            if source:
                alb[hi] *= (1+.74*(tint[hi]-1))[:,:,None]
                detail[q] = bump[q]
                orm[q][:,:,1] += np.clip(variance[q]*.52,-.10 if r<.7 else -.035,.10 if r<.7 else .035)
                orm[q][:,:,0] *= .6+.4*contact[q]
            if kind == "embroidery":
                embroider(alb[hi],detail[q])
    if ao is not None:
        alb *= (.88+.12*P.resize_bilinear(orm[:,:,0],size,size))[:,:,None]
    if baked is not None:
        # Cage misses on thin seams must not turn into inverted highlights.
        baked[baked[:,:,2]<.52] = (.5,.5,1.)
        detail = P.blend_normals_udn_01(baked,detail,.85)
    maps(g.obj,alb,detail,orm,strength=.78)


def positions(obj,size):
    """Float position pass for continuous skin masks on original MH UVs."""
    P.configure_cycles_baking(samples=1)
    mat = bpy.data.materials.new("Position")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    offset = nt.nodes.new("ShaderNodeVectorMath")
    offset.operation = "ADD"
    offset.inputs[1].default_value = (1,1,0)
    nt.links.new(geom.outputs["Position"],offset.inputs[0])
    nt.links.new(offset.outputs[0],emit.inputs["Color"])
    nt.links.new(emit.outputs[0],out.inputs["Surface"])
    img = bpy.data.images.new("Position",width=size,height=size,alpha=False,float_buffer=True)
    img.colorspace_settings.name = "Non-Color"
    target = nt.nodes.new("ShaderNodeTexImage")
    target.image = img
    nt.nodes.active = target
    obj.data.materials.append(mat)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.context.scene.render.bake.use_selected_to_active = False
    bpy.ops.object.bake(type="EMIT")
    result = P.read_blender_image_top_down(img)[:,:,:3].copy()
    result[:,:,:2] -= 1.
    obj.data.materials.clear()
    bpy.data.materials.remove(mat)
    bpy.data.images.remove(img)
    return result


def skin_maps(fit,body,ao,normal):
    size = 2048
    def source(age):
        return P.load_zip_image_rgba(fit.assets,f"skins/{age}_caucasian_male/{age}_lightskinned_male_diffuse.png",
                                     (size,size))[:,:,:3]
    src = .55*source("middleage")+.45*source("old")
    x,depth,y = np.moveaxis(positions(body,size),2,0)
    x = abs(x)
    f = depth-fit.front
    def zone(cx,cy,cz,sx,sy,sz):
        return np.exp(-.5*(((x-cx)/sx)**2+((y-EYE-cy)/sy)**2+((f-cz)/sz)**2))
    nose = zone(0,-.028,.028,.015,.022,.023)
    cheek = zone(.044,-.022,.003,.022,.019,.025)
    ear = zone(.079,-.014,-.078,.015,.029,.018)
    forehead = zone(0,.041,.014,.050,.028,.021)
    lip = zone(0,-.067,.024,.020,.0065,.010)
    # Replace lower-face source pigments completely, including the upper lip.
    # Restore the vermilion separately. No hair-derived color or roughness.
    clean = np.clip((EYE-.025-y)/.015,0,1)*np.clip((y-EYE+.177)/.025,0,1)
    clean *= np.clip((depth-.015)/.030,0,1)
    mid = np.maximum(.05,np.median(src[forehead>.4],axis=0))
    base = rgb("BA8C6E")
    alb = base*(1+(np.clip(src/mid,.45,1.42)-1)*(.86*(1-clean))[:,:,None])
    flush = np.clip(.72*cheek+.78*nose+.75*ear,0,1)
    alb += flush[:,:,None]*(rgb("BF7D64")-base)
    alb += lip[:,:,None]*(rgb("966258")-alb)
    rough = .58-.08*np.clip((y-1.55)/.045,0,1)-.08*np.maximum(nose,forehead)
    rough += lip*(.32-rough)
    orm = np.stack([np.maximum(.18,ao),P.resize_bilinear(rough,1024,1024),np.zeros_like(ao)],2)
    rng = np.random.default_rng(59)
    pores = rng.normal(0,.055,ao.shape).astype(np.float32)
    normal[normal[:,:,2]<.52] = (.5,.5,1.)
    maps(body,alb,P.blend_normals_udn_01(normal,P.height_to_normal_01(pores),.65),orm,strength=.42)


def sculpt(fit,name):
    face = P.make_harlan_face_sculpt_fn(EYE,-fit.front)
    folds = P.make_harlan_outfit_sculpt_fn(fit.bones)
    def apply(mesh):
        if name=="Body":
            face(mesh)
        elif name=="Outfit_Chinos":
            folds(mesh)
        co,normals = (np.empty((len(mesh.vertices),3),np.float32) for _ in range(2))
        mesh.vertices.foreach_get("co",co.ravel())
        mesh.vertices.foreach_get("normal",normals.ravel())
        x,depth,y = co.T
        if name=="Body":
            delta = np.random.default_rng(71).normal(0,.000028,len(co))
            # Deepen just the outer-eye rays and nasolabial arcs of the
            # high-poly sculpt. Leave the clean jaw and lip masks untouched.
            forward = np.clip((depth-fit.front+.035)/.025,0,1)
            dx = abs(x)-.049
            dy = y-EYE+.002
            fan = np.clip(dx/.005,0,1)*np.exp(-((dx/.016)**2+(dy/.012)**2))
            for slope in (-.60,-.14,.38):
                delta -= .00021*forward*fan*np.exp(-((dy-slope*dx)/.00145)**2)
            along = np.clip((EYE-.030-y)/.052,0,1)
            arc = .017+.024*along-.005*along**2
            delta -= .00029*forward*np.sin(math.pi*along)**2*np.exp(-((abs(x)-arc)/.0026)**2)
            for side in "lr":
                wrist = fit.bones["hand_"+side]
                axis = unit(fit.bones["lowerarm_"+side]-wrist)
                rel = co[:,[0,2,1]]*[1,1,-1]-wrist
                t = rel@axis
                radial = rel-t[:,None]*axis
                theta = np.arctan2(radial@frame(axis)[0],radial@frame(axis)[1])
                delta += .00065*np.exp(-((t-.087)/.081)**2)*(np.linalg.norm(radial,axis=1)<.066)*np.cos(5*theta+4*t)
        elif name=="Outfit_ShirtAndTee":
            # Tension radiates from the shoulder seam and the armhole.
            # Suppress wrinkles across the pocket flaps and central placket.
            ax = abs(x)
            pocket = np.clip((.071-abs(y-POCKET_Y))/.012,0,1)*np.clip((.13-ax)/.015,0,1)
            front = np.clip((depth-.02)/.05,0,1)
            free = np.clip((ax-.014)/.018,0,1)*(1-pocket*front)
            chest = np.exp(-((ax-.144)/.078)**2-((y-1.409)/.085)**2)
            delta = .00095*free*chest*np.sin(146*y-74*ax+2*np.sin(24*ax)+17*depth)
            shoulder = np.exp(-((ax-.211)/.064)**2-((y-1.491)/.05)**2)
            delta += .00086*shoulder*np.sin(160*ax+76*y+39*depth)
            waist = np.exp(-((y-1.118)/.062)**2)
            delta += .00122*waist*free*np.sin(132*x+67*depth+1.8*np.sin(37*y+11*x))
            # Compressed folds follow the elbow in rest space on either arm.
            for side in "lr":
                elbow = fit.bones["lowerarm_"+side]
                axis = unit(fit.bones["hand_"+side]-fit.bones["upperarm_"+side])
                rel = co[:,[0,2,1]]*[1,1,-1]-elbow
                t = rel@axis
                band = np.exp(-((t+.016)/.060)**2)*np.clip((.15-np.linalg.norm(rel,axis=1))/.045,0,1)
                delta += .00132*band*np.sin(199*t+37*depth+1.2*np.cos(45*x))
            delta = np.clip(delta,-.0017,.0017)
        elif name=="Outfit_Boots":
            delta = .00075*np.sin(245*depth+45*x)*np.exp(-((depth-.119)/.027)**2-((y-.096)/.022)**2)
        else:
            delta = .0012*np.sin(84*x+26*depth+np.sin(31*y))*np.exp(-((y-1.125)/.106)**2)
            delta += .0011*np.sin(115*y+30*x)*np.exp(-((y-.83)/.12)**2)
        co += normals*delta[:,None]
        mesh.vertices.foreach_set("co",co.ravel())
    return apply


def face_parts(fit):
    body,_ = P.create_blender_mesh_obj("Body",fit.skin,fit.uv,fit.faces,fit.weights,fit.arm,
        [fit.metres(d,True) for d in (fit.blink,fit.smile)],["eyes_closed","smile_warm"],
        allowed_verts=fit.body,face_keep_fn=fit.exposed)
    def proxy(name,path,blink=False):
        v,uv,faces,_,moves = fit.proxy(path,blink)
        if name=="Eyes":
            faces = [p for p in faces if not all(uv[t,0]>.85 and uv[t,1]<.15 for _,t in p)]
        obj,_ = P.create_blender_mesh_obj(name,v,uv,faces,[[("head",1.)]]*len(v),fit.arm,
            [fit.metres(moves[0],True)] if blink else None,["eyes_closed"] if blink else None,
            normal_push_m=0 if name=="Eyes" else .00055)
        return obj
    eyes = proxy("Eyes","eyes/high-poly/high-poly")
    yy,xx = np.indices((1024,1024),np.float32)
    alb = np.full((1024,1024,3),rgb("DDD8D0"),np.float32)
    for cx,cy in ((723.3,302.8),(300.3,718.3)):
        r = np.hypot(xx-cx,yy-cy)
        t = np.arctan2(yy-cy,xx-cx)
        iris = np.where((r<116)[:,:,None],rgb("685234")*(1+.13*np.sin(81*t+.05*r)+.08*np.cos(139*t))[:,:,None],alb)
        for mask,col in ((np.exp(-((r-46)/12)**2),"8C6F3F"),(np.exp(-((r-111)/7)**2),"221D18"),
                         (np.clip((33-r)/3,0,1),"0F0E0D")):
            iris += mask[:,:,None]*(rgb(col)-iris)
        upper = np.clip((cy-yy-21)/96,0,1)*np.clip((270-r)/70,0,1)
        alb = iris*(1-.32*upper)[:,:,None]
    bsdf = maps(eyes,alb,rough=.03)
    bsdf.inputs["Coat Weight"].default_value = .92
    bsdf.inputs["Coat Roughness"].default_value = .025
    for name,path in (("Eyebrows","eyebrows/eyebrow008/eyebrow008"),("Eyelashes","eyelashes/eyelashes01/eyelashes01")):
        lash = name=="Eyelashes"
        obj = proxy(name,path,lash)
        arr = P.load_zip_image_rgba(fit.assets,path+".png",(512,512))
        if lash:
            arr[:,:,:3] = rgb("36322E")
            arr[:,:,3] *= .70
        else:
            grain = P.smooth_noise_2d(np.random.default_rng(21),512,155)
            silver = np.clip((grain-.14)*3,0,1)
            arr[:,:,:3] = rgb("3D3935")+silver[:,:,None]*(rgb("8F8B85")-rgb("3D3935"))
            # Increase coverage of existing brow hairs without hardening
            # the transparent border of the fitted eyebrow008 cards.
            arr[:,:,3] = 1-(1-arr[:,:,3])**1.85
        maps(obj,arr,rough=.64 if lash else .72,alpha=True)
    return body


def hair_maps(hair):
    rng = np.random.default_rng(193)
    layers = []
    for fringe in (False,True):
        y,x = np.indices((1024,1024),np.float32)
        v = 1-y/1023.
        # Sweep away from a shallow part without cutting a line through
        # the opaque underlayer. Vary the silver fraction within each lock.
        t = (x-512)*TAU/1024
        temple = np.exp(-((abs(t)-1.26)/.44)**2)*(1-v)
        bend = 21 if fringe else 74
        flow = np.sin(1.9*v)*np.exp(-(t/1.65)**4)
        part = x-454-19*v
        phase = x-bend*flow*np.tanh(part/108)+3*np.sin(6*v+x*.038)
        index = np.floor(phase).astype(np.int32)%1024
        seed = rng.random(1024).astype(np.float32)[index]
        locks = rng.random(128).astype(np.float32)[index//8]
        density = .34+.19*temple+.19*(locks-.5)
        silver = seed < density
        tone = .84+.08*np.sin(phase*2.8)+.09*v+.06*np.sin(.13*phase)
        tone *= 1-.15*np.exp(-(part/14)**2)*(1-v)
        color = np.where(silver[:,:,None],rgb("B4B0A8"),rgb("363330"))*tone[:,:,None]
        # Root coverage varies independently of strand pigment. Maintain
        # continuous coverage past the first few millimetres of hairline.
        jitter = rng.random(1024).astype(np.float32)[index]
        alpha = np.clip((v-.017*jitter)/.053,0,1)
        alpha = alpha*alpha*(3-2*alpha)
        if fringe:
            alpha *= .68*np.clip((.69+.27*jitter-v)*5,0,1)*np.sin(math.pi*x/1024)**.8
        albedo = np.dstack([color,alpha])
        orm = np.dstack([.83+.17*v,.66-.09*silver,np.zeros_like(v)])
        layers.append((albedo,P.height_to_normal_01(tone,1.7),orm))
    maps(hair,*(np.concatenate(pair,axis=1) for pair in zip(*layers)),strength=.72,alpha=True)


FPS = 30
# Clip specs: name -> (fallback_duration_s, is_looping, strip_horizontal_root)
CLIPS = {
    "idle_standing": (4.8, True, False),
    "explain_gesture": (3.8, True, False),
    "nod_approve": (1.6, False, False),
    "walk": (1.38, True, True),
    "walk_start": (1.6, False, True),
}
Q = P.quat_from_euler_xyz
mul, rotate, inv = P.quat_mul, P.quat_rotate_vec, P.quat_conj


def _mat3_to_xyzw(m):
    q = P.Matrix(np.asarray(m, dtype=np.float64).tolist()).to_quaternion()
    q.normalize()
    return np.array([q.x, q.y, q.z, q.w], dtype=np.float64)


def _ortho_frame(primary, secondary_hint):
    """Build a right-handed 3x3 orthonormal basis [e0, e1, e2] as columns."""
    e0 = unit(np.asarray(primary, dtype=np.float64))
    hint = np.asarray(secondary_hint, dtype=np.float64)
    e2 = np.cross(e0, hint)
    if np.linalg.norm(e2) < 1e-6:
        fallback = Z if abs(e0[2]) < 0.85 else X
        e2 = np.cross(e0, fallback)
    e2 = unit(e2)
    e1 = unit(np.cross(e2, e0))
    return np.column_stack([e0, e1, e2])


def mixamo_files():
    """Find Mixamo FBX clips, prioritizing 01_harlan/ and separating walk_start from walk."""
    if not TOYS.exists():
        return {clip: [] for clip in CLIPS}
    harlan_dir = TOYS / "01_harlan"
    preferred = sorted(p for p in harlan_dir.rglob("*") if p.suffix.lower() == ".fbx" and p.name.lower() != "x bot.fbx") if harlan_dir.exists() else []
    other = sorted(p for p in TOYS.rglob("*") if p.suffix.lower() == ".fbx" and p.name.lower() != "x bot.fbx" and p not in preferred)
    ordered = preferred + other

    def match(clip, p):
        s = p.stem.lower()
        if clip == "idle_standing":
            return "idle" in s
        if clip == "explain_gesture":
            return "talk" in s or "explain" in s
        if clip == "nod_approve":
            return "nod" in s
        if clip == "walk_start":
            return "walk" in s and "start" in s
        if clip == "walk":
            return "walk" in s and "start" not in s
        return False

    return {clip: [p for p in ordered if match(clip, p)] for clip in CLIPS}


# Full 52-bone Mixamo -> rig.game_engine mapping (pelvis, spine, head, arms, all 30 fingers, legs, feet)
MIXAMO_TO_GE = {
    "Hips": "pelvis",
    "Spine": "spine_01",
    "Spine1": "spine_02",
    "Spine2": "spine_03",
    "Neck": "neck_01",
    "Head": "head",
}
for _side, _pref in (("l", "Left"), ("r", "Right")):
    MIXAMO_TO_GE.update({
        f"{_pref}Shoulder": f"clavicle_{_side}",
        f"{_pref}Arm": f"upperarm_{_side}",
        f"{_pref}ForeArm": f"lowerarm_{_side}",
        f"{_pref}Hand": f"hand_{_side}",
        f"{_pref}UpLeg": f"thigh_{_side}",
        f"{_pref}Leg": f"calf_{_side}",
        f"{_pref}Foot": f"foot_{_side}",
        f"{_pref}ToeBase": f"ball_{_side}",
    })
    for _mf, _gf in (("Thumb", "thumb"), ("Index", "index"), ("Middle", "middle"), ("Ring", "ring"), ("Pinky", "pinky")):
        for _idx in (1, 2, 3):
            MIXAMO_TO_GE[f"{_pref}Hand{_mf}{_idx}"] = f"{_gf}_0{_idx}_{_side}"


def _build_rest_alignment(fit, mbones_g):
    """Compute per-bone A_to_T (3x3 Godot-space rotation) mapping Harlan's A-pose
    anatomical rest segments cleanly onto Mixamo X Bot's T-pose rest segments."""
    hb = fit.bones
    a_to_t = {b: np.eye(3, dtype=np.float64) for b in fit.order}

    for side in ("l", "r"):
        pref = "Left" if side == "l" else "Right"
        # Legs: align MPFB2's ~5 deg A-pose splay to Mixamo's straight vertical legs
        for tgt_b, tgt_c, src_b, src_c in (
            (f"thigh_{side}", f"calf_{side}", f"{pref}UpLeg", f"{pref}Leg"),
            (f"calf_{side}", f"foot_{side}", f"{pref}Leg", f"{pref}Foot"),
        ):
            f_tgt = _ortho_frame(hb[tgt_c] - hb[tgt_b], X)
            f_src = _ortho_frame(mbones_g[src_c] - mbones_g[src_b], X)
            a_to_t[tgt_b] = f_src @ f_tgt.T

        # Upperarms: lift MPFB2's ~48 deg downward A-pose arm to Mixamo's horizontal T-pose
        f_ua_tgt = _ortho_frame(hb[f"lowerarm_{side}"] - hb[f"upperarm_{side}"], -Z)
        f_ua_src = _ortho_frame(mbones_g[f"{pref}ForeArm"] - mbones_g[f"{pref}Arm"], -Z)
        a_to_t[f"upperarm_{side}"] = f_ua_src @ f_ua_tgt.T

        # Forearm & Hand: unbend MPFB2's forward-bent rest elbow and align palm/knuckle normal
        h_across_tgt = unit(hb[f"index_01_{side}"] - hb[f"pinky_01_{side}"])
        h_across_src = unit(mbones_g[f"{pref}HandIndex1"] - mbones_g[f"{pref}HandPinky1"])

        f_la_tgt = _ortho_frame(hb[f"hand_{side}"] - hb[f"lowerarm_{side}"], h_across_tgt)
        f_la_src = _ortho_frame(mbones_g[f"{pref}Hand"] - mbones_g[f"{pref}ForeArm"], h_across_src)
        a_to_t[f"lowerarm_{side}"] = f_la_src @ f_la_tgt.T

        f_hd_tgt = _ortho_frame(hb[f"middle_01_{side}"] - hb[f"hand_{side}"], h_across_tgt)
        f_hd_src = _ortho_frame(mbones_g[f"{pref}HandMiddle1"] - mbones_g[f"{pref}Hand"], h_across_src)
        a_to_t[f"hand_{side}"] = f_hd_src @ f_hd_tgt.T

        # All 15 fingers per hand: align each phalanx segment using knuckle line (or hand normal for thumb)
        for mf, gf in (("Thumb", "thumb"), ("Index", "index"), ("Middle", "middle"), ("Ring", "ring"), ("Pinky", "pinky")):
            hint_tgt = -Y if gf == "thumb" else h_across_tgt
            hint_src = -Y if gf == "thumb" else h_across_src
            for idx in (1, 2, 3):
                tb = f"{gf}_0{idx}_{side}"
                sb = f"{pref}Hand{mf}{idx}"
                if idx < 3:
                    v_tgt = hb[f"{gf}_0{idx+1}_{side}"] - hb[tb]
                    v_src = mbones_g[f"{pref}Hand{mf}{idx+1}"] - mbones_g[sb]
                else:
                    v_tgt = hb[tb] - hb[f"{gf}_0{idx-1}_{side}"]
                    v_src = mbones_g[sb] - mbones_g[f"{pref}Hand{mf}{idx-1}"]
                ft = _ortho_frame(v_tgt, hint_tgt)
                fs = _ortho_frame(v_src, hint_src)
                a_to_t[tb] = fs @ ft.T

    return a_to_t


def retarget_mixamo_fullbody(path, fit, is_looping, strip_horizontal_root):
    """Faithful full-body 52-bone Mixamo -> rig.game_engine world-space retargeter.
    Preserves Samuel's exact native Mixamo timing, speed, weight, leg/hip/arm/finger arcs.
    """
    scene = bpy.context.scene
    before, actions = set(bpy.data.objects), set(bpy.data.actions)
    saved = scene.frame_start, scene.frame_end, scene.render.fps, scene.render.fps_base
    try:
        bpy.ops.import_scene.fbx(filepath=str(path), use_anim=True, automatic_bone_orientation=False)
        source = next(
            o for o in set(bpy.data.objects) - before
            if o.type == "ARMATURE" and o.animation_data and o.animation_data.action
        )
        start_f = int(round(source.animation_data.action.frame_range[0]))
        end_f = int(round(source.animation_data.action.frame_range[1]))
        if end_f <= start_f:
            raise ValueError("no animated frame range")
        src_fps = float(scene.render.fps) / float(scene.render.fps_base)

        # Mixamo world (Blender Z-up, facing -Y, left +X) -> Godot space (+X right, +Y up, -Z fwd)
        # Proper right-handed rotation (det = +1): (-x_m, +z_m, +y_m)
        R_m2g = np.array([[-1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, 1.0, 0.0]], dtype=np.float64)
        wm = source.matrix_world
        wm3 = np.array(wm.to_3x3().normalized(), dtype=np.float64)

        def mix_pt_g(v_local):
            w = wm @ v_local
            return np.array([-w.x, w.z, w.y], dtype=np.float64)

        pbones = {b.name.split(":")[-1].removeprefix("mixamorig"): b for b in source.pose.bones}
        dbones = {b.name.split(":")[-1].removeprefix("mixamorig"): b for b in source.data.bones}
        mbones_g = {k: mix_pt_g(b.head_local) for k, b in dbones.items()}

        # Exact rest global rotations of Mixamo bones in Godot space
        r_src_rest_inv = {}
        for mn, ge_name in MIXAMO_TO_GE.items():
            if mn in dbones:
                m_loc = np.array(dbones[mn].matrix_local.to_3x3().normalized(), dtype=np.float64)
                r_rest_g = R_m2g @ wm3 @ m_loc
                r_src_rest_inv[ge_name] = r_rest_g.T

        a_to_t = _build_rest_alignment(fit, mbones_g)
        hips_rest_g = mbones_g["Hips"]
        leg_scale = float(fit.bones["pelvis"][1] / max(hips_rest_g[1], 0.2))

        frame_list = list(range(start_f, end_f + 1))
        frames_rot = []
        raw_hips = []
        for f in frame_list:
            scene.frame_set(f)
            bpy.context.view_layer.update()
            # Global target rotation matrix for every mapped bone
            g_rot = {"Root": np.eye(3, dtype=np.float64)}
            for mn, ge_name in MIXAMO_TO_GE.items():
                if mn in pbones and ge_name in r_src_rest_inv:
                    m_pose = np.array(pbones[mn].matrix.to_3x3().normalized(), dtype=np.float64)
                    r_pose_g = R_m2g @ wm3 @ m_pose
                    d_src = r_pose_g @ r_src_rest_inv[ge_name]
                    g_rot[ge_name] = d_src @ a_to_t[ge_name]

            # Convert global target rotations to parent-local quaternions (identity-rest rig)
            local_rot = {"Root": P.quat_identity()}
            for b in fit.order:
                if b == "Root":
                    continue
                parent = fit.parents[b]
                g_cur = g_rot.get(b, g_rot.get(parent, np.eye(3)))
                g_par = g_rot.get(parent, np.eye(3))
                r_loc = g_par.T @ g_cur
                local_rot[b] = _mat3_to_xyzw(r_loc)
            frames_rot.append(local_rot)
            raw_hips.append(mix_pt_g(pbones["Hips"].head))

        raw_hips = np.array(raw_hips, dtype=np.float64)
        deltas = (raw_hips - hips_rest_g) * leg_scale

        # Keep In-Place horizontal root cleanly centered/detrended for locomotion clips
        if strip_horizontal_root:
            n = len(deltas)
            t_lin = np.linspace(0.0, 1.0, n)
            # Remove linear forward/lateral drift so Godot CharacterBody3D drives translation,
            # while keeping natural lateral hip sway & vertical bounce 100% intact!
            if abs(deltas[-1, 2] - deltas[0, 2]) > 0.15 or abs(deltas[-1, 0] - deltas[0, 0]) > 0.15:
                # Smooth velocity-proportional detrend via linear fit on Z (and mean-center X)
                z_trend = deltas[0, 2] + (deltas[-1, 2] - deltas[0, 2]) * t_lin
                deltas[:, 2] -= z_trend
                # Clamp residual forward excursion gently so walk_start stays cleanly in-place
                deltas[:, 2] *= 0.25
                deltas[:, 0] -= deltas[0, 0]
            else:
                deltas[:, 0] -= np.mean(deltas[:, 0])
                deltas[:, 2] -= np.mean(deltas[:, 2])
        else:
            # Stationary clips: anchor horizontal start gently near origin while preserving weight shift
            deltas[:, 0] -= np.mean(deltas[:, 0])
            deltas[:, 2] -= np.mean(deltas[:, 2])

        # For looping clips, gently close any tiny end-frame seam across the final 4 frames
        if is_looping and len(frames_rot) > 8:
            seam = min(4, len(frames_rot) // 8)
            for k in range(seam):
                alpha = float(k + 1) / float(seam)
                idx = len(frames_rot) - seam + k
                for b in fit.order:
                    frames_rot[idx][b] = blend(frames_rot[idx][b], frames_rot[0][b], alpha)
                deltas[idx] = deltas[idx] * (1.0 - alpha) + deltas[0] * alpha

        duration_s = float(len(frame_list) - 1) / src_fps
        return {
            "fps": src_fps,
            "frames_rot": frames_rot,
            "deltas": deltas,
            "duration": duration_s,
            "source_name": path.name,
        }
    finally:
        for obj in set(bpy.data.objects) - before:
            bpy.data.objects.remove(obj, do_unlink=True)
        for act in set(bpy.data.actions) - actions:
            bpy.data.actions.remove(act)
        scene.frame_start, scene.frame_end, scene.render.fps, scene.render.fps_base = saved
        scene.frame_set(1)


def sample_motion(files, fit):
    motion = {}
    for clip, paths in files.items():
        _, is_looping, strip_root = CLIPS[clip]
        for path in paths:
            try:
                motion[clip] = retarget_mixamo_fullbody(path, fit, is_looping, strip_root)
                m = motion[clip]
                print(
                    f"[Mixamo] {clip:16s}: FULL-BODY retarget {path.name} "
                    f"({len(m['frames_rot'])-1} frames @ {m['fps']:.0f} fps = {m['duration']:.3f}s)"
                )
                break
            except Exception as exc:
                print(f"[Mixamo] {path}: {exc!r}")
        else:
            print(f"[Mixamo] {clip:16s}: no usable FBX, procedural IK fallback")
    return motion


def blend(q,r,t):
    return unit(q*(1-t)+r*(t if np.dot(q,r)>=0 else -t))


def present_palm(fk,rot,delta,amount):
    """Supinate the forearm around the elbow-wrist line, keeping the IK target."""
    world = fk.eval_global(rot,delta)
    elbow,forearm = world["lowerarm_r"]
    wrist,hand = world["hand_r"]
    axis = unit(wrist-elbow)
    bones = fk.bone_pos
    long = bones["middle_01_r"]-bones["hand_r"]
    across = bones["index_01_r"]-bones["pinky_01_r"]
    normal = rotate(hand,unit(np.cross(across,long)))
    def plane(a):
        return unit(a-axis*(axis@a))
    start,finish = plane(normal),plane(Y-.45*X-.15*Z)
    angle = math.atan2(axis@np.cross(start,finish),start@finish)
    spin = P.quat_from_axis_angle(axis,amount*angle)
    rot["lowerarm_r"] = mul(inv(world["upperarm_r"][1]),mul(spin,forearm))


def solve_legs(fk,rot,delta,phase,walking):
    """Two-link IK with a rolling, rigid last. Solve common hip height against
    both reaches before solving either knee. All sole vertices participate.
    """
    hips = fk.eval_global(rot,delta)
    step = CLIPS["walk"][0]*.98
    targets = {}
    drop = 0.
    for side,sign in (("l",-1),("r",1)):
        foot = "foot_"+side
        rest = fk.bone_pos[foot]
        pitch,lift = 0.,0.
        if walking:
            t = (phase+(.5 if sign>0 else 0))%1.
            stance = .55
            if t<=stance:
                travel = step*(t-stance*.5)
                pitch = 9*max(0,1-t/.115)**2-23*max(0,(t-.36)/.19)**2
            else:
                p = (t-stance)/(1-stance)
                # Cubic return matching ground velocity at both ends.
                travel = step*(stance/2+(1-stance)*p-p*p*(3-2*p))
                pitch = -23+32*p*p*(3-2*p)-7*math.sin(TAU*p)
                lift = (.071 if sign<0 else .065)*math.sin(math.pi*p)**2
            yaw = -sign*(5 if sign<0 else 7)
            target = np.array([sign*.097,0.,travel])
        else:
            yaw = 4 if sign<0 else -12
            target = np.array([sign*.135,0.,.016 if sign<0 else -.046])
        rotation = mul(Q(0,yaw,0),Q(pitch,0,0))
        pts = fk.sole_samples[foot]
        basis = np.column_stack([rotate(rotation,a) for a in (X,Y,Z)])
        rel = pts@basis.T
        target[1] = lift-rel[:,1].min()
        # Compensate for foot roll about the heel or toe.
        pivot = pts[np.argmax(pts[:,2]) if pitch>0 else np.argmin(pts[:,2])]
        shift = rotate(Q(0,yaw,0),pivot)-rotate(rotation,pivot)
        target += shift*[1,0,1]
        hip = hips["thigh_"+side][0]
        length = sum(np.linalg.norm(fk.bone_local_t[k+side]) for k in ("calf_","foot_"))
        reach = length-(.0025 if sign<0 else .0055)
        horizontal = (target-hip)*[1,0,1]
        drop = max(drop,hip[1]-target[1]-math.sqrt(max(.001,reach**2-horizontal@horizontal)))
        targets[side] = (target,rotation,hip)
    delta[1] -= drop
    for side,(target,rotation,hip) in targets.items():
        hip = hip-Y*drop
        thigh,calf,foot = (b+"_"+side for b in ("thigh","calf","foot"))
        a,b = fk.bone_local_t[calf],fk.bone_local_t[foot]
        direction = unit(target-hip)
        distance = np.linalg.norm(target-hip)
        projection = (a@a-b@b+distance**2)/(2*distance)
        pole = rotate(rotation,-Z)
        pole = unit(pole-direction*np.dot(direction,pole))
        knee = hip+projection*direction+math.sqrt(max(0,a@a-projection**2))*pole
        upper = P.quat_from_two_vectors(a,knee-hip)
        lower = P.quat_from_two_vectors(b,target-knee)
        rot[thigh] = mul(inv(rot["pelvis"]),upper)
        rot[calf] = mul(inv(upper),lower)
        rot[foot] = mul(inv(lower),rotation)


def pose(fk,name,u,motion):
    walking = name=="walk"
    wave = TAU*u
    breath = math.sin(wave)+.13*math.sin(2*wave-.5)
    sway = math.sin(wave+.56)
    gesture = float(name=="explain_gesture")
    approve = math.sin(math.pi*u)**2 if name=="nod_approve" else 0.
    nod = -15*(math.exp(-((u-.29)/.10)**2)+.68*math.exp(-((u-.65)/.11)**2)) if approve else 0.
    stride = math.cos(wave-.08)
    yaw = -5.8*stride if walking else -4+1.1*sway
    roll = 1.7*math.sin(wave) if walking else -1.8+.30*sway
    delta = np.array([-.028*math.sin(wave) if walking else -.031+.004*sway,
                      -.038-.028*math.cos(2*wave+.35) if walking else -.009,
                      -.018 if walking else 0.])
    rot = {"pelvis":Q(-1 if walking else 0,yaw,roll),
           "spine_01":Q(.5,-.48*yaw,-.50*roll),
           "spine_02":Q(-1.1+.84*breath+1.4*approve,-.48*yaw+gesture*2*sway,-.30*roll),
           "spine_03":Q(.75*breath+approve,-.45*yaw+gesture*2.6*breath,-.25*roll),
           "neck_01":Q(.35*nod-.42*breath,.71*sway,.24),
           "head":Q(-1+.65*nod+gesture*1.3*sway,1.1*sway,1+.4*breath),
           "clavicle_l":Q(0,0,1-.65*breath),
           "clavicle_r":Q(0,-2*gesture,-3+.65*breath+2*approve+gesture*sway)}
    def overlay(key,weight):
        if key in motion:
            q = motion[key]
            angle = 2*math.acos(np.clip(q[3],-1,1))
            rot[key] = mul(blend(P.quat_identity(),q,min(weight,.19/max(angle,.001))),rot[key])
    for key in list(rot):
        overlay(key,.48)
    solve_legs(fk,rot,delta,u,walking)
    for sign,side in ((-1,"l"),(1,"r")):
        pole = np.array([sign*.68,-.42,.74])
        if side=="l" and not walking:
            # Godot applies this hand-local offset before gravity levelling.
            target = np.array([-.237+.003*sway,1.115+.004*breath,-.252])
            fk.solve_arm_ik(rot,delta,side,target,pole)
            forearm = fk.eval_global(rot,delta)["lowerarm_l"][1]
            rot["hand_l"] = mul(inv(forearm),HOLD_ROTATION)
            # MPFB already models curved phalanges. Add only the residual flexion
            # needed around the barrel, leaving the thumb across the top.
            P.set_finger_curl(rot,side,.12,thumb_oppose=.06)
            continue
        swing = -sign*math.cos(wave-.18) if walking else .025*sway
        amount = gesture+approve*.73
        rest = np.array([sign*.286+delta[0],.972+.045*swing*swing,-.056+.164*swing])
        lift = np.array([.265+.046*sway,1.22+.041*math.sin(2*wave-.9),-.325-.048*breath])
        target = rest+(lift-rest)*amount
        fk.solve_arm_ik(rot,delta,side,target,pole,(-6*amount,-sign*6,sign*3))
        if side=="r" and amount>0:
            present_palm(fk,rot,delta,amount)
        P.set_finger_curl(rot,side,.32+.04*breath-.19*amount,spread=2.5*amount,thumb_oppose=.32)
        for bone in ("upperarm_","lowerarm_","hand_"):
            overlay(bone+side,.28 if walking else .42)
    return rot,delta


def animate(fit, boots, motion):
    points = np.array(boots.vertices)
    fk = P.SkeletonFK(fit.order, fit.parents, fit.bones, fit.skin, points, boots.weights)
    # Measure complete rigid boot last + toe ball samples for exact floor grounding
    fk.sole_samples = {"foot_" + s: points[np.array(boots.bindings) == "foot_" + s] - fit.bones["foot_" + s] for s in "lr"}
    arm = fit.arm
    scene = bpy.context.scene
    scene.render.fps, scene.render.fps_base = FPS, 1.0
    anim = arm.animation_data_create()
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"

    idle_frames = round(FPS * CLIPS["idle_standing"][0])
    if "idle_standing" in motion:
        idle_frames = len(motion["idle_standing"]["frames_rot"]) - 1
    scene.frame_start, scene.frame_end = 1, 1 + idle_frames

    for name, (fallback_dur, is_looping, _) in CLIPS.items():
        action = bpy.data.actions.new(name)
        anim.action = action
        prev = {}
        heights = []

        if name in motion:
            m = motion[name]
            frames_rot = m["frames_rot"]
            deltas = m["deltas"]
            count = len(frames_rot) - 1
            duration = m["duration"]
            for i in range(count + 1):
                rot = frames_rot[i]
                delta = deltas[i].copy()
                # Exact boot-sole floor grounding at every frame without flattening natural hip bounce!
                glob = fk.eval_global(rot, delta)
                min_sole = min(
                    pos[1] + (fk.sole_samples[key] @ rotate(inv(q), Y)).min()
                    for key, (pos, q) in glob.items() if key in fk.sole_samples
                )
                delta[1] -= min_sole
                glob_g = fk.eval_global(rot, delta)
                heights.append(min(
                    pos[1] + (fk.sole_samples[key] @ rotate(inv(q), Y)).min()
                    for key, (pos, q) in glob_g.items() if key in fk.sole_samples
                ))
                pelvis = arm.pose.bones["pelvis"]
                pelvis.location = tuple(delta)
                pelvis.keyframe_insert("location", frame=i + 1)
                for bone in fit.order:
                    q = rot.get(bone, P.quat_identity())
                    if bone in prev and prev[bone] @ q < 0:
                        q = -q
                    prev[bone] = q
                    pb = arm.pose.bones[bone]
                    pb.rotation_quaternion = tuple(q[[3, 0, 1, 2]])
                    pb.keyframe_insert("rotation_quaternion", frame=i + 1)
        else:
            duration = fallback_dur
            count = round(duration * FPS)
            proc_name = "walk" if name == "walk_start" else name
            for i in range(count + 1):
                t = 0 if i == count and is_looping else i
                rot, delta = pose(fk, proc_name, t / count, {})
                glob = fk.eval_global(rot, delta)
                heights.append(min(
                    pos[1] + (fk.sole_samples[key] @ rotate(inv(q), Y)).min()
                    for key, (pos, q) in glob.items() if key in fk.sole_samples
                ))
                pelvis = arm.pose.bones["pelvis"]
                pelvis.location = tuple(delta)
                pelvis.keyframe_insert("location", frame=i + 1)
                for bone in fit.order:
                    q = rot.get(bone, P.quat_identity())
                    if bone in prev and prev[bone] @ q < 0:
                        q = -q
                    prev[bone] = q
                    pb = arm.pose.bones[bone]
                    pb.rotation_quaternion = tuple(q[[3, 0, 1, 2]])
                    pb.keyframe_insert("rotation_quaternion", frame=i + 1)

        if not np.allclose(heights, 0, atol=0.0005):
            raise ValueError(f"{name} failed sole contact: {min(heights)}..{max(heights)}")
        anim.action = None
        track = anim.nla_tracks.new()
        track.name = name
        track.mute = name != "idle_standing"
        strip = track.strips.new(name, 1, action)
        strip.extrapolation = "NOTHING"
        src_tag = motion[name]["source_name"] if name in motion else "procedural"
        print(f"[NLA] {name:16s} {duration:5.3f}s ({count:3d}f, {src_tag}), contact {min(heights)*1000:.3f}..{max(heights)*1000:.3f} mm")
    scene.frame_set(1)


MESHES = {"Body","Eyes","Eyebrows","Eyelashes","Hair","Spectacles","SpectaclesLenses",
          "Outfit_ShirtAndTee","Outfit_Chinos","Outfit_Boots","FieldAccessories"}


def check_scene():
    objects = [o for o in bpy.context.scene.objects if o.type=="MESH"]
    total = 0
    for obj in objects:
        mesh = obj.data
        mesh.calc_loop_triangles()
        count = len(mesh.loop_triangles)
        total += count
        print(f"[Mesh] {obj.name:22} {count:5d} triangles")
        if len(mesh.materials)!=1 or not mesh.uv_layers.active:
            raise ValueError(f"{obj.name} requires one material and a UV map")
        mesh.calc_tangents(uvmap=mesh.uv_layers.active.name)
        mesh.free_tangents()
    if {o.name for o in objects}!=MESHES or len(objects)!=11 or not 18000<=total<=43000:
        raise ValueError(f"Mesh budget failure: {total} triangles, {[o.name for o in objects]}")
    height = max(v.co.z for o in objects for v in o.data.vertices)
    if abs(height-HEIGHT)>.0001:
        raise ValueError(f"Unexpected rest height {height}")
    print(f"[Budget] {total} triangles, {len(objects)} surfaces, height {height:.4f}")


def check_glb(path,fit):
    with path.open("rb") as file:
        magic,version,length,size,kind = struct.unpack("<4sIII4s",file.read(20))
        if magic!=b"glTF" or kind!=b"JSON" or version!=2 or length!=path.stat().st_size:
            raise ValueError("Invalid GLB header")
        doc = json.loads(file.read(size))
    nodes = doc["nodes"]
    joints = [nodes[i] for i in doc["skins"][0]["joints"]]
    if {j["name"] for j in joints}!=set(fit.order):
        raise ValueError("Export changed game_engine joints")
    for j in joints:
        if np.linalg.norm(j.get("rotation",[0,0,0,1])[:3])>.0001:
            raise ValueError(f"Non-identity rest rotation: {j['name']}")
    clips = {a["name"] for a in doc.get("animations",[])}
    if clips!=set(CLIPS):
        raise ValueError(f"Unexpected exported tracks {clips}")
    meshes = {node["name"]:doc["meshes"][node["mesh"]] for node in nodes if "mesh" in node}
    surfaces = [p for mesh in meshes.values() for p in mesh["primitives"]]
    tris = sum(doc["accessors"][p["indices"]]["count"]//3 for p in surfaces)
    if set(meshes)!=MESHES or len(surfaces)!=11 or not 18000<=tris<=43000:
        raise ValueError(f"GLB budget failure: {tris} tris, {len(surfaces)} surfaces {list(meshes)}")
    for name,expected in (("Body",["eyes_closed","smile_warm"]),("Eyelashes",["eyes_closed"])):
        if meshes[name].get("extras",{}).get("targetNames")!=expected:
            raise ValueError(f"Lost {name} blend shapes")
    print(f"[GLB] {tris} tris, {len(surfaces)} surfaces, {len(joints)} joints, {sorted(clips)}")


def build_harlan_reeves_stage3():
    files = mixamo_files()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scans = {key: scan(key) for key in SCAN_REPEATS}
    with zipfile.ZipFile(P.ASSETS_ZIP) as assets:
        fit = Fit(assets)
        motion = sample_motion(files, fit)
        body = face_parts(fit)
        hair_maps(groom(fit))
        shirt,pants,shoes = [Pattern("Outfit_"+s) for s in ("ShirtAndTee","Chinos","Boots")]
        frame_mesh,lenses,kit = [Pattern(s) for s in ("Spectacles","SpectaclesLenses","FieldAccessories")]
        torso(shirt,fit)
        chinos(pants,fit)
        boots(shoes,fit)
        spectacles(frame_mesh,lenses,fit)
        accessories(kit,fit)
        clothes = (shirt,pants,shoes)
        for g in (*clothes,frame_mesh,lenses,kit):
            g.build(fit)
        surface_maps(kit,scans)
        surface_maps(frame_mesh,scans)
        glass = P.make_pbr_material("Mat_SpectaclesLenses",base_color=(.06,.12,.12,1),roughness=.02,
                                    metallic=.04,double_sided=True)
        bsdf = next(n for n in glass.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
        bsdf.inputs["Alpha"].default_value = .04
        bsdf.inputs["Coat Weight"].default_value = 1.
        bsdf.inputs["Coat Roughness"].default_value = .02
        glass.surface_render_method = "BLENDED"
        lenses.obj.data.materials.append(glass)
        occluders = [o for o in bpy.context.scene.objects if o.type=="MESH" and o!=lenses.obj]
        for piece in (None,*clothes):
            obj = body if piece is None else piece.obj
            ao = P.bake_cycles_ao(obj,occluders,size=1024,samples=48,fixed_samples=True)
            normal = P.bake_cycles_high_to_low_normal(obj,sculpt(fit,obj.name),size=1024,
                         subsurf_levels=2,cage_extrusion=.004 if piece is None else .003)
            if piece is None:
                skin_maps(fit,body,ao,normal)
            else:
                surface_maps(piece,scans,ao,normal)
    check_scene()
    animate(fit,shoes,motion)
    blend = Path(P.OUT_BLEND_DIR)/"harlan_reeves.blend"
    glb = Path(P.OUT_GLB_DIR)/"harlan_reeves.glb"
    blend.parent.mkdir(parents=True,exist_ok=True)
    glb.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    bpy.ops.export_scene.gltf(filepath=str(glb),export_format="GLB",export_yup=True,
        export_apply=False,export_texcoords=True,export_normals=True,export_tangents=True,
        export_materials="EXPORT",export_image_format="AUTO",export_skins=True,export_def_bones=False,
        export_rest_position_armature=True,export_morph=True,export_morph_normal=False,
        export_animations=True,export_animation_mode="NLA_TRACKS",export_nla_strips=True,
        export_force_sampling=True,export_frame_range=False,export_anim_slide_to_zero=True,
        export_optimize_animation_size=True)
    check_glb(glb,fit)
    print(f"[Stage 3] Saved {blend} and {glb}")

