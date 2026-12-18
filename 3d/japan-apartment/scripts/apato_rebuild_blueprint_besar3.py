"""Rebuild the A2 apartment block (8 units) V3 - bigger again, with a clear
walkway from the genkan through the living room to the balcony door.
1LDK unit 12.6 m wide x 12.85 m deep (interior 10.2 m + 2.5 m back balcony),
4 units per floor, 2 floors = 8 doors. Right edge stays at x=12 next to MommyHouse;
building grows left (to x=-38.4). Corridor, stairs, ground, road, sidewalk and curb follow.
MommyHouse is untouched.
Run: blender -b Apato_Japan_Textured_Scaled_LayoutFix.blend --python apato_rebuild_blueprint_besar3.py
Output: Apato_Japan_Blueprint1LDK_Besar3.blend
"""
import bpy, math
from mathutils import Vector

OUT = "/home/kar98k/Apato_Japan_Blueprint1LDK_Besar3.blend"

# ---------------------------------------------------------------- helpers
def M(name):
    m = bpy.data.materials.get(name) or bpy.data.materials.get(name + ".001")
    if m is None:
        raise RuntimeError("missing material " + name)
    return m

def col(name):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
    return c

def clear_col(name, keep=()):
    c = bpy.data.collections.get(name)
    if not c:
        return
    for o in list(c.objects):
        if o.name in keep:
            continue
        bpy.data.objects.remove(o, do_unlink=True)

def box(name, c, x0, x1, y0, y1, z0, z1, material, bevel=0.0):
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
    me = bpy.data.meshes.new(name)
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
         (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me.from_pydata(v, [], f); me.update()
    ob = bpy.data.objects.new(name, me); c.objects.link(ob)
    me.materials.append(material)
    if bevel > 0:
        md = ob.modifiers.new("Bevel", "BEVEL"); md.width = bevel; md.segments = 2
    return ob

def box_rot(name, c, cx, cy, cz, sx, sy, sz, rx, material):
    me = bpy.data.meshes.new(name)
    hx, hy, hz = sx / 2, sy / 2, sz / 2
    v = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
         (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me.from_pydata(v, [], f); me.update()
    ob = bpy.data.objects.new(name, me); c.objects.link(ob)
    ob.location = (cx, cy, cz); ob.rotation_euler = (rx, 0, 0)
    me.materials.append(material)
    return ob

def cyl(name, c, x, y, z0, z1, r, material, axis='z', segs=16):
    bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=r, depth=abs(z1 - z0),
                                        location=(x, y, (z0 + z1) / 2))
    ob = bpy.context.active_object; ob.name = name
    for cc in list(ob.users_collection):
        cc.objects.unlink(ob)
    c.objects.link(ob)
    if axis == 'x':
        ob.rotation_euler = (0, math.radians(90), 0)
    elif axis == 'y':
        ob.rotation_euler = (math.radians(90), 0, 0)
    ob.data.materials.append(material)
    return ob

def sph(name, c, x, y, z, r, material, segs=12, rings=8):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=rings, radius=r, location=(x, y, z))
    ob = bpy.context.active_object; ob.name = name
    for cc in list(ob.users_collection):
        cc.objects.unlink(ob)
    c.objects.link(ob)
    ob.data.materials.append(material)
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob

def wall_along(name, c, axis, a0, a1, b0, b1, z0, z1, material, gaps=()):
    cuts = sorted(set([a0, a1] + [g[0] for g in gaps] + [g[1] for g in gaps]))
    n = 0
    def emit(s, e, zs, ze):
        nonlocal n
        if e - s < 1e-5 or ze - zs < 1e-5:
            return
        nm = "%s_%d" % (name, n); n += 1
        if axis == 'x':
            box(nm, c, s, e, b0, b1, zs, ze, material)
        else:
            box(nm, c, b0, b1, s, e, zs, ze, material)
    for i in range(len(cuts) - 1):
        s, e = cuts[i], cuts[i + 1]
        if e - s < 1e-5:
            continue
        mid = (s + e) / 2
        active = [g for g in gaps if g[0] <= mid <= g[1]]
        if not active:
            emit(s, e, z0, z1)
        else:
            zs = sorted([(max(z0, g[2]), min(z1, g[3])) for g in active])
            cur = z0
            for gz0, gz1 in zs:
                if gz0 > cur + 1e-5:
                    emit(s, e, cur, gz0)
                cur = max(cur, gz1)
            if cur < z1 - 1e-5:
                emit(s, e, cur, z1)

def window_x(name, c, x0, x1, yc, z0, z1, frame_mat, glass_mat, mullion=True):
    t = 0.06
    box(name + "_glass", c, x0 + 0.04, x1 - 0.04, yc - 0.01, yc + 0.01, z0 + 0.04, z1 - 0.04, glass_mat)
    box(name + "_frL", c, x0, x0 + 0.06, yc - t / 2, yc + t / 2, z0, z1, frame_mat)
    box(name + "_frR", c, x1 - 0.06, x1, yc - t / 2, yc + t / 2, z0, z1, frame_mat)
    box(name + "_frB", c, x0, x1, yc - t / 2, yc + t / 2, z0, z0 + 0.06, frame_mat)
    box(name + "_frT", c, x0, x1, yc - t / 2, yc + t / 2, z1 - 0.06, z1, frame_mat)
    if mullion:
        n = max(1, int(round((x1 - x0) / 1.1)) - 1)
        for k in range(n):
            xm = x0 + (x1 - x0) * (k + 1) / (n + 1)
            box(name + "_mul%d" % k, c, xm - 0.03, xm + 0.03, yc - t / 2, yc + t / 2, z0, z1, frame_mat)

def sliding_door(name, c, x0, x1, yc, z0, z1, frame_mat, glass_mat):
    w = (x1 - x0) / 2
    for i, (a, b, dy) in enumerate([(x0, x0 + w + 0.03, -0.025), (x0 + w - 0.03, x1, 0.025)]):
        nm = "%s_leaf%d" % (name, i)
        y = yc + dy
        box(nm + "_glass", c, a + 0.06, b - 0.06, y - 0.008, y + 0.008, z0 + 0.06, z1 - 0.06, glass_mat)
        box(nm + "_L", c, a, a + 0.06, y - 0.02, y + 0.02, z0, z1, frame_mat)
        box(nm + "_R", c, b - 0.06, b, y - 0.02, y + 0.02, z0, z1, frame_mat)
        box(nm + "_T", c, a, b, y - 0.02, y + 0.02, z1 - 0.06, z1, frame_mat)
        box(nm + "_B", c, a, b, y - 0.02, y + 0.02, z0, z0 + 0.06, frame_mat)
    box(name + "_track", c, x0, x1, yc - 0.05, yc + 0.05, z1 - 0.02, z1 + 0.04, frame_mat)

def aim(cam, target):
    d = Vector(target) - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

# ---------------------------------------------------------------- constants
UW = 12.6            # unit width
N = 4                # units per floor
UXX = 12.0           # building right edge (next to MommyHouse, gap 1.88 m)
UX0 = UXX - N * UW   # building left edge = -38.4
YF, YFIN = -4.65, -4.50   # front facade outer / inner
YBIN, YB = 5.70, 5.85     # back wall inner / outer (interior depth 10.2 m)
YBAL = 8.35               # balcony outer edge (balcony 2.5 m deep)
Z0 = 0.10
ZGF = 0.16
ZCEIL, ZCEIL2 = 2.82, 2.88
Z2F, Z2FTOP = 3.01, 3.17
ZCEILU, ZCEILU2 = 5.83, 5.89
H = 2.66
WT = 0.15
PT = 0.08

# unit interior x layout (local 0..UW)
SX0, SX1 = 0.08, 3.40     # service strip (genkan / kitchen / bath)
LV0, LV1 = 3.48, 8.30     # living
BR0, BR1 = 8.38, 12.525   # bedroom
YG = -1.90                # genkan / kitchen boundary
YK = 2.10                 # kitchen / bath boundary

# ---------------------------------------------------------------- clean old A2
for cn in ["A2_01_Exterior_Shell", "A2_03_Door_Hardware", "A2_Furniture",
           "A2_04_Unit_G1", "A2_04_Unit_G2", "A2_04_Unit_G3", "A2_04_Unit_G4",
           "A2_04_Unit_U1", "A2_04_Unit_U2", "A2_04_Unit_U3", "A2_04_Unit_U4"]:
    clear_col(cn, keep=("A2_ApatoLotGround",) if cn == "A2_01_Exterior_Shell" else ())

for o in list(bpy.data.objects):
    if o.type == 'LIGHT' and o.name.startswith(("A2_RoomLight", "A2_HallLight", "A2_DeskLampLight",
                                                "A2_BedLampLight", "A2_BalconyDay", "A2_KitchenLight",
                                                "A2_BathLight", "A2_BedroomLight", "A2_FloorLampLight")):
        bpy.data.objects.remove(o, do_unlink=True)

# ---------------------------------------------------------------- corridor / stairs
cor = bpy.data.collections["A2_02_Corridor_Stair"]
DX = UX0 - (-11.17)
for o in list(cor.objects):
    if o.name.startswith(("A2_WalkFrontDeck", "A2_WalkColumn", "A2_FrontRail", "A2_RightEndRail")):
        bpy.data.objects.remove(o, do_unlink=True)
for o in list(cor.objects):
    if o.parent is None:
        o.location.x += DX

rail = M("MAT_A2_RailBronzeSteel")
box("A2_WalkFrontDeck", cor, UX0, UXX, -6.61, -4.70, 2.98, 3.17, M("MAT_A2_ConcretePBR"))
NCOL = 12
for k in range(NCOL):
    cx = (UX0 + 1.6) + k * ((UXX - 1.6) - (UX0 + 1.6)) / (NCOL - 1)
    box("A2_WalkColumn_%d" % k, cor, cx - 0.10, cx + 0.10, -6.54, -6.34, 0.0, 2.98, M("MAT_A2_TrimChocolate"))
