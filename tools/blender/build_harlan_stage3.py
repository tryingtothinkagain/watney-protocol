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
    # Age also moves the MPFB eye cubes used to set the entire rig's scale.
    "head/head-age-incr": .22, "head/head-rectangular": .38,
    "chin/chin-width-incr": .42, "chin/chin-prominent-incr": .17,
    "chin/chin-cleft-incr": .10, "mouth/mouth-laugh-lines-in": .42,
    "mouth/mouth-angles-up": .16, "nose/nose-point-width-incr": .14,
    "eyebrows/eyebrows-trans-down": .075,
    "torso/measure-shoulder-dist-incr": .14,
}
for side in "lr":
    DETAILS.update({f"cheek/{side}-cheek-bones-incr": .33,
                    f"eyes/{side}-eye-height1-decr": .11, f"eyes/{side}-eye-bag-incr": .24})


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
        refine_portrait(self)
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


def seal_lips(fit):
    """Mate the MPFB basemesh vermilion loops in Basis and at full smile.

    The upper border has twice the samples in the middle. Keep its intermediate
    vertices on the corresponding lower edges so interpolation stays closed.
    """
    upper = [474,473,472,471,470,5362,469,419,416,430,3733]
    inner = [520,521,522,514,515,5360,516,421,418,433,3732]
    lower = [523,517,518,475,438,443,3706]
    knots = [0,2,4,6,8,9,10]
    ids = np.array(sorted(fit.body))
    # Locate the opposite loop before applying any asymmetric expression.
    def mirror(i):
        d = fit.skin[ids]-fit.skin[i]*[-1,1,1]
        return ids[np.argmin(np.sum(d*d,axis=1))]
    loops = [(upper,lower,inner), tuple(list(map(mirror,row)) for row in (upper,lower,inner))]
    happy = fit.skin+fit.metres(fit.smile,True)
    for pose in (fit.skin,happy):
        for top,bottom,inside in loops:
            contact = .48*pose[np.array(top)[knots]]+.52*pose[bottom]
            line = np.column_stack([np.interp(np.arange(len(top)),knots,q) for q in contact.T])
            # Carry the inner return with the seam to prevent inversion at
            # the corners when the puller is at its full range.
            pose[inside] += .78*(line-pose[top])
            pose[bottom] = contact
            pose[top] = line
    fit.smile[:] = (happy-fit.skin)/[-fit.scale,fit.scale,-fit.scale]