x0r, x1r = UX0 - 0.02, UXX - 0.05
box("A2_FrontRail_Top", cor, x0r, x1r, -6.58, -6.50, 4.18, 4.25, rail)
box("A2_FrontRail_Mid", cor, x0r, x1r, -6.56, -6.52, 3.69, 3.74, rail)
npost = int(round((x1r - x0r) / 0.7113))
for k in range(npost + 1):
    px = (x0r + 0.05) + k * ((x1r - x0r - 0.10) / npost)
    box("A2_FrontRail_Post_%02d" % k, cor, px - 0.03, px + 0.03, -6.57, -6.51, 3.17, 4.21, rail)
box("A2_RightEndRail_Top", cor, UXX - 0.11, UXX - 0.04, -6.50, -4.80, 4.18, 4.25, rail)
box("A2_RightEndRail_Mid", cor, UXX - 0.10, UXX - 0.06, -6.50, -4.80, 3.69, 3.74, rail)
for k in range(4):
    py = -6.53 + k * (1.73 / 3)
    box("A2_RightEndRail_Post_%02d" % k, cor, UXX - 0.10, UXX - 0.04, py - 0.03, py + 0.03, 3.17, 4.21, rail)

# ---------------------------------------------------------------- ground / road / sidewalk / curb extend left
NEWL = -48.0
for nm in ("A2_ApatoLotGround", "A2_Road", "A2_Sidewalk", "A2_Curb"):
    o = bpy.data.objects.get(nm)
    if not o:
        continue
    mw = o.matrix_world; il = mw.inverted()
    wmin = min((mw @ v.co).x for v in o.data.vertices)
    for v in o.data.vertices:
        w = mw @ v.co
        if abs(w.x - wmin) < 0.01:
            v.co = il @ Vector((NEWL, w.y, w.z))
    o.data.update()

shell = col("A2_01_Exterior_Shell")
doors = col("A2_03_Door_Hardware")
lightcol = col("A2_06_Lighting")

# ---------------------------------------------------------------- shell
box("A2_Foundation", shell, UX0 - 0.15, UXX + 0.15, YF - 0.15, YBAL + 0.15, -0.50, Z0, M("MAT_A2_ConcretePBR"))
box("A2_Slab_1F", shell, UX0, UXX, YF, YBAL, Z0, ZGF, M("MAT_A2_ConcretePBR"))
box("A2_Slab_2F", shell, UX0, UXX, YF, YBAL, Z2F, Z2FTOP, M("MAT_A2_ConcretePBR"))
box("A2_Ceiling_Top", shell, UX0, UXX, YF, YBAL, ZCEILU2, ZCEILU2 + 0.08, M("MAT_A2_PlasterPBR"))

RIDGE_Y = (YF - 0.40 + YBAL + 0.40) / 2
EAVE_YF, EAVE_YB = YF - 0.40, YBAL + 0.40
EAVE_Z, RIDGE_Z = 6.05, 8.55
dy = RIDGE_Y - EAVE_YF; dz = RIDGE_Z - EAVE_Z
ang = math.atan2(dz, dy); slen = math.hypot(dy, dz)
roof_mat = M("MAT_A2_RoofSeamDark")
box_rot("A2_RoofFront", shell, (UX0 + UXX) / 2, (EAVE_YF + RIDGE_Y) / 2, (EAVE_Z + RIDGE_Z) / 2 + 0.06,
        N * UW + 0.9, slen + 0.15, 0.12, ang, roof_mat)
box_rot("A2_RoofBack", shell, (UX0 + UXX) / 2, (EAVE_YB + RIDGE_Y) / 2, (EAVE_Z + RIDGE_Z) / 2 + 0.06,
        N * UW + 0.9, slen + 0.15, 0.12, -ang, roof_mat)
box("A2_RidgeCap", shell, UX0 - 0.45, UXX + 0.45, RIDGE_Y - 0.10, RIDGE_Y + 0.10, RIDGE_Z + 0.02, RIDGE_Z + 0.14, roof_mat)
for gi, gx in enumerate([UX0, UXX]):
    me = bpy.data.meshes.new("A2_Gable_%d" % gi)
    x0, x1 = gx - 0.075, gx + 0.075
    v = [(x0, EAVE_YF, ZCEILU2), (x0, EAVE_YB, ZCEILU2), (x0, RIDGE_Y, RIDGE_Z),
         (x1, EAVE_YF, ZCEILU2), (x1, EAVE_YB, ZCEILU2), (x1, RIDGE_Y, RIDGE_Z)]
    f = [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)]
    me.from_pydata(v, [], f); me.update()
    ob = bpy.data.objects.new("A2_Gable_%d" % gi, me); shell.objects.link(ob)
    me.materials.append(M("MAT_A2_PlasterPBR"))

siding = M("MAT_A2_SidingBeige"); plaster = M("MAT_A2_PlasterPBR")
for i in range(N):
    ux = UX0 + i * UW
    for fl, zb, zt in ((0, Z0, ZCEIL2), (1, Z2F, ZCEILU2)):
        off = 0.0 if fl == 0 else (Z2FTOP - ZGF)
        gaps = [(ux + 0.36, ux + 1.34, ZGF + off, ZGF + off + 2.14),
                (ux + 4.25, ux + 7.55, ZGF + off + 0.80, ZGF + off + 2.05),
                (ux + 8.85, ux + 11.75, ZGF + off + 0.80, ZGF + off + 2.05)]
        wall_along("A2_FrontWall_%d_%d" % (fl, i), shell, 'x', ux, ux + UW, YF, YFIN, zb, zt, plaster, gaps)
        wall_along("A2_FrontClad_%d_%d" % (fl, i), shell, 'x', ux, ux + UW, YF - 0.03, YF, zb, zt, siding, gaps)
        gapsb = [(ux + 4.20, ux + 7.20, ZGF + off, ZGF + off + 2.25),
                 (ux + 8.85, ux + 11.75, ZGF + off + 0.80, ZGF + off + 2.10)]
        wall_along("A2_BackWall_%d_%d" % (fl, i), shell, 'x', ux, ux + UW, YBIN, YB, zb, zt, plaster, gapsb)
        wall_along("A2_BackClad_%d_%d" % (fl, i), shell, 'x', ux, ux + UW, YB, YB + 0.03, zb, zt, siding, gapsb)
for sx, nm in ((UX0, "L"), (UXX, "R")):
    for fl, zb, zt in ((0, Z0, ZCEIL2), (1, Z2F, ZCEILU2)):
        wall_along("A2_SideWall_%s_%d" % (nm, fl), shell, 'y', YF, YBAL, sx - WT, sx, zb, zt, plaster)
        wall_along("A2_SideClad_%s_%d" % (nm, fl), shell, 'y', YF, YBAL, sx - WT - 0.03, sx - WT, zb, zt, siding)
for i in range(1, N):
    px = UX0 + i * UW
    box("A2_Firewall_G_%d" % i, shell, px - WT / 2, px + WT / 2, YFIN, YBIN, ZGF, ZCEIL2, plaster)
    box("A2_Firewall_U_%d" % i, shell, px - WT / 2, px + WT / 2, YFIN, YBIN, Z2FTOP, ZCEILU2, plaster)
    box("A2_BalconyDivider_%d" % i, shell, px - 0.05, px + 0.05, YB, YBAL, 0.14, 2.40, plaster)

# ---------------------------------------------------------------- interior material polish
def _principled(m):
    for nd in (m.node_tree.nodes if m and m.node_tree else []):
        if nd.type == 'BSDF_PRINCIPLED':
            return nd
    return None

def _wood_grain(mat_name, lo=0.88, hi=1.09):
    """Procedural wood grain: stretched wave bands in the object space."""
    m = M(mat_name)
    if m.get("a2_grain"):
        return
    b = _principled(m)
    if b is None:
        return
    base = tuple(b.inputs['Base Color'].default_value[:3])
    nt = m.node_tree
    tc = nt.nodes.new('ShaderNodeTexCoord'); tc.location = (-900, 320)
    mp = nt.nodes.new('ShaderNodeMapping'); mp.location = (-720, 320)
    mp.inputs['Scale'].default_value = (1.0, 1.0, 3.0)
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.location = (-520, 320)
    wv.wave_type = 'BANDS'; wv.bands_direction = 'X'
    wv.inputs['Scale'].default_value = 11.0
    wv.inputs['Distortion'].default_value = 1.4
    wv.inputs['Detail'].default_value = 1.0
    wv.inputs['Detail Scale'].default_value = 1.0
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.location = (-320, 320)
    def shade(k):
        return (min(1.0, base[0] * k), min(1.0, base[1] * k), min(1.0, base[2] * k), 1.0)
    e = cr.color_ramp.elements
    e[0].position = 0.30; e[0].color = shade(lo)
    e[1].position = 0.80; e[1].color = shade(hi)
    mid = cr.color_ramp.elements.new(0.55); mid.color = shade(1.0)
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], wv.inputs['Vector'])
    nt.links.new(wv.outputs['Fac'], cr.inputs['Fac'])
    nt.links.new(cr.outputs['Color'], b.inputs['Base Color'])
    m["a2_grain"] = 1

def _fabric_sheen(mat_name, sheen=0.35):
    m = M(mat_name)
    if m.get("a2_fabric"):
        return
    b = _principled(m)
    if b is None:
        return
    for key, val in (("Sheen Weight", sheen), ("Sheen Roughness", 0.50)):
        if key in b.inputs:
            b.inputs[key].default_value = val
    m["a2_fabric"] = 1

def _tile_grid(mat_name, tile=0.30, grout=0.60, vary=0.05):
    """Square tile grid for the horizontal bath/genkan floors (object coords = metres)."""
    m = M(mat_name)
    if m.get("a2_tile"):
        return
    b = _principled(m)
    if b is None:
        return
    base = tuple(b.inputs['Base Color'].default_value[:3])
    nt = m.node_tree
    tc = nt.nodes.new('ShaderNodeTexCoord'); tc.location = (-1000, 320)
    mp = nt.nodes.new('ShaderNodeMapping'); mp.location = (-820, 320)
    s = 1.0 / tile
    mp.inputs['Scale'].default_value = (s, s, s)
    br = nt.nodes.new('ShaderNodeTexBrick'); br.location = (-620, 320)
    br.offset = 0.0
    br.inputs['Scale'].default_value = 1.0
    br.inputs['Brick Width'].default_value = 1.0
    br.inputs['Row Height'].default_value = 1.0
    br.inputs['Mortar Size'].default_value = 0.022
    br.inputs['Mortar Smooth'].default_value = 0.15
    br.inputs['Bias'].default_value = 0.0
    br.inputs['Color1'].default_value = (min(1.0, base[0] * (1 + vary)), min(1.0, base[1] * (1 + vary)), min(1.0, base[2] * (1 + vary)), 1.0)
    br.inputs['Color2'].default_value = (base[0] * (1 - vary), base[1] * (1 - vary), base[2] * (1 - vary), 1.0)
    br.inputs['Mortar'].default_value = (base[0] * grout, base[1] * grout, base[2] * grout, 1.0)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], br.inputs['Vector'])
    nt.links.new(br.outputs['Color'], b.inputs['Base Color'])
    m["a2_tile"] = 1

def _sheer_curtain(mat_name, alpha=0.78):
    m = M(mat_name)
    if m.get("a2_sheer"):
        return
    b = _principled(m)
    if b is None:
        return
    b.inputs['Alpha'].default_value = alpha
    try:
        m.surface_render_method = 'BLENDED'
    except Exception:
        pass
    m["a2_sheer"] = 1

for _wm, _lo, _hi in (("MAT_A2_FurnitureWood", 0.88, 1.09), ("MAT_A2_LightOakWood", 0.95, 1.05), ("MAT_A2_DarkWood", 0.86, 1.12)):
    _wood_grain(_wm, _lo, _hi)
for _fm in ("MAT_A2_FabricCream", "MAT_A2_FabricWarm", "MAT_A2_FabricBlue"):
    _fabric_sheen(_fm)
for _tm in ("MAT_A2_BathTileBeige", "MAT_A2_GenkanTile"):
    _tile_grid(_tm)
_sheer_curtain("MAT_A2_SheerCurtain")

# ---------------------------------------------------------------- per-unit build
def build_unit(idx, fl):
    tag = ("G" if fl == 0 else "U") + str(idx + 1)
    c = col("A2_04_Unit_" + tag)
    ux = UX0 + idx * UW
    zb = ZGF if fl == 0 else Z2FTOP
    zt = zb + H
    zc = ZCEIL if fl == 0 else ZCEILU
    # ---- floor + ceiling
    box(tag + "_Floor", c, ux + 0.075, ux + UW - 0.075, YFIN, YBIN, zb - 0.02, zb, M("MAT_A2_LightWoodFloorPBR"))
    box(tag + "_UnitCeiling", c, ux + 0.075, ux + UW - 0.075, YFIN, YBIN, zc, zc + 0.06, M("MAT_A2_WhitePaint"))
    box(tag + "_GenkanTile", c, ux + SX0, ux + SX1, YFIN, YG, zb, zb + 0.02, M("MAT_A2_GenkanTile"))
    box(tag + "_BathTileFloor", c, ux + SX0, ux + SX1, YK, YBIN, zb, zb + 0.02, M("MAT_A2_BathTileBeige"))
    # ---- interior partitions
    # service wall: genkan opening, kitchen door, bath door
    wall_along(tag + "_WallService", c, 'y', YFIN, YBIN, ux + SX1, ux + LV0, zb, zt, plaster,
               [(YFIN + 0.25, -2.95, zb, zb + 2.30),
                (-1.50, -0.50, zb, zb + 2.10),
                (3.30, 4.30, zb, zb + 2.10)])
    wall_along(tag + "_WallGenkan", c, 'x', ux + SX0, ux + SX1, YG - 0.08, YG, zb, zt, plaster)
    wall_along(tag + "_WallKitchen", c, 'x', ux + SX0, ux + SX1, YK - 0.08, YK, zb, zt, plaster)
    # living / bedroom partition with sliding door opening
    wall_along(tag + "_WallBedroom", c, 'y', YFIN, YBIN, ux + LV1, ux + BR0, zb, zt, plaster,
               [(0.00, 2.00, zb, zb + 2.20)])
    box(tag + "_SlidingDoorLeaf", c, ux + LV1 + 0.02, ux + LV1 + 0.06, -0.04, 0.96, zb + 0.02, zb + 2.16, M("MAT_A2_FurnitureWood"), 0.01)
    box(tag + "_SlidingDoorHandle", c, ux + LV1, ux + LV1 + 0.08, 0.86, 0.90, zb + 0.95, zb + 1.15, M("MAT_A2_Chrome"))
    # skirting along the clear walkway (left wall of living)
    box(tag + "_Baseboard_Walk", c, ux + LV0 + 0.005, ux + LV0 + 0.02, -4.45, 5.60, zb, zb + 0.08, M("MAT_A2_TrimChocolate"))

    # ---- front door (0.9 m wide)
    box(tag + "_FrontDoorPanel", c, ux + 0.40, ux + 1.30, YF + 0.05, YF + 0.10, zb + 0.02, zb + 2.12, M("MAT_A2_FrontDoorBeige"), 0.01)
    box(tag + "_FrontDoorFrameT", c, ux + 0.36, ux + 1.34, YF - 0.01, YFIN + 0.01, zb + 2.12, zb + 2.30, M("MAT_A2_TrimChocolate"))
    box(tag + "_FrontDoorFrameL", c, ux + 0.36, ux + 0.40, YF - 0.01, YFIN + 0.01, zb, zb + 2.12, M("MAT_A2_TrimChocolate"))
    box(tag + "_FrontDoorFrameR", c, ux + 1.30, ux + 1.34, YF - 0.01, YFIN + 0.01, zb, zb + 2.12, M("MAT_A2_TrimChocolate"))
    box(tag + "_FrontDoorHandle", c, ux + 1.14, ux + 1.24, YF + 0.03, YF + 0.07, zb + 1.00, zb + 1.05, M("MAT_A2_Chrome"))
    box(tag + "_FrontDoorPeep", c, ux + 0.82, ux + 0.86, YF + 0.045, YF + 0.055, zb + 1.52, zb + 1.56, M("MAT_A2_Chrome"))
    # ---- windows + curtains
    window_x(tag + "_WinLiving", doors, ux + 4.25, ux + 7.55, YF + 0.075, zb + 0.80, zb + 2.05, M("MAT_A2_AluFrame"), M("MAT_A2_GlassReflect"))
    window_x(tag + "_WinBedroom", doors, ux + 8.85, ux + 11.75, YF + 0.075, zb + 0.80, zb + 2.05, M("MAT_A2_AluFrame"), M("MAT_A2_GlassReflect"))
    box(tag + "_CurtainLiving", c, ux + 4.29, ux + 7.51, YFIN - 0.05, YFIN - 0.03, zb + 0.10, zb + 2.28, M("MAT_A2_SheerCurtain"))
    box(tag + "_CurtainBedroom", c, ux + 8.89, ux + 11.71, YFIN - 0.05, YFIN - 0.03, zb + 0.10, zb + 2.28, M("MAT_A2_SheerCurtain"))
    box(tag + "_CurtainRail", c, ux + 4.20, ux + 11.80, YFIN - 0.07, YFIN - 0.05, zb + 2.28, zb + 2.32, M("MAT_A2_AluFrame"))
    sliding_door(tag + "_BackSliding", doors, ux + 4.20, ux + 7.20, YBIN + 0.075, zb, zb + 2.25, M("MAT_A2_AluFrame"), M("MAT_A2_GlassReflect"))
    window_x(tag + "_WinBedBack", doors, ux + 8.85, ux + 11.75, YBIN + 0.075, zb + 0.80, zb + 2.10, M("MAT_A2_AluFrame"), M("MAT_A2_GlassReflect"))
    box(tag + "_CurtainBack", c, ux + 6.65, ux + 7.20, YBIN + 0.03, YBIN + 0.05, zb + 0.10, zb + 2.28, M("MAT_A2_SheerCurtain"))

    # ---- GENKAN (x 0.08..3.40, y -4.50..-1.90)
    box(tag + "_ShoeCabinet", c, ux + 0.10, ux + 0.54, YFIN + 0.05, -2.10, zb + 0.02, zb + 0.92, M("MAT_A2_FurnitureWood"), 0.01)
    box(tag + "_ShoeCabinetTop", c, ux + 0.08, ux + 0.56, YFIN + 0.03, -2.08, zb + 0.92, zb + 0.96, M("MAT_A2_LightOakWood"))
    box(tag + "_Shoe_0", c, ux + 0.76, ux + 0.92, -2.72, -2.36, zb + 0.02, zb + 0.10, M("MAT_A2_DarkWood"))
    box(tag + "_Shoe_1", c, ux + 0.98, ux + 1.14, -2.70, -2.34, zb + 0.02, zb + 0.10, M("MAT_A2_DarkWood"))
    cyl(tag + "_UmbrellaStand", c, ux + 3.08, YFIN + 0.26, zb + 0.02, zb + 0.50, 0.08, M("MAT_A2_DarkMetal"))
    box(tag + "_StepMat", c, ux + 0.72, ux + 1.85, -4.05, -3.38, zb + 0.02, zb + 0.035, M("MAT_A2_FabricWarm"))

    # ---- KITCHEN / PANTRY (x 0.08..3.40, y -1.90..2.10)
    box(tag + "_KitchenCab", c, ux + 0.08, ux + 0.74, -1.85, 1.25, zb + 0.02, zb + 0.80, M("MAT_A2_FurnitureWood"), 0.01)
    box(tag + "_KitchenTop", c, ux + 0.06, ux + 0.76, -1.87, 1.27, zb + 0.80, zb + 0.85, M("MAT_A2_Stainless"), 0.01)
    box(tag + "_SinkBasin", c, ux + 0.18, ux + 0.64, -1.65, -0.95, zb + 0.845, zb + 0.86, M("MAT_A2_Chrome"))
    cyl(tag + "_FaucetStem", c, ux + 0.12, -1.30, zb + 0.85, zb + 1.10, 0.017, M("MAT_A2_Chrome"))
    cyl(tag + "_FaucetSpout", c, ux + 0.20, -1.30, zb + 1.06, zb + 1.10, 0.017, M("MAT_A2_Chrome"), axis='x')
    box(tag + "_StoveTop", c, ux + 0.14, ux + 0.70, -0.70, 0.05, zb + 0.85, zb + 0.87, M("MAT_A2_DarkMetal"))
    cyl(tag + "_Burner_0", c, ux + 0.42, -0.52, zb + 0.87, zb + 0.885, 0.11, M("MAT_A2_DarkMetal"))
    cyl(tag + "_Burner_1", c, ux + 0.42, -0.13, zb + 0.87, zb + 0.885, 0.11, M("MAT_A2_DarkMetal"))
    box(tag + "_RangeHoodBox", c, ux + 0.08, ux + 0.62, -0.75, 0.10, zb + 1.78, zb + 1.96, M("MAT_A2_Stainless"), 0.01)
    box(tag + "_RangeHoodDuct", c, ux + 0.20, ux + 0.46, -0.42, -0.22, zb + 1.96, zt, M("MAT_A2_Stainless"))
    box(tag + "_WallCabinet", c, ux + 0.08, ux + 0.46, -1.85, -0.90, zb + 1.50, zb + 2.10, M("MAT_A2_FurnitureWood"), 0.01)
    # fridge against the service partition at the back of the kitchen
    box(tag + "_Fridge", c, ux + 2.68, ux + 3.34, 1.20, 1.86, zb + 0.02, zb + 1.64, M("MAT_A2_WhitePaint"), 0.02)
    box(tag + "_FridgeSeam", c, ux + 2.665, ux + 2.68, 1.22, 1.84, zb + 0.98, zb + 1.00, M("MAT_A2_DarkMetal"))
    box(tag + "_FridgeHandle", c, ux + 2.645, ux + 2.665, 1.48, 1.52, zb + 1.05, zb + 1.40, M("MAT_A2_Chrome"))
    # dining table + 3 stools
    box(tag + "_DiningTop", c, ux + 1.65, ux + 2.85, -0.05, 1.15, zb + 0.74, zb + 0.78, M("MAT_A2_LightOakWood"), 0.01)
    for k, (lx, ly) in enumerate([(1.70, 0.00), (2.76, 0.00), (1.70, 1.06), (2.76, 1.06)]):
        box(tag + "_DiningLeg%d" % k, c, ux + lx, ux + lx + 0.045, ly, ly + 0.045, zb, zb + 0.74, M("MAT_A2_DarkWood"))
    cyl(tag + "_Stool_0", c, ux + 1.32, 0.30, zb, zb + 0.47, 0.17, M("MAT_A2_FurnitureWood"), segs=20)
    cyl(tag + "_Stool_1", c, ux + 1.32, 0.80, zb, zb + 0.47, 0.17, M("MAT_A2_FurnitureWood"), segs=20)
    cyl(tag + "_Stool_2", c, ux + 2.25, -0.37, zb, zb + 0.47, 0.17, M("MAT_A2_FurnitureWood"), segs=20)

    # ---- K. MANDI / TOILET (x 0.08..3.40, y 2.10..5.70)
    box(tag + "_TubOuter", c, ux + 0.10, ux + 1.35, 3.70, 5.50, zb + 0.02, zb + 0.55, M("MAT_A2_WhitePaint"), 0.02)
    box(tag + "_TubInner", c, ux + 0.18, ux + 1.27, 3.78, 5.42, zb + 0.52, zb + 0.56, M("MAT_A2_BathTileBeige"))
    box(tag + "_TubRim", c, ux + 0.10, ux + 1.35, 3.70, 5.50, zb + 0.55, zb + 0.58, M("MAT_A2_WhitePaint"))
    box(tag + "_WasherBody", c, ux + 0.15, ux + 0.90, 2.18, 2.86, zb + 0.02, zb + 0.90, M("MAT_A2_WhitePaint"), 0.02)
    cyl(tag + "_WasherDoor", c, ux + 0.525, 2.872, zb + 0.505, zb + 0.535, 0.23, M("MAT_A2_DarkMetal"), axis='y', segs=24)
    cyl(tag + "_WasherGlass", c, ux + 0.525, 2.892, zb + 0.498, zb + 0.512, 0.16, M("MAT_A2_GlassReflect"), axis='y', segs=24)
    box(tag + "_VanityCab", c, ux + 2.50, ux + 3.34, 2.20, 2.98, zb + 0.55, zb + 0.80, M("MAT_A2_WhitePaint"), 0.01)
    box(tag + "_VanityBasin", c, ux + 2.56, ux + 3.28, 2.26, 2.92, zb + 0.80, zb + 0.86, M("MAT_A2_Ceramic"))
    box(tag + "_BathMirror", c, ux + 3.385, ux + 3.40, 2.25, 2.95, zb + 1.05, zb + 1.75, M("MAT_A2_Mirror"))
    box(tag + "_ToiletBase", c, ux + 2.44, ux + 3.02, 4.40, 5.00, zb + 0.02, zb + 0.42, M("MAT_A2_WhitePaint"), 0.02)
    box(tag + "_ToiletTank", c, ux + 2.98, ux + 3.34, 4.35, 5.05, zb + 0.42, zb + 0.88, M("MAT_A2_WhitePaint"), 0.01)
    box(tag + "_ToiletSeat", c, ux + 2.42, ux + 3.04, 4.38, 5.02, zb + 0.42, zb + 0.46, M("MAT_A2_Ceramic"))
    box(tag + "_BathDoorPanel", c, ux + 3.42, ux + 3.46, 3.35, 4.25, zb + 0.02, zb + 2.08, M("MAT_A2_FrontDoorBeige"), 0.005)
    box(tag + "_BathDoorHandle", c, ux + 3.40, ux + 3.47, 4.16, 4.20, zb + 0.98, zb + 1.06, M("MAT_A2_Chrome"))

    # ---- LIVING (x 3.48..8.30, y -4.50..5.70)
    # clear walkway lane: x 3.48..4.68 (1.2 m) from the genkan opening to the balcony door
    # sofa 1 (back to the walkway, faces the TV on the right wall)
    box(tag + "_Sofa1Base", c, ux + 4.68, ux + 5.60, -4.30, -0.70, zb + 0.10, zb + 0.42, M("MAT_A2_FabricCream"), 0.03)
    box(tag + "_Sofa1Back", c, ux + 4.68, ux + 4.84, -4.30, -0.70, zb + 0.42, zb + 0.94, M("MAT_A2_FabricCream"), 0.03)
    box(tag + "_Sofa1ArmL", c, ux + 4.68, ux + 5.60, -4.30, -4.14, zb + 0.42, zb + 0.68, M("MAT_A2_FabricCream"), 0.02)
    box(tag + "_Sofa1ArmR", c, ux + 4.68, ux + 5.60, -0.86, -0.70, zb + 0.42, zb + 0.68, M("MAT_A2_FabricCream"), 0.02)
    box(tag + "_Sofa1Cushion0", c, ux + 4.86, ux + 5.52, -4.08, -2.56, zb + 0.42, zb + 0.56, M("MAT_A2_FabricWarm"), 0.03)
    box(tag + "_Sofa1Cushion1", c, ux + 4.86, ux + 5.52, -2.50, -0.94, zb + 0.42, zb + 0.56, M("MAT_A2_FabricWarm"), 0.03)
    # coffee table
    box(tag + "_CoffeeTableTop", c, ux + 6.10, ux + 6.75, -3.55, -1.55, zb + 0.38, zb + 0.42, M("MAT_A2_LightOakWood"), 0.01)
    for k, (lx, ly) in enumerate([(6.14, -3.50), (6.71, -3.50), (6.14, -1.60), (6.71, -1.60)]):
        box(tag + "_CoffeeTableLeg%d" % k, c, ux + lx - 0.02, ux + lx + 0.02, ly - 0.02, ly + 0.02, zb, zb + 0.38, M("MAT_A2_DarkWood"))
    box(tag + "_Mug", c, ux + 6.38, ux + 6.47, -2.70, -2.61, zb + 0.42, zb + 0.51, M("MAT_A2_Ceramic"))
    # TV stand + TV on the bedroom partition (faces the sofa)
    box(tag + "_TVStand", c, ux + 7.84, ux + 8.30, -3.85, -1.25, zb + 0.02, zb + 0.50, M("MAT_A2_DarkWood"), 0.01)
    box(tag + "_TVStandShelf", c, ux + 7.86, ux + 8.30, -3.80, -1.30, zb + 0.20, zb + 0.23, M("MAT_A2_FurnitureWood"))
    box(tag + "_TVFoot", c, ux + 8.02, ux + 8.20, -2.90, -2.30, zb + 0.50, zb + 0.54, M("MAT_A2_DarkMetal"))
    box(tag + "_TVNeck", c, ux + 8.08, ux + 8.14, -2.66, -2.54, zb + 0.54, zb + 0.64, M("MAT_A2_DarkMetal"))
    box(tag + "_TVBody", c, ux + 8.18, ux + 8.24, -3.30, -1.80, zb + 0.62, zb + 1.44, M("MAT_A2_DarkMetal"))
    box(tag + "_TVScreen", c, ux + 8.165, ux + 8.18, -3.27, -1.83, zb + 0.65, zb + 1.41, M("MAT_A2_TVGlowUI"))
    # sofa 3 in the back half, facing the front door
    box(tag + "_Sofa3Base", c, ux + 5.35, ux + 7.65, 2.55, 3.40, zb + 0.10, zb + 0.42, M("MAT_A2_FabricCream"), 0.03)
    box(tag + "_Sofa3Back", c, ux + 5.35, ux + 7.65, 3.24, 3.40, zb + 0.42, zb + 0.94, M("MAT_A2_FabricCream"), 0.03)
    box(tag + "_Sofa3ArmL", c, ux + 5.35, ux + 5.51, 2.55, 3.40, zb + 0.42, zb + 0.68, M("MAT_A2_FabricCream"), 0.02)
    box(tag + "_Sofa3ArmR", c, ux + 7.49, ux + 7.65, 2.55, 3.40, zb + 0.42, zb + 0.68, M("MAT_A2_FabricCream"), 0.02)
    box(tag + "_Sofa3Cushion0", c, ux + 5.54, ux + 6.46, 2.60, 3.22, zb + 0.42, zb + 0.56, M("MAT_A2_FabricWarm"), 0.03)
    box(tag + "_Sofa3Cushion1", c, ux + 6.50, ux + 7.42, 2.60, 3.22, zb + 0.42, zb + 0.56, M("MAT_A2_FabricWarm"), 0.03)
    # bookshelf on the right wall near the balcony door
    box(tag + "_Bookshelf", c, ux + 7.94, ux + 8.30, 3.70, 5.20, zb + 0.02, zb + 1.80, M("MAT_A2_FurnitureWood"), 0.01)
    for k, zz in enumerate((0.46, 0.90, 1.34)):
        box(tag + "_BookshelfShelf%d" % k, c, ux + 7.92, ux + 7.94, 3.72, 5.18, zb + zz, zb + zz + 0.03, M("MAT_A2_LightOakWood"))
    for k, (by, bz, bm) in enumerate([(3.80, 0.06, "MAT_A2_LaundryCoral"), (3.96, 0.06, "MAT_A2_LaundrySkyBlue"), (4.12, 0.06, "MAT_A2_LaundryBeige"),
                                      (3.80, 0.50, "MAT_A2_LaundrySkyBlue"), (3.97, 0.50, "MAT_A2_LaundryBeige"), (4.14, 0.50, "MAT_A2_LaundryCoral")]):
        box(tag + "_Book%d" % k, c, ux + 7.86, ux + 7.94, by, by + 0.12, zb + bz, zb + bz + 0.30, M(bm))
    # AC indoor on the service wall near the balcony end
    box(tag + "_AC_Body", c, ux + 3.50, ux + 3.78, 4.40, 5.20, zb + 2.18, zb + 2.44, M("MAT_A2_WhitePaint"), 0.02)
    box(tag + "_AC_Louver", c, ux + 3.78, ux + 3.80, 4.43, 5.17, zb + 2.20, zb + 2.26, M("MAT_A2_DarkMetal"))

    # ---- BEDROOM (x 8.38..12.525, y -4.50..5.70)
    box(tag + "_BedFrame", c, ux + 9.10, ux + 11.00, -4.24, -1.94, zb + 0.02, zb + 0.30, M("MAT_A2_DarkWood"), 0.02)
    box(tag + "_BedMattress", c, ux + 9.14, ux + 10.96, -4.20, -1.98, zb + 0.30, zb + 0.55, M("MAT_A2_WhitePaint"), 0.03)
    box(tag + "_BedDuvet", c, ux + 9.12, ux + 10.98, -3.55, -1.96, zb + 0.55, zb + 0.63, M("MAT_A2_FabricBlue"), 0.03)
    box(tag + "_BedPillow0", c, ux + 9.30, ux + 9.98, -4.10, -3.66, zb + 0.55, zb + 0.68, M("MAT_A2_FabricCream"), 0.03)
    box(tag + "_BedPillow1", c, ux + 10.12, ux + 10.80, -4.10, -3.66, zb + 0.55, zb + 0.68, M("MAT_A2_FabricCream"), 0.03)
    box(tag + "_BedHeadboard", c, ux + 9.06, ux + 11.04, -4.30, -4.24, zb + 0.02, zb + 1.08, M("MAT_A2_DarkWood"), 0.02)
    box(tag + "_NightstandL", c, ux + 8.60, ux + 9.00, -4.28, -3.86, zb + 0.02, zb + 0.52, M("MAT_A2_FurnitureWood"), 0.01)
    box(tag + "_NightstandR", c, ux + 11.10, ux + 11.52, -4.28, -3.86, zb + 0.02, zb + 0.52, M("MAT_A2_FurnitureWood"), 0.01)
    cyl(tag + "_BedLampL", c, ux + 8.80, -4.07, zb + 0.52, zb + 0.76, 0.065, M("MAT_A2_WarmLamp"))
    cyl(tag + "_BedLampR", c, ux + 11.31, -4.07, zb + 0.52, zb + 0.76, 0.065, M("MAT_A2_WarmLamp"))
    box(tag + "_Wardrobe", c, ux + 11.92, ux + 12.50, -1.50, 1.20, zb + 0.02, zb + 2.10, M("MAT_A2_FurnitureWood"), 0.01)
    box(tag + "_WardrobeSeam", c, ux + 11.91, ux + 11.92, -0.16, -0.14, zb + 0.04, zb + 2.08, M("MAT_A2_DarkMetal"))
    box(tag + "_WardrobeHandleL", c, ux + 11.89, ux + 11.91, -0.32, -0.27, zb + 1.00, zb + 1.24, M("MAT_A2_Chrome"))
    box(tag + "_WardrobeHandleR", c, ux + 11.89, ux + 11.91, -0.03, 0.02, zb + 1.00, zb + 1.24, M("MAT_A2_Chrome"))
    box(tag + "_VanityTop", c, ux + 9.00, ux + 11.70, 4.80, 5.56, zb + 0.70, zb + 0.74, M("MAT_A2_LightOakWood"), 0.01)
    box(tag + "_VanityLegL", c, ux + 9.02, ux + 9.08, 4.82, 5.54, zb + 0.02, zb + 0.70, M("MAT_A2_DarkWood"))
    box(tag + "_VanityLegR", c, ux + 11.62, ux + 11.68, 4.82, 5.54, zb + 0.02, zb + 0.70, M("MAT_A2_DarkWood"))
    box(tag + "_VanityMirror", c, ux + 9.50, ux + 11.20, YBIN - 0.015, YBIN, zb + 1.00, zb + 1.68, M("MAT_A2_Mirror"))
    box(tag + "_VanityChairSeat", c, ux + 10.05, ux + 10.65, 4.20, 4.70, zb + 0.42, zb + 0.46, M("MAT_A2_FabricWarm"), 0.02)
    box(tag + "_VanityChairBack", c, ux + 10.05, ux + 10.65, 4.18, 4.22, zb + 0.46, zb + 0.94, M("MAT_A2_FabricWarm"), 0.02)
    for k, (lx, ly) in enumerate([(10.08, 4.23), (10.62, 4.23), (10.08, 4.67), (10.62, 4.67)]):
        box(tag + "_VanityChairLeg%d" % k, c, ux + lx - 0.015, ux + lx + 0.015, ly - 0.015, ly + 0.015, zb, zb + 0.42, M("MAT_A2_DarkWood"))
    box(tag + "_AC_BedBody", c, ux + 12.26, ux + 12.52, 2.20, 3.00, zb + 2.18, zb + 2.44, M("MAT_A2_WhitePaint"), 0.02)
    box(tag + "_AC_BedLouver", c, ux + 12.24, ux + 12.26, 2.23, 2.97, zb + 2.20, zb + 2.26, M("MAT_A2_DarkMetal"))

    # ---- INTERIOR STYLING: living / genkan / kitchen / bath / bedroom props
    # living: rug under the coffee table (lane x 3.48..4.68 stays clear)
    box(tag + "_RugLivingOuter", c, ux + 5.78, ux + 7.06, -3.92, -1.32, zb + 0.004, zb + 0.012, M("MAT_A2_LaundryBeige"))
    box(tag + "_RugLivingInner", c, ux + 5.86, ux + 6.98, -3.84, -1.40, zb + 0.012, zb + 0.018, M("MAT_A2_FabricWarm"))
    # throw pillows + folded throw on sofa 1
    box(tag + "_Sofa1PillowA", c, ux + 4.86, ux + 5.00, -4.04, -3.60, zb + 0.56, zb + 0.90, M("MAT_A2_FabricBlue"), 0.03)
    box(tag + "_Sofa1PillowB", c, ux + 4.86, ux + 5.00, -1.36, -0.92, zb + 0.56, zb + 0.90, M("MAT_A2_LaundryCoral"), 0.03)
    box(tag + "_Sofa1Throw", c, ux + 4.90, ux + 5.50, -2.30, -1.72, zb + 0.56, zb + 0.63, M("MAT_A2_LaundrySkyBlue"), 0.01)
    # throw pillows on sofa 3
    box(tag + "_Sofa3PillowA", c, ux + 5.56, ux + 6.00, 3.04, 3.20, zb + 0.56, zb + 0.90, M("MAT_A2_LaundrySkyBlue"), 0.03)
    box(tag + "_Sofa3PillowB", c, ux + 6.96, ux + 7.40, 3.04, 3.20, zb + 0.56, zb + 0.90, M("MAT_A2_LaundryCoral"), 0.03)
    # floor plant in the balcony corner of the living room
    cyl(tag + "_PlantLivingPot", c, ux + 7.70, 5.34, zb + 0.02, zb + 0.36, 0.15, M("MAT_A2_Terracotta"), segs=20)
    sph(tag + "_PlantLivingA", c, ux + 7.70, 5.34, zb + 0.60, 0.20, M("MAT_A2_LeafGreen"))
    sph(tag + "_PlantLivingB", c, ux + 7.62, 5.42, zb + 0.82, 0.15, M("MAT_A2_LeafDark"))
    sph(tag + "_PlantLivingC", c, ux + 7.80, 5.26, zb + 0.78, 0.14, M("MAT_A2_LeafGreen"))
    # floor lamp at the right end of sofa 3
    cyl(tag + "_FloorLampBase", c, ux + 7.78, 2.30, zb + 0.02, zb + 0.05, 0.14, M("MAT_A2_DarkMetal"), segs=20)
    cyl(tag + "_FloorLampPole", c, ux + 7.78, 2.30, zb + 0.05, zb + 1.52, 0.018, M("MAT_A2_DarkMetal"), segs=10)
    cyl(tag + "_FloorLampShade", c, ux + 7.78, 2.30, zb + 1.50, zb + 1.78, 0.15, M("MAT_A2_WarmLamp"), segs=20)
    # framed art on the service wall (x = LV0), between the openings
    for k, (fy0, fy1, art) in enumerate([(-2.80, -2.10, "MAT_A2_LaundrySkyBlue"), (0.20, 0.90, "MAT_A2_FabricWarm"), (1.15, 1.85, "MAT_A2_LaundryCoral")]):
        box(tag + "_Frame%d" % k, c, ux + LV0, ux + LV0 + 0.028, fy0, fy1, zb + 1.45, zb + 2.15, M("MAT_A2_DarkWood"))
        box(tag + "_FrameArt%d" % k, c, ux + LV0 + 0.028, ux + LV0 + 0.032, fy0 + 0.05, fy1 - 0.05, zb + 1.50, zb + 2.10, M(art))
    # wall clock on the bedroom partition, living side (x = LV1)
    cyl(tag + "_WallClockRim", c, 2.60, zb + 1.85, ux + LV1, ux + LV1 + 0.025, 0.16, M("MAT_A2_DarkWood"), axis='x', segs=24)
    cyl(tag + "_WallClockFace", c, 2.60, zb + 1.85, ux + LV1, ux + LV1 + 0.032, 0.14, M("MAT_A2_WhitePaint"), axis='x', segs=24)
    box(tag + "_WallClockHandH", c, ux + LV1 + 0.032, ux + LV1 + 0.036, 2.585, 2.615, zb + 1.85, zb + 1.955, M("MAT_A2_DarkMetal"))
    box(tag + "_WallClockHandM", c, ux + LV1 + 0.032, ux + LV1 + 0.036, 2.60, 2.675, zb + 1.845, zb + 1.855, M("MAT_A2_DarkMetal"))
    # TV stand decor + remote on the coffee table
    box(tag + "_TVSpeaker", c, ux + 7.90, ux + 8.22, -3.80, -3.62, zb + 0.50, zb + 0.70, M("MAT_A2_DarkMetal"), 0.01)
    box(tag + "_TVBook0", c, ux + 7.90, ux + 8.18, -1.62, -1.30, zb + 0.50, zb + 0.54, M("MAT_A2_LaundryCoral"))
    box(tag + "_TVBook1", c, ux + 7.92, ux + 8.16, -1.60, -1.32, zb + 0.54, zb + 0.57, M("MAT_A2_LaundrySkyBlue"))
    box(tag + "_Remote", c, ux + 6.28, ux + 6.42, -2.38, -2.26, zb + 0.42, zb + 0.445, M("MAT_A2_DarkMetal"))
    # ceiling lamp fixtures (geometry) for every lit room
    for nm, fx, fy in (("Room", 5.90, -1.50), ("Hall", 1.70, -1.50), ("Kitchen", 1.80, 0.20), ("Bath", 1.90, 3.90), ("Bedroom", 10.40, 0.80)):
        cyl(tag + "_CeilLamp" + nm, c, ux + fx, fy, zc - 0.05, zc, 0.19, M("MAT_A2_WarmLamp"), segs=24)

    # genkan: key bowl, plant, standing photo on the shoe cabinet top
    cyl(tag + "_KeyBowl", c, ux + 0.30, -2.42, zb + 0.96, zb + 1.00, 0.07, M("MAT_A2_Ceramic"), segs=16)
    cyl(tag + "_GenkanPlantPot", c, ux + 0.30, -2.92, zb + 0.96, zb + 1.06, 0.055, M("MAT_A2_Terracotta"), segs=16)
    sph(tag + "_GenkanPlantLeaves", c, ux + 0.30, -2.92, zb + 1.14, 0.08, M("MAT_A2_LeafGreen"))
    box(tag + "_GenkanPhoto", c, ux + 0.30, ux + 0.33, -3.78, -3.48, zb + 0.96, zb + 1.22, M("MAT_A2_LaundrySkyBlue"))
    box(tag + "_GenkanPhotoBack", c, ux + 0.285, ux + 0.30, -3.80, -3.46, zb + 0.96, zb + 1.24, M("MAT_A2_DarkWood"))

    # kitchen: kettle, cutting board, soap bottles, wall shelf with jars, fruit bowl
    cyl(tag + "_KettleBody", c, ux + 0.42, 0.42, zb + 0.85, zb + 1.00, 0.085, M("MAT_A2_Stainless"), segs=20)
    box(tag + "_KettleHandle", c, ux + 0.50, ux + 0.54, 0.40, 0.44, zb + 0.90, zb + 1.00, M("MAT_A2_DarkMetal"))
    box(tag + "_KettleSpout", c, ux + 0.33, ux + 0.38, 0.41, 0.43, zb + 0.94, zb + 0.98, M("MAT_A2_Stainless"))
    box(tag + "_CuttingBoard", c, ux + 0.20, ux + 0.62, 0.66, 1.06, zb + 0.85, zb + 0.875, M("MAT_A2_LightOakWood"), 0.005)
    box(tag + "_SoapBottleA", c, ux + 0.28, ux + 0.34, -0.86, -0.80, zb + 0.85, zb + 1.04, M("MAT_A2_LaundrySkyBlue"), 0.01)
    box(tag + "_SoapBottleB", c, ux + 0.40, ux + 0.46, -0.86, -0.80, zb + 0.85, zb + 1.01, M("MAT_A2_LaundryCoral"), 0.01)
    box(tag + "_Sponge", c, ux + 0.52, ux + 0.63, -0.88, -0.80, zb + 0.85, zb + 0.90, M("MAT_A2_LaundryBeige"), 0.01)
    box(tag + "_KitchenShelf", c, ux + 0.08, ux + 0.36, 0.42, 1.16, zb + 1.50, zb + 1.535, M("MAT_A2_LightOakWood"), 0.005)
    cyl(tag + "_JarA", c, ux + 0.23, 0.62, zb + 1.535, zb + 1.70, 0.055, M("MAT_A2_Ceramic"), segs=16)
    cyl(tag + "_JarB", c, ux + 0.23, 0.84, zb + 1.535, zb + 1.66, 0.05, M("MAT_A2_Terracotta"), segs=16)
    cyl(tag + "_JarC", c, ux + 0.23, 1.04, zb + 1.535, zb + 1.72, 0.045, M("MAT_A2_LaundrySkyBlue"), segs=16)
    cyl(tag + "_FruitBowl", c, ux + 2.26, 0.55, zb + 0.78, zb + 0.85, 0.12, M("MAT_A2_Ceramic"), segs=20)
    sph(tag + "_FruitA", c, ux + 2.23, 0.53, zb + 0.875, 0.045, M("MAT_A2_Terracotta"), segs=10, rings=6)
    sph(tag + "_FruitB", c, ux + 2.31, 0.58, zb + 0.875, 0.042, M("MAT_A2_Terracotta"), segs=10, rings=6)
    box(tag + "_TableMug", c, ux + 1.86, ux + 1.94, 0.20, 0.28, zb + 0.78, zb + 0.88, M("MAT_A2_LaundryBeige"), 0.01)

    # bath: floor mat, towel on rail, caddy with shampoo, toothbrush cup
    box(tag + "_BathMat", c, ux + 2.20, ux + 3.05, 3.42, 4.18, zb + 0.02, zb + 0.032, M("MAT_A2_LaundryBeige"))
    box(tag + "_TowelBar", c, ux + 1.10, ux + 1.80, 2.10, 2.14, zb + 1.35, zb + 1.38, M("MAT_A2_Stainless"), 0.01)
    box(tag + "_Towel", c, ux + 1.18, ux + 1.72, 2.13, 2.17, zb + 0.92, zb + 1.36, M("MAT_A2_LaundrySkyBlue"), 0.01)
    box(tag + "_BathCaddy", c, ux + 1.50, ux + 2.10, 5.34, 5.62, zb + 0.02, zb + 0.30, M("MAT_A2_LaundryBeige"), 0.02)
    box(tag + "_ShampooA", c, ux + 1.55, ux + 1.65, 5.42, 5.52, zb + 0.30, zb + 0.52, M("MAT_A2_LaundryCoral"), 0.01)
    box(tag + "_ShampooB", c, ux + 1.72, ux + 1.81, 5.42, 5.51, zb + 0.30, zb + 0.46, M("MAT_A2_LaundrySkyBlue"), 0.01)
    cyl(tag + "_BrushCup", c, ux + 2.66, 2.36, zb + 0.86, zb + 0.99, 0.04, M("MAT_A2_Ceramic"), segs=14)

    # bedroom: folded throw, accent cushion, alarm clock, books, plant, rug runner, wall art
    box(tag + "_BedThrow", c, ux + 9.16, ux + 10.94, -2.46, -2.10, zb + 0.63, zb + 0.70, M("MAT_A2_FabricWarm"), 0.025)
    box(tag + "_BedAccentPillow", c, ux + 9.95, ux + 10.45, -3.52, -3.18, zb + 0.63, zb + 0.74, M("MAT_A2_LaundryCoral"), 0.04)
    box(tag + "_AlarmClock", c, ux + 8.70, ux + 8.86, -4.18, -4.08, zb + 0.52, zb + 0.63, M("MAT_A2_DarkMetal"), 0.01)
    box(tag + "_AlarmClockFace", c, ux + 8.72, ux + 8.84, -4.075, -4.065, zb + 0.54, zb + 0.61, M("MAT_A2_WarmLamp"))
    box(tag + "_VanityBook0", c, ux + 9.20, ux + 9.56, 5.14, 5.44, zb + 0.74, zb + 0.775, M("MAT_A2_LaundrySkyBlue"))
    box(tag + "_VanityBook1", c, ux + 9.22, ux + 9.52, 5.16, 5.42, zb + 0.775, zb + 0.80, M("MAT_A2_LaundryCoral"))
    cyl(tag + "_VanityPlantPot", c, ux + 11.34, 5.22, zb + 0.74, zb + 0.86, 0.055, M("MAT_A2_Terracotta"), segs=16)
    sph(tag + "_VanityPlantLeaves", c, ux + 11.34, 5.22, zb + 0.95, 0.085, M("MAT_A2_LeafGreen"))
    box(tag + "_BedRug", c, ux + 8.46, ux + 9.05, -3.70, -1.30, zb + 0.003, zb + 0.015, M("MAT_A2_FabricWarm"))
    for k, (fy0, fy1, art) in enumerate([(1.80, 2.70, "MAT_A2_LaundrySkyBlue"), (3.05, 3.65, "MAT_A2_FabricWarm")]):
        box(tag + "_BedFrame%d" % k, c, ux + BR1 - 0.03, ux + BR1, fy0, fy1, zb + 1.25, zb + 1.95, M("MAT_A2_DarkWood"))
        box(tag + "_BedFrameArt%d" % k, c, ux + BR1 - 0.034, ux + BR1 - 0.03, fy0 + 0.05, fy1 - 0.05, zb + 1.30, zb + 1.90, M(art))

    # ---- BALCONY (x 3.48..12.525, y 5.85..8.35)
    box(tag + "_BalDeck", c, ux + 3.48, ux + 12.525, YB, YBAL, 0.06, 0.14, M("MAT_A2_FurnitureWood"))
    box(tag + "_BalParapet", c, ux + 3.48, ux + 12.525, YBAL - 0.08, YBAL, 0.14, 1.14, plaster)
    box(tag + "_BalTopRail", c, ux + 3.48, ux + 12.525, YBAL - 0.10, YBAL + 0.02, 1.14, 1.20, M("MAT_A2_TrimChocolate"))
    box(tag + "_BalSideL", c, ux + 3.40, ux + 3.48, YB, YBAL, 0.14, 1.14, plaster)
    box(tag + "_BalSideR", c, ux + 12.525, ux + 12.60, YB, YBAL, 0.14, 1.14, plaster)
    cyl(tag + "_LaundryPole", c, ux + 7.00, 7.85, 1.82 - 2.1, 1.82 + 2.1, 0.02, M("MAT_A2_Stainless"), axis='x')
    cyl(tag + "_LaundryPostL", c, ux + 4.90, 7.85, 0.14, 1.84, 0.02, M("MAT_A2_Stainless"))
    cyl(tag + "_LaundryPostR", c, ux + 9.10, 7.85, 0.14, 1.84, 0.02, M("MAT_A2_Stainless"))
    for k, (lx, matn) in enumerate([(5.30, "MAT_A2_LaundryBeige"), (6.05, "MAT_A2_LaundryCoral"), (6.80, "MAT_A2_LaundrySkyBlue"), (7.55, "MAT_A2_LaundryBeige"), (8.30, "MAT_A2_LaundryCoral")]):
        box(tag + "_LaundryCloth%d" % k, c, ux + lx, ux + lx + 0.55, 7.82, 7.88, 1.26, 1.82, M(matn))
    box(tag + "_ACOutdoor", c, ux + 11.20, ux + 12.30, 7.55, 7.95, 0.14, 0.84, M("MAT_A2_WhitePaint"), 0.02)
    box(tag + "_ACOutdoorGrille", c, ux + 11.27, ux + 11.98, 7.53, 7.55, 0.24, 0.74, M("MAT_A2_DarkMetal"))
    box(tag + "_ACOutdoorPipe", c, ux + 12.20, ux + 12.28, 7.45, 7.55, 0.14, 0.98, M("MAT_A2_WhitePaint"))
    cyl(tag + "_PlantPot", c, ux + 3.88, 7.95, 0.14, 0.40, 0.14, M("MAT_A2_Terracotta"))
    box(tag + "_PlantLeaves", c, ux + 3.72, ux + 4.04, 7.79, 8.11, 0.40, 0.88, M("MAT_A2_LeafGreen"), 0.05)
    box(tag + "_Slipper0", c, ux + 4.15, ux + 4.36, 6.05, 6.36, 0.14, 0.17, M("MAT_A2_FabricWarm"))
    box(tag + "_Slipper1", c, ux + 4.40, ux + 4.61, 6.05, 6.36, 0.14, 0.17, M("MAT_A2_FabricWarm"))

    # ---- lights
    def add_light(nm, x, y, z, energy, color=(1.0, 0.86, 0.70), shadow=True):
        ld = bpy.data.lights.new(nm, 'POINT'); ld.energy = energy; ld.color = color
        ld.use_shadow = shadow
        lo = bpy.data.objects.new(nm, ld); lightcol.objects.link(lo); lo.location = (x, y, z)
    add_light("A2_RoomLight_%d_%d" % (fl, idx), ux + 5.9, -1.5, zb + 2.45, 75)
    add_light("A2_HallLight_%d_%d" % (fl, idx), ux + 1.7, -1.5, zb + 2.45, 55)
    # fill lights for the rooms that had none; no shadow maps keeps the Eevee shadow pool in budget
    add_light("A2_KitchenLight_%d_%d" % (fl, idx), ux + 1.8, 0.2, zb + 2.45, 40, shadow=False)
    add_light("A2_BathLight_%d_%d" % (fl, idx), ux + 1.9, 3.9, zb + 2.45, 42, shadow=False)
    add_light("A2_BedroomLight_%d_%d" % (fl, idx), ux + 10.4, 0.8, zb + 2.45, 55, shadow=False)
    add_light("A2_FloorLampLight_%d_%d" % (fl, idx), ux + 7.78, 2.30, zb + 1.64, 22, shadow=False)
    add_light("A2_BedLampLight_%d_%d" % (fl, idx), ux + 11.31, -4.07, zb + 0.88, 18)
    add_light("A2_BalconyDay_%d_%d" % (fl, idx), ux + 8.0, 7.1, zb + 1.9, 75, (0.85, 0.92, 1.0))