def refine_portrait(fit):
    # Work only on skin, leaving all joint cubes and rest transforms intact.
    ids = np.array(sorted(fit.body))
    p = fit.skin[ids].copy()
    x,y,z = p.T
    ax = abs(x)
    h = y-EYE
    front = np.clip((-z-.048)/.054,0,1)
    def spot(cx,cy,w,r):
        return np.exp(-((ax-cx)/w)**2-((h-cy)/r)**2)

    # Broaden the mandibular angle and flatten the arc on either side of the chin.
    x += np.sign(x)*np.clip(ax/.018,0,1)*(
        .0043*spot(.051,-.085,.023,.026)*np.clip((-z+.006)/.05,0,1)
        +.0030*spot(.025,-.099,.019,.020)*front)
    # Confine the softer corner to the chin. The underside of the jaw
    # also supplies the vertical scale reference for MH clothing and eyes.
    chin = np.clip((.021-abs(h+.108))/.012,0,1)
    y -= (.0024-.0004*chin)*spot(.029,-.105,.017,.015)*front
    z -= front*(.0018*spot(.040,-.023,.019,.013)+.0013*spot(.025,.013,.021,.007))
    z -= front*.0015*spot(0,-.012,.010,.023)
    x += front*.00095*np.sign(x)*spot(.007,-.015,.005,.021)
    # Settle the lower lid, leave blink deltas and lash mapping together.
    y += front*.00055*spot(.031,-.006,.013,.004)
    y += front*(.0034*spot(.024,-.070,.013,.014)+.0013*spot(.038,-.047,.016,.023))
    # Widen each corner by 1.75 mm. Shape the vermilion before mating the
    # lip loops so the same soft closure survives the smile overlay.
    mouth = front*np.clip((.048-ax)/.019,0,1)*np.clip((.024-abs(h+.070))/.012,0,1)
    x += .00175*mouth*np.clip(x/.024,-1,1)
    y += .00085*mouth*spot(.024,-.068,.011,.010)
    lip_h = h+.070-.0033*np.clip(ax/.021,0,1)**1.7
    fullness = mouth*np.exp(-(ax/.021)**4-(lip_h/.008)**2)
    y += .00052*fullness*np.tanh(lip_h/.003)
    z -= .00072*fullness
    # Sternocleidomastoids run from behind the jaw to the clavicles.
    neck = np.clip((-z-.016)/.04,0,1)*np.exp(-((y-1.548)/.053)**4)
    tendon = ax-.016-.38*(y-1.49)
    z -= neck*(.0032*np.exp(-(tendon/.009)**2)+.0036*spot(0,-.142,.011,.014))
    # Make room beneath the crown for a domed groom at fixed eye and tip heights.
    y -= .009*np.clip((h-.061)/.047,0,1)**2
    fit.skin[ids] = p
    # One light pass over the lower chin rim, tapering to zero before the
    # mouth, neck and jaw angles. Average only connected skin neighbours.
    rim = .18*front*np.clip((.045-ax)/.014,0,1)*chin
    neighbours = {i:set() for i in ids[rim>0]}
    for poly in fit.faces:
        for j,(i,_) in enumerate(poly):
            if i in neighbours:
                neighbours[i].update((poly[j-1][0],poly[(j+1)%len(poly)][0]))
    for j in np.flatnonzero(rim):
        ring = sorted(neighbours[ids[j]] & fit.body)
        if ring:
            p[j] += rim[j]*(fit.skin[ring].mean(0)-p[j])
    fit.skin[ids] = p
    seal_lips(fit)
    # MH attachments are evaluated in decimetres. Propagate the local changes.
    fit.dm[ids] = (fit.skin[ids]-[0,.034,0])/[-fit.scale,fit.scale,-fit.scale]+[0,fit.floor,0]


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
    levels = [1.054,1.078,1.095,1.107,1.12,1.139,1.16,1.184,1.21,1.26,1.30,1.33,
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
                    # Gather loose cloth above the belt. Keep both the side
                    # seam and button placket fixed and relax below the pockets.
                    free = math.sin(math.pi*x/edge)**2
                    bias = sign*.46+(.75 if back else 0.)
                    gather = math.sin(132*x+1.3*math.sin(38*y+bias)+bias)
                    waist = math.exp(-((y-1.126)/.053)**2)
                    p[2] += (1 if back else -1)*free*waist*(.002+.0045*gather)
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
    """A fitted stand and a separate turn-down leaf sharing the roll line."""
    # Stations follow the front opening, shoulder arch and half back yoke.
    # Draw the stand in towards the neck, especially across the nape.
    half = np.array([
        [44,1514,-100],[55,1534,-84],[62,1546,-72],[68,1558,-59],
        [73,1569,-39],[76,1575,-16],[75,1573,3],[72,1569,18],
        [68,1566,28],[62,1564,35],[52,1563,41],[40,1562,45],
        [27,1562,48],[14,1562,50],[0,1562,51]],float)*.001
    def both(s):
        return np.vstack((s*[-1,1,1],s[-2::-1]))
    base = np.array(neckline[-1]+neckline[1][-2::-1])
    roll = both(half)
    radial = roll*[1,0,1]+.014*Z
    radial /= np.linalg.norm(radial,axis=1)[:,None]
    g.grid("sage",[base,.5*(base+roll)-.001*radial,roll],reverse=True,sewn=True)

    # The outer edge crosses the shoulder then falls to a point on the
    # front panel. The front four stations sit on the curved shirt surface.
    hem = [panel(x,y)-d*Z for x,y,d in ((.090,1.442,.005),(.098,1.454,.005),
           (.108,1.478,.006),(.118,1.508,.006))]
    hem.extend(np.array([[125,1540,-81],[128,1561,-35],[128,1562,-9],
                         [128,1557,20],[125,1544,49],[119,1525,68],
                         [99,1522,72],[76,1520,76],[51,1519,79],
                         [26,1519,80],[0,1519,81]])*.001)
    edge = both(np.array(hem))
    lip = roll+.008*radial+.002*Y
    rows = [roll,roll+.003*radial+.003*Y,lip]
    for u in (.13,.31,.52,.72,.89,1.):
        drape = (1-u)*lip+u*edge
        # Bow over the shoulder, with a soft convex fall down the chest.
        shoulder = np.exp(-((roll[:,2]+.011)/.041)**2)
        drape += math.sin(math.pi*u)*(.008*radial+.009*shoulder[:,None]*Y)
        for j in range(4):
            for i in (j,-1-j):
                x,y,z = drape[i]
                drape[i,2] = min(z,panel(x,y)[2]-.004)
        rows.append(drape)
    g.grid("sage",rows,reverse=True,sewn=True)
    # Turn the cut edge under and run one fine row of inset stitching.
    border = np.array([r[0] for r in rows[:-1]]+list(edge)+[r[-1] for r in rows[-2::-1]])
    inside = border.copy()
    inside[:,2] -= .0022*np.tanh((border[:,2]+.015)/.026)
    inside[:,1] -= .0015
    g.grid("sage",[border,inside],reverse=True,sewn=True)
    g.tube("thread",.74*edge+.26*rows[-2]+.00055*radial,.00053,4)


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
    for j in range(6,13):
        ring = rings[j]
        radial = ring-ring.mean(0)
        slack = .048*np.sin(2*phase+1.86*j+sign*.56)+.021*np.cos(3*phase-.94*j)
        ring += radial*slack[:,None]
    g.grid("sage",rings,wrap=True,reverse=sign<0,sewn=True)
    g.tube("thread",np.vstack([hole,hole[0]]),.00115,5)
    cuff = [section(elbow+t*(wrist-elbow),b,r) for t,r in
            ((.27,.052),(.28,.058),(.33,.059),(.35,.056),(.37,.058),(.46,.053),(.48,.051),(.48,.044),(.42,.044))]
    g.grid("sage",cuff,wrap=True,reverse=sign<0)
    g.grid("thread",[cuff[5],cuff[5]+b*.002],wrap=True,reverse=sign<0)


def refine_trousers(pts,uv,faces,weights):
    """Split the CC0 suit quads once. Share cloth edges across UV seams."""
    positions,bindings,coords,polys = [],[],[],[]
    ids = {}
    def point(corners):
        key = tuple(sorted(i for i,_ in corners))
        if key not in ids:
            ids[key] = len(positions)
            positions.append(pts[list(key)].mean(0))
            blend = defaultdict(float)
            for i in key:
                for bone,w in weights[i]:
                    blend[bone] += w
            top = sorted(blend.items(),key=lambda row:-row[1])[:4]
            total = sum(w for _,w in top)
            bindings.append([(b,w/total) for b,w in top])
        coords.append(uv[[t for _,t in corners]].mean(0))
        return ids[key],len(coords)-1
    for p in faces:
        middle = point(p)
        edges = [point([a,b]) for a,b in zip(p,p[1:]+p[:1])]
        for i,corner in enumerate(p):
            polys.append([point([corner]),edges[i],middle,edges[i-1]])
    return np.array(positions),np.array(coords),polys,bindings


def trouser_folds(fit,x,y,z):
    """Compression behind the knee, diagonal hip pulls and a stacked break."""
    knee = fit.bones["calf_l"][1]
    ankle = fit.bones["foot_l"][1]
    side = np.sign(x)
    axis = np.interp(y,[ankle,knee,.86],[abs(fit.bones["foot_l"][0]),abs(fit.bones["calf_l"][0]),.110])
    dx = abs(x)-axis
    dz = z+np.interp(y,[ankle,knee,.86],[.008,.025,.032])
    theta = np.arctan2(dz,dx)
    back = .5+.5*np.sin(theta)
    bias = .005*side+.009*np.sin(2*theta)
    k = y-knee+.32*dx+bias
    fold = (.0025+.0045*back)*np.exp(-(k/.088)**2)*np.sin(119*k+.8*np.sin(theta))
    fold += .0038*np.exp(-((y-.805)/.117)**2)*np.sin(75*y-33*dx+1.5*np.cos(theta))*(1-.65*back)
    fold += .0034*np.exp(-((y-.94)/.059)**2)*np.sin(116*y+49*dx+side)
    fold += .0025*np.cos(5*theta+4*y)*np.exp(-((y-.38)/.192)**2)
    stack = y-.222-.25*dx+.010*np.cos(3*theta)+bias
    fold += .0067*np.exp(-(stack/.078)**2)*np.sin(133*stack+.55*side)
    return fold,np.column_stack([side*np.cos(theta),np.zeros_like(y),np.sin(theta)])


def chinos(g,fit):
    pts, uv, faces, link, _ = fit.proxy("clothes/male_casualsuit04/male_casualsuit04")
    component = P.find_connected_components(len(pts), faces)[0]
    weights = P.transfer_mhclo_weights(link, fit.weights)
    v,uv,polys,bindings = refine_trousers(pts,uv,[p for p in faces if p[0][0] in component],weights)
    x, y, z = v.T
    cuffs = [np.flatnonzero((y<.12)&(sign*x>0)) for sign in (-1,1)]
    # Ease out over the padded collar and the top of the laces.
    hem = np.clip((.29-y)/.17,0,1)
    x += .23*hem*(x-np.sign(x)*.18)
    y += hem*(.036-.067*z+.004*np.sin(71*x))
    z += .19*hem*(z+.006)
    fold,radial = trouser_folds(fit,x,y,z)
    v += fold[:,None]*radial
    g.points(v)
    g.bindings[:] = bindings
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
        # Turn the actual cut edge under and inherit its exact skin weights.
        ids = cuffs[int(sign>0)]
        center = v[ids].mean(0)
        ids = ids[np.argsort(np.arctan2(center[2]-z[ids],x[ids]-center[0]))]
        rim = v[ids]
        g.grid("slate",[rim,rim-.002*Y-.001*radial[ids],rim+.009*Y-.004*radial[ids]],
               wrap=True,reverse=True)
        g.bindings[-3*len(ids):] = [bindings[i] for i in ids]*3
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
    mid = abs(fit.eyes[0,0])+.002
    radius = .0225
    depth = -fit.front-.029
    for sign in (-1,1):
        def lens(x,y):
            # Shallow wrap, almost straight brow and radiused corners.
            lateral = mid+radius*x
            return np.array([sign*lateral,EYE-.003+.0125*y,
                             depth+2.9*lateral**2-.0011*(1-x*x)*(1-y*y)])
        def edge(t):
            c,s = math.cos(t),math.sin(t)
            return lens(math.copysign(abs(c)**.34,c),math.copysign(abs(s)**.34,s))
        rim = [edge(t) for t in np.linspace(-.012,math.pi+.012,19)]
        frame_mesh.tube("metal",rim,.00108,7,True)
        # Start on the wire itself, with a tiny hinge at the outer corner.
        hinge = rim[1]
        frame_mesh.box("metal",hinge,(.003,.0032,.0038))
        temple = [hinge]
        temple.extend(np.array([sign*x,EYE+y,z]) for x,y,z in (
            (.060,.003,depth+.013),(.066,.004,-.119),(.070,.005,-.096),
            (.072,.006,-.068),(.073,.009,-.047),(.072,.006,-.033),(.070,-.012,-.021)))
        frame_mesh.tube("metal",temple,.00102,6,True)
        pad = np.array([sign*.010,EYE-.007,-fit.front-.0195])
        frame_mesh.tube("metal",[rim[-2],rim[-1]+.004*Z,pad],.00068,5)
        normal = unit(np.array([sign,.12,-.69]))
        u = unit(np.cross(Y,normal))
        frame_mesh.grid("pad",[circle(pad+d*normal,u*r,np.cross(normal,u)*r*1.75,10)
                               for d,r in ((-.0011,.0017),(0,.0025),(.0011,.0018))],
                        wrap=True,caps=True)
        lenses.grid("glass",[[lens(x,y*(1-abs(x)**(1/.34))**.34)
                               for x in np.sin(np.linspace(-1.546,1.546,19))]
                              for y in np.linspace(-1,1,7)],reverse=sign>0)
    bridge = [np.array([s*rim[-2][0],rim[-2][1]+.0027*(1-s*s),rim[-2][2]-.0018*(1-s*s)])
              for s in np.linspace(-1,1,9)]
    frame_mesh.tube("metal",bridge,.00104,7)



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


def scalp_sampler(fit):
    from mathutils.bvhtree import BVHTree
    faces = [[i for i,_ in p] for p in fit.faces if all(i in fit.body and fit.skin[i,1]>1.59 for i,_ in p)]
    tree = BVHTree.FromPolygons(fit.skin.tolist(),faces)
    def sample(origin,direction):
        for epsilon in (0.,1e-5,-1e-5):
            hit = tree.ray_cast(Vector(origin),Vector(direction+epsilon*X))[0]
            if hit is not None:
                return np.array(hit)
        raise ValueError(f"Scalp fit missed along {direction}")
    return sample


def hair_geometry(fit,sample):
    """A continuous root shell plus three layers of cambered ribbon cards."""
    origin = np.array([0.,EYE+.008,-fit.front+.073])
    def hairline(t):
        a = abs(t)
        low = np.interp(a,[0,.37,.64,.79,.95,1.08,1.18,1.28,1.42,1.60,1.82,2.06,2.4,math.pi],
                        [.355,.380,.472,.452,.274,.032,-.235,-.211,.089,.135,.091,-.31,-.63,-.84])
        return low+(.012*math.sin(5*t)+.006*math.sin(12*t))*math.exp(-(a/.97)**4)

    def scalp(t,f):
        low = hairline(t)
        a = abs(t)
        e = low+(math.pi/2-low)*f
        direction = unit(np.array([.076*math.sin(t)*math.cos(e),.106*math.sin(e),-.102*math.cos(t)*math.cos(e)]))
        p = sample(origin,direction)
        # +X is his right (screen left). Roll up from a shallow part there
        # and across the forehead. All azimuthal terms vanish at the pole.
        root = min(1.,.30+f*7)
        fade = min(1.,(1-f)/.28)
        wave = math.exp(-((t+.12+.58*f)/.77)**2-((f-.34)/.32)**2)
        crest = math.exp(-((t-.20+.76*f)/.36)**2-((f-.24)/.22)**2)
        valley = math.exp(-((t-.47-.38*f)/.085)**2-((f-.25)/.43)**2)
        side = math.exp(-((a-1.32)/.55)**2-((f-.47)/.31)**2)
        loft = .004+.009*math.sin(f*math.pi/2)**3
        loft += fade*(.012*wave+.004*side-.003*valley)
        p += direction*root*loft
        p += root*fade*((.009*wave+.005*crest-.002*valley)*Y-.006*wave*X)
        return p

    n = 96
    levels = np.array([0,.018,.038,.065,.10,.145,.20,.26,.33,.40,.47,.54,.61,.68,.75,.82,.885,.94,.975])
    angles = np.linspace(-math.pi,math.pi,n,endpoint=False)
    volume = np.array([[scalp(t,f) for t in angles] for f in levels])
    volume = .64*volume+.18*(np.roll(volume,1,axis=1)+np.roll(volume,-1,axis=1))
    verts = list(volume.reshape(-1,3))+[scalp(0,1.)]
    split = len(verts)
    uv = [(i/n,f) for f in levels for i in range(n+1)]
    polys = []
    for j,i in product(range(len(levels)-1),range(n)):
        polys.append([(r*n+c%n,r*(n+1)+c) for r,c in ((j,i),(j+1,i),(j+1,i+1),(j,i+1))])
    for i in range(n):
        k = (len(levels)-1)*(n+1)+i
        polys.append([(split-1-n+i,k),(split-1,len(uv)),(split-1-n+(i+1)%n,k+1)])
        uv.append(((i+.5)/n,1.))
    uv = list((np.array(uv)*[1008,2032]+8)/2048)

    # Interpolate on the fitted shell. The transverse direction is measured
    # in metres so a lock keeps its width as the meridians converge.
    def surface(t,f):
        col = (t+math.pi)*n/TAU
        i = math.floor(col)
        j = np.searchsorted(levels,f,side="right")-1
        u = col-i
        v = (f-levels[j])/(levels[j+1]-levels[j])
        a,b = (volume[j:j+2,k%n] for k in (i,i+1))
        return np.array([1-v,v])@((1-u)*a+u*b)

    rng = np.random.default_rng(31159)
    rand = rng.uniform
    def lock(t0,t1,f0,f1,width,lift,bend=0.,temple=False,accent=False):
        s = np.linspace(0,1,9)
        bow = np.sin(math.pi*s)
        ts = t0+(t1-t0)*s+bend*bow
        # Interpolate elevation independently of the irregular cut line.
        # Otherwise a lock crossing the ear dips down into the sideburn.
        low = np.array([hairline(t) for t in ts])
        start = low[0]+(math.pi/2-low[0])*f0
        end = low[-1]+(math.pi/2-low[-1])*f1
        fs = np.clip((start+(end-start)*s-low)/(math.pi/2-low),.001,.964)
        path = np.array([surface(t,f) for t,f in zip(ts,fs)])
        # Ease over the facets without exposing straight segments at the roots.
        path[1:-1] = .25*(path[:-2]+2*path[1:-1]+path[2:])
        start,tex = len(verts),len(uv)
        tile = int(rng.integers(6,8) if temple else rng.integers(0,6))
        roll = rand(-.25,.25)
        for j,(p,u,d) in enumerate(zip(path,s,bow)):
            tangent = unit(path[min(8,j+1)]-path[max(0,j-1)])
            side = unit(np.cross(p-origin,tangent))
            normal = unit(np.cross(tangent,side))
            radius = .5*width*(.79+.38*d-.61*u**3)
            offset = -.0008 + lift*d + (.00165*u if accent else 0)
            for i in (-1,0,1):
                verts.append(p+i*radius*side+normal*(offset+radius*(.18*(1-i*i)+i*roll*d)))
                uv.append(((1024+256*(tile%4)+128+i*119)/2048, (1024*(tile//4)+12+1000*u)/2048))
            if j:
                for i in (0,1):
                    k = j*3+i
                    polys.append([(start+h,tex+h) for h in (k-3,k,k+1,k-2)])

    # Foundation: a fan from the hairline, then an overlapping cascade
    # from the crown down to the occipital ridge and nape.
    for t in np.linspace(-.94,.92,48):
        away = -1 if t<.47 else 1
        lock(t,t+away*rand(.46,.84),rand(.002,.042),rand(.36,.59),
             rand(.010,.016),rand(.0025,.0045),-away*.065)
    for sign in (-1,1):
        for t in np.linspace(1.36,math.pi,25):
            lock(sign*t,sign*(t+rand(.12,.35)),rand(.72,.94),rand(.02,.21),
                 rand(.012,.018),rand(.003,.005))
    # Volume: comb back from the part in broad, slightly irregular S waves.
    for k in range(78):
        t = rand(-.78,.45) if k<50 else rand(.30,.54)
        start = rand(.035,.27) if k<50 else rand(.25,.56)
        direction = -1
        if k>=68:
            t,direction = .54+.38*start,1
        lock(t,t+direction*rand(.85,1.48),start,min(.93,start+rand(.33,.55)),
             rand(.009,.016),rand(.0046,.008),-direction*rand(.09,.19))
    # Short silver temple locks and feathered sideburns. End at the root
    # boundary in front of the pinna, never projecting beyond the ear.
    for sign in (-1,1):
        for k in range(18):
            t = rand(1.14,1.31) if k<8 else rand(.92,1.72)
            lock(sign*(t-rand(.06,.22)),sign*t,rand(.36,.64),rand(.002,.05),
                 rand(.004,.009),rand(.0023,.0042),temple=True,accent=True)
        for k in range(8):
            t = rand(1.97,3.05)
            lock(sign*t,sign*(t+.14),rand(.27,.44),rand(.003,.035),
                 rand(.005,.009),.003,accent=True)
    for k in range(16):
        t = rand(-.73,.46)
        lock(t,t-rand(.65,1.23),rand(.015,.22),rand(.47,.76),
             rand(.002,.005),rand(.006,.009),.11,accent=True)

    v = np.array(verts)
    # Normalize the whole groom together, preserving the wave and tip relief.
    # Compress only the excess above the skull. A global height offset can
    # bury the thinner right side of the part inside the cranium.
    peak = v[:,1].max()
    start = EYE+.087
    v[:,1] += (HEIGHT-peak)*np.clip((v[:,1]-start)/(peak-start),0,1)**1.45
    return v,np.array(uv),polys,split


def groom(fit):
    v,coords,polys,split = hair_geometry(fit,scalp_sampler(fit))
    obj,_ = P.create_blender_mesh_obj("Hair",v,coords,polys,[[("head",1.)]]*len(v),fit.arm)
    obj.vertex_groups.new(name="HairCards").add(list(range(split,len(v))),1.,"REPLACE")
    triangulate(obj)
    return obj


# Swatch = reference sRGB, roughness, metallic, optional scanned substrate.
SWATCH = {
    "sage": ("747A65",.88,0,"Fabric036"), "thread": ("606450",.87,0),
    "tee": ("34373C",.91,0,"Fabric036"), "rib": ("292B30",.92,0,"Fabric036"),
    "button": ("665F4F",.53,0),
    "slate": ("4E473F",.89,0,"Fabric066"), "trouser_seam": ("514841",.87,0),
    "belt": ("3D281B",.64,0,"Leather026"), "brass": ("9E8248",.34,.82),
    "leather": ("6A3D22",.58,0,"Leather026"), "scuff": ("7E4F31",.62,0,"Leather026"),
    "rubber": ("1E1D1C",.90,0), "welt": ("432C21",.69,0,"Leather026"),
    "stitch": ("99755A",.79,0), "lace": ("30231C",.80,0),
    "metal": ("3E4246",.26,.78), "pad": ("BCADA0",.42,0),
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


def expression_relief(x,h,front):
    """Shared signed relief in metres for the high mesh and 2K cavity pass."""
    ax = abs(x)
    d = np.zeros_like(x)
    def crease(dist,width,amount,envelope):
        # Give each valley a shallow raised bank. Broad masks alone read as
        # discoloration after skin scattering and normal-map filtering.
        q = dist/width
        d[:] += amount*envelope*(.26*np.exp(-((q-1.55)/1.25)**2)-np.exp(-q*q))

    temple = np.exp(-(ax/.046)**4)
    for i,level in enumerate((.027,.037,.047)):
        wave = .0015*np.sin(84*x+.61*i)+.00052*np.sin(235*x-i)+.002*(x/.048)**2
        crease(h-level-wave,.00145,.000616,temple*(.83 if i==2 else 1.))
    crease(ax-.0047-.18*(h-.017),.00155,.00085,np.exp(-((h-.017)/.009)**2))
    dx = ax-.043
    fan = np.clip(dx/.005,0,1)*np.exp(-(dx/.017)**2)
    for slope in (-.68,-.27,.16,.52):
        crease(h+.002-slope*dx+.0006*np.sin(220*dx),.0011,.00060,fan)
    lid = np.exp(-((ax-.030)/.015)**4)
    crease(h+.013-.00055*((ax-.030)/.005)**2,.0015,.00068,lid)
    d += .00058*lid*np.exp(-((h+.009)/.0038)**2)
    u = np.clip((-h-.032)/.055,0,1)
    arc = .014+.025*u-.009*u*u+.002*np.sin(math.pi*u)
    crease(ax-arc,.00225,.00128,np.maximum(0,np.sin(math.pi*u))**.72)
    d -= .0011*np.exp(-((ax-.048)/.013)**2-((h+.055)/.020)**2)
    return d*front


def skin_maps(fit,body,ao,normal):
    size = 2048
    def source(age):
        return P.load_zip_image_rgba(fit.assets,f"skins/{age}_caucasian_male/{age}_lightskinned_male_diffuse.png",
                                     (size,size))[:,:,:3]
    src = .42*source("middleage")+.58*source("old")
    x,depth,y = np.moveaxis(positions(body,size),2,0)
    # Calibrate to the forehead. Exclude all source pigment on the lower
    # face, including the sides of the jaw, before tinting the vermilion.
    forehead = (abs(x)<.030)&(abs(y-EYE-.036)<.013)&(depth>fit.front)
    mid = np.maximum(.05,np.median(src[forehead],axis=0))
    clean = np.clip((EYE-.021-y)/.016,0,1)*np.clip((y-EYE+.166)/.033,0,1)
    clean *= np.clip((depth+.01)/.035,0,1)*np.clip((.105-abs(x))/.03,0,1)
    base = rgb("AF7D60")
    alb = base*(1+(np.clip(src/mid,.64,1.28)-1)*(.58*(1-clean))[:,:,None])
    rough = np.full_like(ao,.64)
    rng = np.random.default_rng(59)
    pores = rng.normal(0,.067,ao.shape).astype(np.float32)
    # Position-based masks cross UV island boundaries and exclude the hands.
    face = (y>EYE-.122)&(abs(x)<.101)&(depth>.006)
    sx = x[face]
    ax,h,f = abs(sx),y[face]-EYE,depth[face]-fit.front
    front = np.clip((f+.044)/.031,0,1)
    def zone(cx,cy,w,r):
        return np.exp(-((ax-cx)/w)**2-((h-cy)/r)**2)
    nose = zone(0,-.029,.016,.028)*front
    cheek = zone(.042,-.028,.025,.023)*front
    ear = zone(.079,-.015,.014,.031)*np.exp(-((f+.080)/.027)**2)
    brow = zone(0,.040,.055,.024)*front
    jaw = np.clip((-h-.052)/.032,0,1)*np.clip((h+.122)/.009,0,1)
    jaw *= np.clip((.081-ax)/.022,0,1)*np.clip((f+.094)/.045,0,1)
    temple = zone(.062,.012,.017,.035)
    blush = np.clip(.94*cheek+nose+.82*ear+.62*brow,0,1)
    cool = .48*temple*(1-ear)
    color = alb[face]+blush[:,None]*(rgb("B67258")-base)+cool[:,None]*(rgb("A47E68")-base)
    color += jaw[:,None]*(rgb("AE7B5E")-color)
    seam = -.070+.0041*np.clip(ax/.02275,0,1)**1.7
    width = .0064*np.clip(1-(ax/.02675)**2,.08,1)
    lip = np.clip((width+.0016-abs(h-seam))/.0032,0,1)
    lip *= np.clip((.02675-ax)/.004,0,1)*np.clip((f-.008)/.009,0,1)
    color += lip[:,None]*(rgb("945A50")-color)
    contact = np.exp(-((h-.0015+.002*((ax-.030)/.013)**2)/.0017)**2)
    contact *= np.exp(-((ax-.030)/.014)**4)*front
    relief = expression_relief(sx,h,front)
    cavity = np.clip(-relief*1000,0,1)
    ridges = np.sin(3600*sx+.6*np.sin(470*h)+.7*np.cos(610*sx))*lip
    alb[face] = color*(1-.16*cavity-.27*contact+.022*ridges)[:,None]
    rough[face] -= .06*np.clip((h+.122)/.020,0,1)+.06*np.clip(1.43*(nose+brow),0,1)
    rough[face] += .045*jaw*zone(0,-.101,.036,.018)
    rough[face] += lip*(.38-rough[face])
    pores[face] *= 1+.40*(cheek+nose)+.20*brow-.55*lip
    # Recover sub-vertex expression detail in tangent space, on top of the
    # Cycles high-to-low bake. Keep pore relief on the exposed arms and hands.
    pores[face] += 290*relief+.036*ridges
    ao = np.clip(ao,.18,1.)
    ao[face] *= 1-.12*cavity
    alb *= (.92+.08*ao+.032*np.clip(pores,-.25,.20))[:,:,None]
    orm = np.stack([ao,rough,np.zeros_like(ao)],2)
    normal[normal[:,:,2]<.52] = (.5,.5,1.)
    maps(body,alb,P.blend_normals_udn_01(normal,P.height_to_normal_01(pores,1.6),.82),orm,strength=.78)


def sculpt(fit,name):
    def apply(mesh):
        co,normals = (np.empty((len(mesh.vertices),3),np.float32) for _ in range(2))
        mesh.vertices.foreach_get("co",co.ravel())
        mesh.vertices.foreach_get("normal",normals.ravel())
        x,depth,y = co.T
        if name=="Body":
            delta = np.random.default_rng(71).normal(0,.000034,len(co))
            front = np.clip((depth-fit.front+.044)/.031,0,1)
            delta += expression_relief(x,y-EYE,front)
            for side in "lr":
                wrist = fit.bones["hand_"+side]
                axis = unit(fit.bones["lowerarm_"+side]-wrist)
                rel = co[:,[0,2,1]]*[1,1,-1]-wrist
                t = rel@axis
                radial = rel-t[:,None]*axis
                theta = np.arctan2(radial@frame(axis)[0],radial@frame(axis)[1])
                delta += .00065*np.exp(-((t-.087)/.081)**2)*(np.linalg.norm(radial,axis=1)<.066)*np.cos(5*theta+4*t)
        elif name=="Outfit_Chinos":
            fold,_ = trouser_folds(fit,x,y,-depth)
            delta = .30*fold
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
            raise ValueError(f"No sculpt for {name}")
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
        if name=="Eyebrows":
            # Stagger three conforming layers along the ridge, shorter and
            # more upright near the bridge, combed out toward the temples.
            x,y,z = v.T
            outer = np.clip((abs(x)-.012)/.044,0,1)
            rise = np.clip((y-EYE-.004)/.010,0,1)
            # Lift the inner ends along the brow ridge, keeping the tails
            # seated at the temples and the existing layer spacing intact.
            inner = np.clip((.040-abs(x))/.026,0,1)
            inner = inner*inner*(3-2*inner)
            y += .0018*inner
            z -= .00038*inner*(1-rise)
            layers = []
            for k in range(3):
                spread = (.00035+.00065*outer)*rise
                offset = np.column_stack([np.sign(x)*spread,
                    (.00082-.00048*outer)*(.4+rise),-.00047*(1-outer)])
                layers.append(v+k*offset)
            faces = [[(i+k*len(v),t) for i,t in p] for k in range(3) for p in faces]
            v = np.concatenate(layers)
        obj,_ = P.create_blender_mesh_obj(name,v,uv,faces,[[("head",1.)]]*len(v),fit.arm,
            [fit.metres(moves[0],True)] if blink else None,["eyes_closed"] if blink else None,
            normal_push_m=0 if name=="Eyes" else .00055)
        return obj
    eyes = proxy("Eyes","eyes/high-poly/high-poly")
    yy,xx = np.indices((1024,1024),np.float32)
    alb = np.full((1024,1024,3),rgb("C8BDB0"),np.float32)
    for cx,cy in ((723.3,302.8),(300.3,718.3)):
        r = np.hypot(xx-cx,yy-cy)
        t = np.arctan2(yy-cy,xx-cx)
        fibres = 1+.13*np.sin(81*t+.05*r)+.08*np.cos(139*t+.4*np.sin(r*.15))
        iris = np.where((r<116)[:,:,None],rgb("4D3A24")*fibres[:,:,None],alb)
        for mask,col in ((np.exp(-((r-49+2*np.sin(23*t))/11)**2),"7A5B30"),
                         (np.exp(-((r-111)/6)**2),"1B1612"),(np.clip((37-r)/3,0,1),"0F0E0D")):
            iris += mask[:,:,None]*(rgb(col)-iris)
        upper = np.clip((cy-yy-15+.00065*(xx-cx)**2)/69,0,1)*np.clip((290-r)/55,0,1)
        alb = iris*(1-.52*upper)[:,:,None]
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
            y,x = np.indices((512,512),np.float32)
            direction = np.where(y<300,1,-1)
            strand = np.floor(x+direction*y*.55+2*np.sin(y*.12+x*.05))
            rng = np.random.default_rng(21)
            silver = rng.random(512)[strand.astype(int)%512]<.18
            fleck = silver*np.clip(.47+P.smooth_noise_2d(rng,512,76),0,.85)
            arr[:,:,:3] = rgb("201C18")+fleck[:,:,None]*(rgb("8D8880")-rgb("201C18"))
            arr[:,:,3] = 1-(1-arr[:,:,3])**1.28
        maps(obj,arr,rough=.64 if lash else .72,alpha=True)
    return body


def hair_maps(hair):
    """2K atlas: half for the root shell, eight independently combed locks."""
    rng = np.random.default_rng(193)
    albedo = np.empty((2048,2048,4),np.float32)
    orm = np.zeros((2048,2048,3),np.float32)
    normal = np.empty_like(orm)
    dark,light,silver = rgb("251F1B"),rgb("332B25"),rgb("A4A09A")
    for tile in range(-1,8):
        base = tile<0
        if base:
            rect = np.s_[:, :1024]
        else:
            i,j = 1024+256*(tile%4),1024*(1-tile//4)
            rect = np.s_[j:j+1024,i:i+256]
        y,x = np.indices(orm[rect].shape[:2],np.float32)
        if base:
            v = np.clip((2039.5-y)/2032,0,1)
            t = (x-511.5)*TAU/1008
            temple = np.exp(-((abs(t)-1.30)/.42)**2-(v/.46)**2)
            part = t-.47-.38*v
            # A quieter, dark root mass. Bend the flow across the part
            # instead of projecting high-contrast stripes up the scalp.
            sweep = np.tanh(part/.32)*np.exp(-(t/1.65)**4)
            phase = x-119*sweep*np.sin(1.9*v)+4*np.sin(.037*x+7*v)
            shade = .74+.13*v-.16*np.exp(-(part/.065)**2)*(1-v)
        else:
            v = np.clip((1011.5-y)/1000,0,1)
            u = (x-127.5)/119
            temple = float(tile>=6)
            phase = x+rng.uniform(-15,15)*np.sin(4*v)+4*np.sin(7*v+.035*x+tile)
            phase += 1.7*np.sin(12*v+.12*x+tile)
            shade = .88+.10*np.sin(math.pi*v)+.04*temple
        # Vary the width and opacity of individual fibres. Broad clumps
        # share pigment tendencies but have independent salt strands.
        phase += .57*np.sin(phase*.49)+.32*np.sin(phase*1.27+3*v)
        strand = np.floor(phase/2.4).astype(np.int32)%1024
        clump = rng.random(256,dtype=np.float32)[strand//4]
        seed = rng.random(1024,dtype=np.float32)[strand]
        jitter = rng.random(1024,dtype=np.float32)[strand]
        white = seed < .24+.28*temple+.16*(clump-.5)
        fibre = .5+.5*np.cos(phase*(TAU/2.4))
        pigment = dark+(light-dark)*clump[:,:,None]
        # Keep the silver strongest on the temple cards. Let the dark
        # pigment show through the edges of each highlight on the crown.
        grey = white*(.30+.48*temple if base else .43+.28*fibre+.29*temple)
        pigment += (silver-pigment)*grey[:,:,None]
        alpha = np.clip((v-.027*jitter)/(.044 if base else .095),0,1)
        alpha = alpha*alpha*(3-2*alpha)
        if not base:
            alpha *= np.clip((.75+.25*jitter-v)*8,0,1)
            alpha *= np.clip((1-abs(u)-.12*seed)*4,0,1)*(.61+.34*fibre)
        albedo[rect][:,:,:3] = pigment*(shade*(.91+.11*fibre+.07*seed))[:,:,None]
        albedo[rect][:,:,3] = alpha
        orm[rect][:,:,0] = .79+.19*np.minimum(v*3,1)
        orm[rect][:,:,1] = .70-.07*white-.055*fibre-.035*jitter
        relief = .28*fibre+.08*seed+.22*np.cos(.17*phase)
        normal[rect] = P.height_to_normal_01(relief,.94 if base else 1.85)
    maps(hair,albedo,normal,orm,strength=.85,alpha=True)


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
    if {o.name for o in objects}!=MESHES or len(objects)!=11 or not 38000<=total<=56000:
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
    if set(meshes)!=MESHES or len(surfaces)!=11 or not 38000<=tris<=56000:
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
        bsdf.inputs["Alpha"].default_value = .035
        bsdf.inputs["Coat Weight"].default_value = 1.
        bsdf.inputs["Coat Roughness"].default_value = .02
        glass.surface_render_method = "BLENDED"
        lenses.obj.data.materials.append(glass)
        occluders = [o for o in bpy.context.scene.objects if o.type=="MESH" and o!=lenses.obj]
        for piece in (None,*clothes):
            obj = body if piece is None else piece.obj
            size = 2048 if piece is None else 1024
            ao = P.bake_cycles_ao(obj,occluders,size=size,samples=48,fixed_samples=True)
            normal = P.bake_cycles_high_to_low_normal(obj,sculpt(fit,obj.name),size=size,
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