for i in range(N):
    build_unit(i, 0)
    build_unit(i, 1)

import bpy, os, math
from mathutils import Vector

ASSET_BASE = "/home/kar98k/3d-assets/polyhaven"
SRC_COL_NAME = "_AssetSrc"

def ensure_col(name, parent=None):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(c)
    return c

def import_gltf(path, label):
    before = set(bpy.data.objects.keys())
    bpy.ops.import_scene.gltf(filepath=path)
    new_names = [n for n in bpy.data.objects.keys() if n not in before]
    new = [bpy.data.objects[n] for n in new_names]
    src = ensure_col(SRC_COL_NAME)
    src.hide_render = True
    try:
        vl = bpy.context.view_layer.layer_collection
        def hide_layer(layer, name):
            if layer.name == name:
                layer.hide_viewport = True
                return True
            for ch in layer.children:
                if hide_layer(ch, name): return True
            return False
        hide_layer(vl, SRC_COL_NAME)
    except Exception:
        pass
    root = bpy.data.objects.new(label, None)
    src.objects.link(root)
    for o in new:
        for cc in list(o.users_collection):
            try: cc.objects.unlink(o)
            except Exception: pass
        src.objects.link(o)
        if o.parent is None:
            o.parent = root
    return root, [o for o in new if o.type == 'MESH']

def bbox_meshes(meshes):
    xs,ys,zs=[],[],[]
    for o in meshes:
        for corner in o.bound_box:
            w = o.matrix_world @ Vector(corner)
            xs.append(w.x); ys.append(w.y); zs.append(w.z)
    if not xs: return None
    return (min(xs),max(xs),min(ys),max(ys),min(zs),max(zs))

def normalize(root, meshes, target, fit_axes=(0,1,2)):
    bpy.context.view_layer.update()
    bb = bbox_meshes(meshes)
    if not bb: return
    dims = [bb[1]-bb[0], bb[3]-bb[2], bb[5]-bb[4]]
    ratios=[]
    for i in fit_axes:
        t=target[i]; d=dims[i]
        if t and d>1e-6: ratios.append(t/d)
    if not ratios: return
    s = min(ratios)
    root.scale = (s,s,s)
    bpy.context.view_layer.update()
    bb2 = bbox_meshes(meshes)
    if not bb2: return
    cx=(bb2[0]+bb2[1])/2; cy=(bb2[2]+bb2[3])/2; z0=bb2[4]
    root.location.x -= cx
    root.location.y -= cy
    root.location.z -= z0
    bpy.context.view_layer.update()

def normalize_xyz(root, meshes, world_target, swap_xy=False):
    # Fit exact world bbox; swap_xy for the +/-pi/2 Z rotation used at placement.
    bpy.context.view_layer.update()
    bb = bbox_meshes(meshes)
    if not bb: return
    dims = [bb[1]-bb[0], bb[3]-bb[2], bb[5]-bb[4]]
    target = (world_target[1], world_target[0], world_target[2]) if swap_xy else world_target
    root.scale = tuple((t/d if d > 1e-6 else 1.0) for t, d in zip(target, dims))
    bpy.context.view_layer.update()
    bb2 = bbox_meshes(meshes)
    if not bb2: return
    root.location.x -= (bb2[0]+bb2[1])/2
    root.location.y -= (bb2[2]+bb2[3])/2
    root.location.z -= bb2[4]
    bpy.context.view_layer.update()

def place_instance(root, meshes, col, name, loc, rot_z=0, scale_mul=1.0, scale_xyz=None):
    all_objs = [root] + list(root.children_recursive)
    mapping={}
    for o in all_objs:
        o2 = o.copy()
        if o.data: o2.data = o.data
        col.objects.link(o2)
        mapping[o.name]=o2
    for o in all_objs:
        o2=mapping[o.name]
        if o.parent and o.parent.name in mapping:
            o2.parent = mapping[o.parent.name]
    nr = mapping[root.name]
    nr.name = name
    nr.location.x += loc[0]; nr.location.y += loc[1]; nr.location.z += loc[2]
    nr.rotation_euler[2] += rot_z
    if scale_xyz:
        nr.scale = (nr.scale.x*scale_xyz[0], nr.scale.y*scale_xyz[1], nr.scale.z*scale_xyz[2])
    elif scale_mul != 1.0:
        nr.scale = (nr.scale.x*scale_mul, nr.scale.y*scale_mul, nr.scale.z*scale_mul)
    return nr

def remove_by_patterns(col, patterns):
    n=0
    for o in list(col.objects):
        if any(p in o.name for p in patterns):
            bpy.data.objects.remove(o, do_unlink=True); n+=1
    return n

# ---- load & normalize assets (real-world target sizes, meters)
sofa_root, sofa_meshes = import_gltf(os.path.join(ASSET_BASE,"sofa_02/sofa_02_1k.gltf"), "SRC_Sofa02")
normalize(sofa_root, sofa_meshes, (1.6, 0.9, 0.85))

arm_root, arm_meshes = import_gltf(os.path.join(ASSET_BASE,"ArmChair_01/ArmChair_01_1k.gltf"), "SRC_ArmChair")
normalize(arm_root, arm_meshes, (0.85, 0.9, 0.85))

coffee_root, coffee_meshes = import_gltf(os.path.join(ASSET_BASE,"CoffeeTable_01/CoffeeTable_01_1k.gltf"), "SRC_CoffeeTable")
normalize(coffee_root, coffee_meshes, (0.90, 0.55, 0.42))

tvstand_root, tvstand_meshes = import_gltf(os.path.join(ASSET_BASE,"modern_wooden_cabinet/modern_wooden_cabinet_1k.gltf"), "SRC_TVStand")
normalize_xyz(tvstand_root, tvstand_meshes, (1.40, 0.45, 0.50), swap_xy=True)

tv_root, tv_meshes = import_gltf(os.path.join(ASSET_BASE,"Television_01/Television_01_1k.gltf"), "SRC_TV")
normalize_xyz(tv_root, tv_meshes, (0.90, 0.15, 0.60), swap_xy=True)

plant_root, plant_meshes = import_gltf(os.path.join(ASSET_BASE,"potted_plant_04/potted_plant_04_1k.gltf"), "SRC_Plant")
normalize(plant_root, plant_meshes, (0.35, 0.35, 0.90))

plant2_root, plant2_meshes = import_gltf(os.path.join(ASSET_BASE,"potted_plant_02/potted_plant_02_1k.gltf"), "SRC_Plant2")
normalize(plant2_root, plant2_meshes, (0.25, 0.25, 0.45))

shelf_root, shelf_meshes = import_gltf(os.path.join(ASSET_BASE,"wooden_bookshelf_worn/wooden_bookshelf_worn_1k.gltf"), "SRC_Bookshelf")
normalize(shelf_root, shelf_meshes, (0.45, 1.2, 1.8))

side_root, side_meshes = import_gltf(os.path.join(ASSET_BASE,"side_table_01/side_table_01_1k.gltf"), "SRC_SideTable")
normalize(side_root, side_meshes, (0.45, 0.45, 0.50))

desk_lamp_root, desk_lamp_meshes = import_gltf(os.path.join(ASSET_BASE,"desk_lamp_arm_01/desk_lamp_arm_01_1k.gltf"), "SRC_DeskLamp")
normalize(desk_lamp_root, desk_lamp_meshes, (0.20, 0.20, 0.45))

bed_root, bed_meshes = import_gltf(os.path.join(ASSET_BASE,"GothicBed_01/GothicBed_01_1k.gltf"), "SRC_Bed")
normalize(bed_root, bed_meshes, (1.60, 2.10, 1.10))

wardrobe_root, wardrobe_meshes = import_gltf(os.path.join(ASSET_BASE,"vintage_wooden_drawer_01/vintage_wooden_drawer_01_1k.gltf"), "SRC_Wardrobe")
normalize_xyz(wardrobe_root, wardrobe_meshes, (0.70, 1.40, 2.00), swap_xy=True)

vanity_chair_root, vanity_chair_meshes = import_gltf(os.path.join(ASSET_BASE,"WoodenChair_01/WoodenChair_01_1k.gltf"), "SRC_VanityChair")
normalize(vanity_chair_root, vanity_chair_meshes, (0.50, 0.50, 0.90))

cab_root, cab_meshes = import_gltf(os.path.join(ASSET_BASE,"painted_wooden_cabinet/painted_wooden_cabinet_1k.gltf"), "SRC_Cabinet")
normalize(cab_root, cab_meshes, (0.60, 0.90, 0.90))

# ---- place per unit
UX0 = -38.4
UW = 12.6
N = 4
for fl in (0,1):
    zb = 0.16 + fl*3.10
    for idx in range(N):
        tag = ("G" if fl==0 else "U") + str(idx+1)
        col = bpy.data.collections.get("A2_%02d_Unit_%s" % (4 if fl==0 else 5, tag))
        if not col:
            continue
        ux = UX0 + idx*UW

        remove_by_patterns(col, [
            "_Sofa1Base","_Sofa1Back","_Sofa1ArmL","_Sofa1ArmR","_Sofa1Cushion0","_Sofa1Cushion1",
            "_Sofa3Base","_Sofa3Back","_Sofa3ArmL","_Sofa3ArmR","_Sofa3Cushion0","_Sofa3Cushion1",
            "_CoffeeTableTop","_CoffeeTableLeg","_Mug",
            "_TVStand","_TVFoot","_TVNeck","_TVBody","_TVScreen",
            "_Bookshelf","_BookshelfShelf","_Book",
            "_PlantLivingPot","_PlantLivingA","_PlantLivingB","_PlantLivingC",
            "_NightstandL","_NightstandR","_BedLampL","_BedLampR",
            "_FloorLampBase","_FloorLampPole","_FloorLampShade",
            "_GenkanPlantPot","_GenkanPlantLeaves",
            "_VanityPlantPot","_VanityPlantLeaves",
            "_BedFrame","_BedMattress","_BedDuvet","_BedPillow0","_BedPillow1","_BedHeadboard",
            "_Wardrobe","_WardrobeSeam","_WardrobeHandleL","_WardrobeHandleR",
            "_VanityChairSeat","_VanityChairBack","_VanityChairLeg",
            "_ShoeCabinet","_ShoeCabinetTop",
        ])

        # Sofa 1: original footprint x 4.68..5.60 y -4.30..-0.70, facing +x (toward TV/right)
        place_instance(sofa_root, sofa_meshes, col, tag+"_Sofa1Asset", (ux + 5.14, -2.50, zb), rot_z=-math.pi/2, scale_mul=1.25)
        # Sofa 3: x 5.35..7.65 y 2.55..3.40, facing -y (toward front/entry)
        place_instance(sofa_root, sofa_meshes, col, tag+"_Sofa3Asset", (ux + 6.50, 2.98, zb), rot_z=math.pi, scale_mul=1.25)

        place_instance(coffee_root, coffee_meshes, col, tag+"_CoffeeTableAsset", (ux + 6.42, -2.55, zb), rot_z=0)
        place_instance(tvstand_root, tvstand_meshes, col, tag+"_TVStandAsset", (ux + 8.05, -2.55, zb), rot_z=math.pi/2)
        place_instance(tv_root, tv_meshes, col, tag+"_TVAsset", (ux + 8.05, -2.55, zb + 0.40), rot_z=math.pi/2)

        place_instance(shelf_root, shelf_meshes, col, tag+"_BookshelfAsset", (ux + 8.10, 4.45, zb), rot_z=math.pi/2, scale_mul=2.7)
        place_instance(plant_root, plant_meshes, col, tag+"_PlantLivingAsset", (ux + 7.70, 5.34, zb), rot_z=0, scale_mul=1.6)
        place_instance(plant2_root, plant2_meshes, col, tag+"_GenkanPlantAsset", (ux + 0.30, -2.92, zb + 0.96), rot_z=0)

        place_instance(side_root, side_meshes, col, tag+"_NightstandLAsset", (ux + 8.80, -4.07, zb), rot_z=0)
        place_instance(side_root, side_meshes, col, tag+"_NightstandRAsset", (ux + 11.31, -4.07, zb), rot_z=0)
        place_instance(desk_lamp_root, desk_lamp_meshes, col, tag+"_BedLampLAsset", (ux + 8.80, -4.07, zb + 0.50), rot_z=0)
        place_instance(desk_lamp_root, desk_lamp_meshes, col, tag+"_BedLampRAsset", (ux + 11.31, -4.07, zb + 0.50), rot_z=math.pi)
        place_instance(desk_lamp_root, desk_lamp_meshes, col, tag+"_FloorLampAsset", (ux + 7.78, 2.30, zb + 0.04), rot_z=-math.pi/2, scale_mul=2.4)
        place_instance(plant2_root, plant2_meshes, col, tag+"_VanityPlantAsset", (ux + 11.34, 5.22, zb + 0.74), rot_z=0)

        # Bed: center of original bed area
        place_instance(bed_root, bed_meshes, col, tag+"_BedAsset", (ux + 10.05, -3.10, zb), rot_z=math.pi, scale_mul=1.6)
        # Wardrobe against right wall
        place_instance(wardrobe_root, wardrobe_meshes, col, tag+"_WardrobeAsset", (ux + 12.20, -0.15, zb), rot_z=-math.pi/2)
        # Vanity chair
        place_instance(vanity_chair_root, vanity_chair_meshes, col, tag+"_VanityChairAsset", (ux + 10.35, 4.45, zb), rot_z=math.pi, scale_mul=1.0)
        # Genkan shoe cabinet replacement
        place_instance(cab_root, cab_meshes, col, tag+"_ShoeCabinetAsset", (ux + 0.32, -3.10, zb), rot_z=math.pi/2, scale_mul=1.6)

print("ASSET_REPLACE_DONE")

# ---------------------------------------------------------------- cameras
BCX = (UX0 + UXX) / 2          # building centre x = -13.2
BCY = (YF + YBAL) / 2          # building centre y = 1.85
G2X = UX0 + UW + 5.89          # living centre of G2 = -19.91

cam = bpy.data.objects.get("Cam_A2_Studio")
if cam:
    cam.location = (G2X, -4.25, 1.55); cam.rotation_euler = (math.radians(87), 0, 0)
cam = bpy.data.objects.get("Cam_A2_StudioHallway")
if cam:
    cam.location = (G2X, 5.05, 1.55); cam.rotation_euler = (math.radians(87), 0, math.radians(180))
cam = bpy.data.objects.get("Cam_A2_Cutaway")
if cam:
    cam.location = (BCX - 10, BCY - 44, 32); aim(cam, (BCX, BCY, 0.0))
cam = bpy.data.objects.get("Cam_A2_RearBalcony")
if cam:
    cam.location = (0.0, 22.0, 7.0); aim(cam, (-5.0, 7.6, 2.2))
cam = bpy.data.objects.get("Cam_A2_BothHouses")
if cam:
    cam.location = (6.0, -46.0, 15.0); aim(cam, (6.0, 0.0, 3.0))
cam = bpy.data.objects.get("Cam_A2_StreetCorner")
if cam:
    cam.location = (-40.0, -24.0, 9.0); aim(cam, (-5.0, -2.0, 3.0))
cam = bpy.data.objects.get("Cam_A2_StairCanopy")
if cam:
    cam.location = (UX0 - 6.0, 8.0, 5.8); aim(cam, (UX0 - 2.2, 1.5, 3.4))

# ---------------------------------------------------------------- save
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("SAVED", OUT, "objects", len(bpy.data.objects))
