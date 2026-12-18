"""Rebuild the A2 apartment block (8 units) EXTRA BIG for VRoid characters:
1LDK unit 10.8 m wide x 11.15 m deep (interior 9.0 m + 2.0 m back balcony),
4 units per floor, 2 floors = 8 doors. Right edge stays at x=12 next to MommyHouse;
building grows left (to x=-31.2). Corridor, stairs, ground, road, sidewalk and curb follow.
MommyHouse is untouched.
Run: blender -b Apato_Japan_Textured_Scaled_LayoutFix.blend --python apato_rebuild_blueprint_besar2.py
Output: Apato_Japan_Blueprint1LDK_Besar2.blend
"""
import bpy, math
from mathutils import Vector

OUT = "/home/kar98k/Apato_Japan_Blueprint1LDK_Besar2.blend"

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
    """box centered at (cx,cy,cz) with size sx,sy,sz rotated about X by rx (radians)."""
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

def wall_along(name, c, axis, a0, a1, b0, b1, z0, z1, material, gaps=()):
    """Wall along X (axis='x': a=x, b=y) or along Y (axis='y': a=y, b=x).
    gaps: list of (ga0, ga1, gz0, gz1) openings in the wall."""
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
    """Window in a wall that runs along X (wall thickness along Y, centred yc)."""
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
    """2-leaf sliding glass door in a wall along X."""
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
UW = 10.8            # unit width (bigger so every VRoid character / object fits)
N = 4                # units per floor
UXX = 12.0           # building right edge (next to MommyHouse, gap 1.88 m)
UX0 = UXX - N * UW   # building left edge = -31.2
YF, YFIN = -4.65, -4.50   # front facade outer / inner
YBIN, YB = 4.50, 4.65     # back wall inner / outer (interior depth 9.0 m)
YBAL = 6.65               # balcony outer edge (balcony 2.0 m deep)
Z0 = 0.10
ZGF = 0.16
ZCEIL, ZCEIL2 = 2.82, 2.88
Z2F, Z2FTOP = 3.01, 3.17
ZCEILU, ZCEILU2 = 5.83, 5.89
H = 2.66
WT = 0.15
PT = 0.08

# unit interior x layout (local 0..UW)
SX0, SX1 = 0.08, 3.00     # service strip (genkan / kitchen / bath)
LV0, LV1 = 3.08, 7.20     # living
BR0, BR1 = 7.28, 10.725   # bedroom
YG = -2.30                # genkan / kitchen boundary
YK = 1.20                 # kitchen / bath boundary

# ---------------------------------------------------------------- clean old A2
for cn in ["A2_01_Exterior_Shell", "A2_03_Door_Hardware", "A2_Furniture",
           "A2_04_Unit_G1", "A2_04_Unit_G2", "A2_04_Unit_G3", "A2_04_Unit_G4",
           "A2_04_Unit_U1", "A2_04_Unit_U2", "A2_04_Unit_U3", "A2_04_Unit_U4"]:
    clear_col(cn, keep=("A2_ApatoLotGround",) if cn == "A2_01_Exterior_Shell" else ())

for o in list(bpy.data.objects):
    if o.type == 'LIGHT' and o.name.startswith(("A2_RoomLight", "A2_HallLight", "A2_DeskLampLight",
                                                "A2_BedLampLight", "A2_BalconyDay")):
        bpy.data.objects.remove(o, do_unlink=True)

# ---------------------------------------------------------------- corridor / stairs
# Original (LayoutFix) side deck right edge sits at x = -11.17; align it to UX0.
cor = bpy.data.collections["A2_02_Corridor_Stair"]
DX = UX0 - (-11.17)
for o in list(cor.objects):
    if o.name.startswith(("A2_WalkFrontDeck", "A2_WalkColumn", "A2_FrontRail", "A2_RightEndRail")):
        bpy.data.objects.remove(o, do_unlink=True)
for o in list(cor.objects):
    if o.parent is None:
        o.location.x += DX

rail = M("MAT_A2_RailBronzeSteel")
# new front gallery along the wider building
box("A2_WalkFrontDeck", cor, UX0, UXX, -6.61, -4.70, 2.98, 3.17, M("MAT_A2_ConcretePBR"))
NCOL = 10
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
NEWL = -40.0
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

# roof (gable, ridge along X)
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
        # front wall: door, living window, bedroom window
        gaps = [(ux + 0.36, ux + 1.34, ZGF + off, ZGF + off + 2.14),
                (ux + 3.45, ux + 6.85, ZGF + off + 0.80, ZGF + off + 2.00),
                (ux + 7.75, ux + 10.15, ZGF + off + 0.80, ZGF + off + 2.00)]
        wall_along("A2_FrontWall_%d_%d" % (fl, i), shell, 'x', ux, ux + UW, YF, YFIN, zb, zt, plaster, gaps)
        wall_along("A2_FrontClad_%d_%d" % (fl, i), shell, 'x', ux, ux + UW, YF - 0.03, YF, zb, zt, siding, gaps)
        # back wall: sliding door + bedroom window
        gapsb = [(ux + 3.80, ux + 6.60, ZGF + off, ZGF + off + 2.20),
                 (ux + 7.75, ux + 10.15, ZGF + off + 0.80, ZGF + off + 2.05)]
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

# ---------------------------------------------------------------- per-unit build
def build_unit(idx, fl):
    """idx 0..3 left->right, fl 0=ground, 1=upper."""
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
    wall_along(tag + "_WallService", c, 'y', YFIN, YBIN, ux + SX1, ux + LV0, zb, zt, plaster,
               [(YFIN + 0.25, -2.95, zb, zb + 2.30),      # genkan -> living opening
                (-1.70, -0.70, zb, zb + 2.10),            # kitchen door
                (2.20, 3.20, zb, zb + 2.10)])             # bath door
    wall_along(tag + "_WallGenkan", c, 'x', ux + SX0, ux + SX1, YG - 0.08, YG, zb, zt, plaster)
    wall_along(tag + "_WallKitchen", c, 'x', ux + SX0, ux + SX1, YK - 0.08, YK, zb, zt, plaster)
    wall_along(tag + "_WallBedroom", c, 'y', YFIN, YBIN, ux + LV1, ux + BR0, zb, zt, plaster,
               [(-3.60, -1.70, zb, zb + 2.20)])
    box(tag + "_SlidingDoorLeaf", c, ux + LV1 + 0.02, ux + LV1 + 0.06, -3.64, -2.65, zb + 0.02, zb + 2.16, M("MAT_A2_FurnitureWood"), 0.01)
    box(tag + "_SlidingDoorHandle", c, ux + LV1, ux + LV1 + 0.08, -2.78, -2.74, zb + 0.95, zb + 1.15, M("MAT_A2_Chrome"))
    box(tag + "_Baseboard_L", c, ux + LV0 + 0.005, ux + LV0 + 0.02, -3.55, -1.75, zb, zb + 0.08, M("MAT_A2_TrimChocolate"))
    box(tag + "_Baseboard_R", c, ux + LV1 - 0.02, ux + LV1 - 0.005, -3.55, -1.75, zb, zb + 0.08, M("MAT_A2_TrimChocolate"))

    # ---- front door (0.9 m wide) ----
    box(tag + "_FrontDoorPanel", c, ux + 0.40, ux + 1.30, YF + 0.05, YF + 0.10, zb + 0.02, zb + 2.12, M("MAT_A2_FrontDoorBeige"), 0.01)
    box(tag + "_FrontDoorFrameT", c, ux + 0.36, ux + 1.34, YF - 0.01, YFIN + 0.01, zb + 2.12, zb + 2.30, M("MAT_A2_TrimChocolate"))
    box(tag + "_FrontDoorFrameL", c, ux + 0.36, ux + 0.40, YF - 0.01, YFIN + 0.01, zb, zb + 2.12, M("MAT_A2_TrimChocolate"))
    box(tag + "_FrontDoorFrameR", c, ux + 1.30, ux + 1.34, YF - 0.01, YFIN + 0.01, zb, zb + 2.12, M("MAT_A2_TrimChocolate"))
    box(tag + "_FrontDoorHandle", c, ux + 1.14, ux + 1.24, YF + 0.03, YF + 0.07, zb + 1.00, zb + 1.05, M("MAT_A2_Chrome"))
    box(tag + "_FrontDoorPeep", c, ux + 0.82, ux + 0.86, YF + 0.045, YF + 0.055, zb + 1.52, zb + 1.56, M("MAT_A2_Chrome"))
    # ---- front windows + curtains
    window_x(tag + "_WinLiving", doors, ux + 3.45, ux + 6.85, YF + 0.075, zb + 0.80, zb + 2.00, M("MAT_A2_AluFrame"), M("MAT_A2_GlassReflect"))
    window_x(tag + "_WinBedroom", doors, ux + 7.75, ux + 10.15, YF + 0.075, zb + 0.80, zb + 2.00, M("MAT_A2_AluFrame"), M("MAT_A2_GlassReflect"))
    box(tag + "_CurtainLiving", c, ux + 3.49, ux + 6.81, YFIN - 0.05, YFIN - 0.03, zb + 0.10, zb + 2.28, M("MAT_A2_SheerCurtain"))
    box(tag + "_CurtainBedroom", c, ux + 7.79, ux + 10.11, YFIN - 0.05, YFIN - 0.03, zb + 0.10, zb + 2.28, M("MAT_A2_SheerCurtain"))
    box(tag + "_CurtainRail", c, ux + 3.40, ux + 10.20, YFIN - 0.07, YFIN - 0.05, zb + 2.28, zb + 2.32, M("MAT_A2_AluFrame"))
    # ---- back sliding door + bedroom window
    sliding_door(tag + "_BackSliding", doors, ux + 3.80, ux + 6.60, YBIN + 0.075, zb, zb + 2.20, M("MAT_A2_AluFrame"), M("MAT_A2_GlassReflect"))
    window_x(tag + "_WinBedBack", doors, ux + 7.75, ux + 10.15, YBIN + 0.075, zb + 0.80, zb + 2.05, M("MAT_A2_AluFrame"), M("MAT_A2_GlassReflect"))
    box(tag + "_CurtainBack", c, ux + 6.05, ux + 6.60, YBIN + 0.03, YBIN + 0.05, zb + 0.10, zb + 2.28, M("MAT_A2_SheerCurtain"))

    # ---- GENKAN (x 0.08..3.00, y -4.50..-2.30)
    box(tag + "_ShoeCabinet", c, ux + 0.10, ux + 0.52, YFIN + 0.05, -2.58, zb + 0.02, zb + 0.92, M("MAT_A2_FurnitureWood"), 0.01)
    box(tag + "_ShoeCabinetTop", c, ux + 0.08, ux + 0.54, YFIN + 0.03, -2.56, zb + 0.92, zb + 0.96, M("MAT_A2_LightOakWood"))
    box(tag + "_Shoe_0", c, ux + 0.74, ux + 0.90, -3.12, -2.76, zb + 0.02, zb + 0.10, M("MAT_A2_DarkWood"))
    box(tag + "_Shoe_1", c, ux + 0.96, ux + 1.12, -3.10, -2.74, zb + 0.02, zb + 0.10, M("MAT_A2_DarkWood"))
    cyl(tag + "_UmbrellaStand", c, ux + 2.70, YFIN + 0.26, zb + 0.02, zb + 0.50, 0.08, M("MAT_A2_DarkMetal"))
    box(tag + "_StepMat", c, ux + 0.70, ux + 1.80, -4.05, -3.40, zb + 0.02, zb + 0.035, M("MAT_A2_FabricWarm"))

    # ---- KITCHEN / PANTRY (x 0.08..3.00, y -2.30..1.20)
    box(tag + "_KitchenCab", c, ux + 0.08, ux + 0.72, -2.25, 0.55, zb + 0.02, zb + 0.80, M("MAT_A2_FurnitureWood"), 0.01)
    box(tag + "_KitchenTop", c, ux + 0.06, ux + 0.74, -2.27, 0.57, zb + 0.80, zb + 0.85, M("MAT_A2_Stainless"), 0.01)
    box(tag + "_SinkBasin", c, ux + 0.18, ux + 0.62, -2.05, -1.40, zb + 0.845, zb + 0.86, M("MAT_A2_Chrome"))
    cyl(tag + "_FaucetStem", c, ux + 0.12, -1.72, zb + 0.85, zb + 1.10, 0.017, M("MAT_A2_Chrome"))
    cyl(tag + "_FaucetSpout", c, ux + 0.20, -1.72, zb + 1.06, zb + 1.10, 0.017, M("MAT_A2_Chrome"), axis='x')
    box(tag + "_StoveTop", c, ux + 0.14, ux + 0.68, -1.15, -0.45, zb + 0.85, zb + 0.87, M("MAT_A2_DarkMetal"))
    cyl(tag + "_Burner_0", c, ux + 0.41, -0.98, zb + 0.87, zb + 0.885, 0.11, M("MAT_A2_DarkMetal"))
    cyl(tag + "_Burner_1", c, ux + 0.41, -0.62, zb + 0.87, zb + 0.885, 0.11, M("MAT_A2_DarkMetal"))
    box(tag + "_RangeHoodBox", c, ux + 0.08, ux + 0.60, -1.20, -0.40, zb + 1.78, zb + 1.96, M("MAT_A2_Stainless"), 0.01)
    box(tag + "_RangeHoodDuct", c, ux + 0.20, ux + 0.46, -0.88, -0.68, zb + 1.96, zt, M("MAT_A2_Stainless"))
    box(tag + "_WallCabinet", c, ux + 0.08, ux + 0.44, -2.25, -1.30, zb + 1.50, zb + 2.10, M("MAT_A2_FurnitureWood"), 0.01)
    box(tag + "_Fridge", c, ux + 2.30, ux + 2.96, -2.26, -1.62, zb + 0.02, zb + 1.62, M("MAT_A2_WhitePaint"), 0.02)
    box(tag + "_FridgeSeam", c, ux + 2.285, ux + 2.30, -2.24, -1.64, zb + 0.98, zb + 1.00, M("MAT_A2_DarkMetal"))
    box(tag + "_FridgeHandle", c, ux + 2.265, ux + 2.285, -1.90, -1.86, zb + 1.05, zb + 1.38, M("MAT_A2_Chrome"))
    box(tag + "_DiningTop", c, ux + 1.45, ux + 2.55, -0.65, 0.45, zb + 0.74, zb + 0.78, M("MAT_A2_LightOakWood"), 0.01)
    for k, (lx, ly) in enumerate([(1.50, -0.60), (2.46, -0.60), (1.50, 0.36), (2.46, 0.36)]):
        box(tag + "_DiningLeg%d" % k, c, ux + lx, ux + lx + 0.045, ly, ly + 0.045, zb, zb + 0.74, M("MAT_A2_DarkWood"))
    cyl(tag + "_Stool_0", c, ux + 1.18, -0.32, zb, zb + 0.47, 0.17, M("MAT_A2_FurnitureWood"), segs=20)
    cyl(tag + "_Stool_1", c, ux + 1.18, 0.14, zb, zb + 0.47, 0.17, M("MAT_A2_FurnitureWood"), segs=20)
    cyl(tag + "_Stool_2", c, ux + 2.00, -0.96, zb, zb + 0.47, 0.17, M("MAT_A2_FurnitureWood"), segs=20)

    # ---- K. MANDI / TOILET (x 0.08..3.00, y 1.20..4.50)
    box(tag + "_TubOuter", c, ux + 0.10, ux + 1.25, 2.60, 4.30, zb + 0.02, zb + 0.55, M("MAT_A2_WhitePaint"), 0.02)
    box(tag + "_TubInner", c, ux + 0.18, ux + 1.17, 2.68, 4.22, zb + 0.52, zb + 0.56, M("MAT_A2_BathTileBeige"))
    box(tag + "_TubRim", c, ux + 0.10, ux + 1.25, 2.60, 4.30, zb + 0.55, zb + 0.58, M("MAT_A2_WhitePaint"))
    box(tag + "_WasherBody", c, ux + 0.15, ux + 0.87, 1.25, 1.90, zb + 0.02, zb + 0.90, M("MAT_A2_WhitePaint"), 0.02)
    cyl(tag + "_WasherDoor", c, ux + 0.51, 1.912, zb + 0.505, zb + 0.535, 0.22, M("MAT_A2_DarkMetal"), axis='y', segs=24)
    cyl(tag + "_WasherGlass", c, ux + 0.51, 1.932, zb + 0.498, zb + 0.512, 0.15, M("MAT_A2_GlassReflect"), axis='y', segs=24)
    box(tag + "_VanityCab", c, ux + 2.15, ux + 2.94, 1.30, 2.05, zb + 0.55, zb + 0.80, M("MAT_A2_WhitePaint"), 0.01)
    box(tag + "_VanityBasin", c, ux + 2.21, ux + 2.88, 1.36, 1.99, zb + 0.80, zb + 0.86, M("MAT_A2_Ceramic"))
    box(tag + "_BathMirror", c, ux + 2.985, ux + 3.00, 1.35, 2.00, zb + 1.05, zb + 1.72, M("MAT_A2_Mirror"))
    box(tag + "_ToiletBase", c, ux + 2.05, ux + 2.60, 3.20, 3.74, zb + 0.02, zb + 0.42, M("MAT_A2_WhitePaint"), 0.02)
    box(tag + "_ToiletTank", c, ux + 2.58, ux + 2.94, 3.14, 3.80, zb + 0.42, zb + 0.88, M("MAT_A2_WhitePaint"), 0.01)
    box(tag + "_ToiletSeat", c, ux + 2.04, ux + 2.62, 3.18, 3.76, zb + 0.42, zb + 0.46, M("MAT_A2_Ceramic"))
    box(tag + "_BathDoorPanel", c, ux + 3.02, ux + 3.06, 2.25, 3.15, zb + 0.02, zb + 2.08, M("MAT_A2_FrontDoorBeige"), 0.005)
    box(tag + "_BathDoorHandle", c, ux + 3.00, ux + 3.07, 3.06, 3.10, zb + 0.98, zb + 1.06, M("MAT_A2_Chrome"))

    # ---- LIVING (x 3.08..7.20, y -4.50..4.50)
    # sofa 1 (against front wall, faces back)
    box(tag + "_Sofa1Base", c, ux + 3.35, ux + 6.85, -4.38, -3.50, zb + 0.10, zb + 0.42, M("MAT_A2_FabricCream"), 0.03)
    box(tag + "_Sofa1Back", c, ux + 3.35, ux + 6.85, -4.38, -4.22, zb + 0.42, zb + 0.92, M("MAT_A2_FabricCream"), 0.03)
    box(tag + "_Sofa1ArmL", c, ux + 3.35, ux + 3.51, -4.38, -3.50, zb + 0.42, zb + 0.68, M("MAT_A2_FabricCream"), 0.02)
    box(tag + "_Sofa1ArmR", c, ux + 6.69, ux + 6.85, -4.38, -3.50, zb + 0.42, zb + 0.68, M("MAT_A2_FabricCream"), 0.02)
    box(tag + "_Sofa1Cushion0", c, ux + 3.54, ux + 5.04, -4.22, -3.54, zb + 0.42, zb + 0.55, M("MAT_A2_FabricWarm"), 0.03)
    box(tag + "_Sofa1Cushion1", c, ux + 5.16, ux + 6.66, -4.22, -3.54, zb + 0.42, zb + 0.55, M("MAT_A2_FabricWarm"), 0.03)
    # sofa 2 (faces front)
    box(tag + "_Sofa2Base", c, ux + 3.35, ux + 6.85, -2.15, -1.28, zb + 0.10, zb + 0.42, M("MAT_A2_FabricCream"), 0.03)
    box(tag + "_Sofa2Back", c, ux + 3.35, ux + 6.85, -1.44, -1.28, zb + 0.42, zb + 0.92, M("MAT_A2_FabricCream"), 0.03)
    box(tag + "_Sofa2ArmL", c, ux + 3.35, ux + 3.51, -2.15, -1.28, zb + 0.42, zb + 0.68, M("MAT_A2_FabricCream"), 0.02)
    box(tag + "_Sofa2ArmR", c, ux + 6.69, ux + 6.85, -2.15, -1.28, zb + 0.42, zb + 0.68, M("MAT_A2_FabricCream"), 0.02)
    box(tag + "_Sofa2Cushion0", c, ux + 3.54, ux + 5.04, -2.12, -1.44, zb + 0.42, zb + 0.55, M("MAT_A2_FabricWarm"), 0.03)
    box(tag + "_Sofa2Cushion1", c, ux + 5.16, ux + 6.66, -2.12, -1.44, zb + 0.42, zb + 0.55, M("MAT_A2_FabricWarm"), 0.03)
    # coffee table
    box(tag + "_CoffeeTableTop", c, ux + 4.35, ux + 5.85, -3.15, -2.50, zb + 0.38, zb + 0.42, M("MAT_A2_LightOakWood"), 0.01)
    for k, (lx, ly) in enumerate([(4.40, -3.10), (5.80, -3.10), (4.40, -2.55), (5.80, -2.55)]):
        box(tag + "_CoffeeTableLeg%d" % k, c, ux + lx - 0.02, ux + lx + 0.02, ly - 0.02, ly + 0.02, zb, zb + 0.38, M("MAT_A2_DarkWood"))
    box(tag + "_Mug", c, ux + 4.95, ux + 5.04, -2.92, -2.83, zb + 0.42, zb + 0.51, M("MAT_A2_Ceramic"))
    # TV stand + TV on the service wall
    box(tag + "_TVStand", c, ux + 3.10, ux + 3.58, -3.35, -2.15, zb + 0.02, zb + 0.50, M("MAT_A2_DarkWood"), 0.01)
    box(tag + "_TVStandShelf", c, ux + 3.10, ux + 3.56, -3.30, -2.20, zb + 0.20, zb + 0.23, M("MAT_A2_FurnitureWood"))
    box(tag + "_TVFoot", c, ux + 3.24, ux + 3.42, -2.95, -2.63, zb + 0.50, zb + 0.54, M("MAT_A2_DarkMetal"))
    box(tag + "_TVNeck", c, ux + 3.29, ux + 3.35, -2.82, -2.76, zb + 0.54, zb + 0.64, M("MAT_A2_DarkMetal"))
    box(tag + "_TVBody", c, ux + 3.22, ux + 3.28, -3.15, -2.43, zb + 0.62, zb + 1.38, M("MAT_A2_DarkMetal"))
    box(tag + "_TVScreen", c, ux + 3.28, ux + 3.295, -3.12, -2.46, zb + 0.65, zb + 1.35, M("MAT_A2_TVGlowUI"))
    # AC indoor on service wall
    box(tag + "_AC_Body", c, ux + 3.10, ux + 3.38, 0.25, 1.05, zb + 2.18, zb + 2.44, M("MAT_A2_WhitePaint"), 0.02)
    box(tag + "_AC_Louver", c, ux + 3.38, ux + 3.40, 0.28, 1.02, zb + 2.20, zb + 2.26, M("MAT_A2_DarkMetal"))

    # ---- BEDROOM (x 7.28..10.725, y -4.50..4.50)
    box(tag + "_BedFrame", c, ux + 8.00, ux + 9.90, -4.24, -1.94, zb + 0.02, zb + 0.30, M("MAT_A2_DarkWood"), 0.02)
    box(tag + "_BedMattress", c, ux + 8.04, ux + 9.86, -4.20, -1.98, zb + 0.30, zb + 0.55, M("MAT_A2_WhitePaint"), 0.03)
    box(tag + "_BedDuvet", c, ux + 8.02, ux + 9.88, -3.55, -1.96, zb + 0.55, zb + 0.63, M("MAT_A2_FabricBlue"), 0.03)
    box(tag + "_BedPillow0", c, ux + 8.20, ux + 8.88, -4.10, -3.66, zb + 0.55, zb + 0.68, M("MAT_A2_FabricCream"), 0.03)
    box(tag + "_BedPillow1", c, ux + 9.02, ux + 9.70, -4.10, -3.66, zb + 0.55, zb + 0.68, M("MAT_A2_FabricCream"), 0.03)
    box(tag + "_BedHeadboard", c, ux + 7.96, ux + 9.94, -4.30, -4.24, zb + 0.02, zb + 1.08, M("MAT_A2_DarkWood"), 0.02)
    box(tag + "_NightstandL", c, ux + 7.50, ux + 7.90, -4.28, -3.86, zb + 0.02, zb + 0.52, M("MAT_A2_FurnitureWood"), 0.01)
    box(tag + "_NightstandR", c, ux + 10.00, ux + 10.42, -4.28, -3.86, zb + 0.02, zb + 0.52, M("MAT_A2_FurnitureWood"), 0.01)
    cyl(tag + "_BedLampL", c, ux + 7.70, -4.07, zb + 0.52, zb + 0.76, 0.065, M("MAT_A2_WarmLamp"))
    cyl(tag + "_BedLampR", c, ux + 10.21, -4.07, zb + 0.52, zb + 0.76, 0.065, M("MAT_A2_WarmLamp"))
    box(tag + "_Wardrobe", c, ux + 10.12, ux + 10.70, -1.60, 0.60, zb + 0.02, zb + 2.10, M("MAT_A2_FurnitureWood"), 0.01)
    box(tag + "_WardrobeSeam", c, ux + 10.11, ux + 10.12, -0.51, -0.49, zb + 0.04, zb + 2.08, M("MAT_A2_DarkMetal"))
    box(tag + "_WardrobeHandleL", c, ux + 10.09, ux + 10.11, -0.66, -0.61, zb + 1.00, zb + 1.24, M("MAT_A2_Chrome"))
    box(tag + "_WardrobeHandleR", c, ux + 10.09, ux + 10.11, -0.39, -0.34, zb + 1.00, zb + 1.24, M("MAT_A2_Chrome"))
    box(tag + "_VanityTop", c, ux + 7.90, ux + 10.10, 3.60, 4.36, zb + 0.70, zb + 0.74, M("MAT_A2_LightOakWood"), 0.01)
    box(tag + "_VanityLegL", c, ux + 7.92, ux + 7.98, 3.62, 4.34, zb + 0.02, zb + 0.70, M("MAT_A2_DarkWood"))
    box(tag + "_VanityLegR", c, ux + 10.02, ux + 10.08, 3.62, 4.34, zb + 0.02, zb + 0.70, M("MAT_A2_DarkWood"))
    box(tag + "_VanityMirror", c, ux + 8.30, ux + 9.70, YBIN - 0.015, YBIN, zb + 1.00, zb + 1.66, M("MAT_A2_Mirror"))
    box(tag + "_VanityChairSeat", c, ux + 8.75, ux + 9.25, 3.05, 3.50, zb + 0.42, zb + 0.46, M("MAT_A2_FabricWarm"), 0.02)
    box(tag + "_VanityChairBack", c, ux + 8.75, ux + 9.25, 3.03, 3.07, zb + 0.46, zb + 0.92, M("MAT_A2_FabricWarm"), 0.02)
    for k, (lx, ly) in enumerate([(8.78, 3.08), (9.22, 3.08), (8.78, 3.47), (9.22, 3.47)]):
        box(tag + "_VanityChairLeg%d" % k, c, ux + lx - 0.015, ux + lx + 0.015, ly - 0.015, ly + 0.015, zb, zb + 0.42, M("MAT_A2_DarkWood"))
    box(tag + "_AC_BedBody", c, ux + 10.46, ux + 10.72, 1.00, 1.85, zb + 2.18, zb + 2.44, M("MAT_A2_WhitePaint"), 0.02)
    box(tag + "_AC_BedLouver", c, ux + 10.44, ux + 10.46, 1.03, 1.82, zb + 2.20, zb + 2.26, M("MAT_A2_DarkMetal"))

    # ---- BALCONY (x 3.08..10.725, y 4.65..6.65)
    box(tag + "_BalDeck", c, ux + 3.08, ux + 10.725, YB, YBAL, 0.06, 0.14, M("MAT_A2_FurnitureWood"))
    box(tag + "_BalParapet", c, ux + 3.08, ux + 10.725, YBAL - 0.08, YBAL, 0.14, 1.14, plaster)
    box(tag + "_BalTopRail", c, ux + 3.08, ux + 10.725, YBAL - 0.10, YBAL + 0.02, 1.14, 1.20, M("MAT_A2_TrimChocolate"))
    box(tag + "_BalSideL", c, ux + 3.00, ux + 3.08, YB, YBAL, 0.14, 1.14, plaster)
    box(tag + "_BalSideR", c, ux + 10.725, ux + 10.80, YB, YBAL, 0.14, 1.14, plaster)
    cyl(tag + "_LaundryPole", c, ux + 6.20, 6.20, 1.82 - 1.8, 1.82 + 1.8, 0.02, M("MAT_A2_Stainless"), axis='x')
    cyl(tag + "_LaundryPostL", c, ux + 4.40, 6.20, 0.14, 1.84, 0.02, M("MAT_A2_Stainless"))
    cyl(tag + "_LaundryPostR", c, ux + 8.00, 6.20, 0.14, 1.84, 0.02, M("MAT_A2_Stainless"))
    for k, (lx, matn) in enumerate([(4.75, "MAT_A2_LaundryBeige"), (5.45, "MAT_A2_LaundryCoral"), (6.15, "MAT_A2_LaundrySkyBlue"), (6.85, "MAT_A2_LaundryBeige"), (7.55, "MAT_A2_LaundryCoral")]):
        box(tag + "_LaundryCloth%d" % k, c, ux + lx, ux + lx + 0.50, 6.17, 6.23, 1.26, 1.82, M(matn))
    box(tag + "_ACOutdoor", c, ux + 9.55, ux + 10.60, 5.85, 6.25, 0.14, 0.82, M("MAT_A2_WhitePaint"), 0.02)
    box(tag + "_ACOutdoorGrille", c, ux + 9.62, ux + 10.30, 5.83, 5.85, 0.24, 0.72, M("MAT_A2_DarkMetal"))
    box(tag + "_ACOutdoorPipe", c, ux + 10.50, ux + 10.58, 5.75, 5.85, 0.14, 0.96, M("MAT_A2_WhitePaint"))
    cyl(tag + "_PlantPot", c, ux + 3.45, 6.25, 0.14, 0.40, 0.14, M("MAT_A2_Terracotta"))
    box(tag + "_PlantLeaves", c, ux + 3.29, ux + 3.61, 6.09, 6.41, 0.40, 0.88, M("MAT_A2_LeafGreen"), 0.05)
    box(tag + "_Slipper0", c, ux + 3.70, ux + 3.90, 4.80, 5.10, 0.14, 0.17, M("MAT_A2_FabricWarm"))
    box(tag + "_Slipper1", c, ux + 3.94, ux + 4.14, 4.80, 5.10, 0.14, 0.17, M("MAT_A2_FabricWarm"))

    # ---- lights
    def add_light(nm, x, y, z, energy, color=(1.0, 0.86, 0.70)):
        ld = bpy.data.lights.new(nm, 'POINT'); ld.energy = energy; ld.color = color
        lo = bpy.data.objects.new(nm, ld); lightcol.objects.link(lo); lo.location = (x, y, z)
    add_light("A2_RoomLight_%d_%d" % (fl, idx), ux + 5.15, -2.2, zb + 2.45, 70)
    add_light("A2_HallLight_%d_%d" % (fl, idx), ux + 1.5, -1.0, zb + 2.45, 50)
    add_light("A2_BedLampLight_%d_%d" % (fl, idx), ux + 10.21, -4.07, zb + 0.88, 18)
    add_light("A2_BalconyDay_%d_%d" % (fl, idx), ux + 6.8, 5.4, zb + 1.9, 70, (0.85, 0.92, 1.0))

for i in range(N):
    build_unit(i, 0)
    build_unit(i, 1)

# ---------------------------------------------------------------- cameras
BCX = (UX0 + UXX) / 2          # building centre x = -9.6
BCY = (YF + YBAL) / 2          # building centre y = 1.0
G2X = UX0 + UW + 5.15          # living centre of G2 = -15.25

cam = bpy.data.objects.get("Cam_A2_Studio")
if cam:
    cam.location = (G2X, -4.25, 1.55); cam.rotation_euler = (math.radians(87), 0, 0)
cam = bpy.data.objects.get("Cam_A2_StudioHallway")
if cam:
    cam.location = (G2X, 3.6, 1.55); cam.rotation_euler = (math.radians(87), 0, math.radians(180))
cam = bpy.data.objects.get("Cam_A2_Cutaway")
if cam:
    cam.location = (BCX - 8, BCY - 36, 27); aim(cam, (BCX, BCY - 1, 0.0))
cam = bpy.data.objects.get("Cam_A2_RearBalcony")
if cam:
    cam.location = (2.0, 19.0, 6.5); aim(cam, (-4.0, 5.8, 2.2))
cam = bpy.data.objects.get("Cam_A2_BothHouses")
if cam:
    cam.location = (6.0, -40.0, 14.0); aim(cam, (6.0, 0.0, 3.0))
cam = bpy.data.objects.get("Cam_A2_StreetCorner")
if cam:
    cam.location = (-33.0, -22.0, 8.5); aim(cam, (-4.0, -2.0, 3.0))
cam = bpy.data.objects.get("Cam_A2_StairCanopy")
if cam:
    cam.location = (UX0 - 6.0, 8.0, 5.8); aim(cam, (UX0 - 2.2, 1.5, 3.4))

# ---------------------------------------------------------------- save
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("SAVED", OUT, "objects", len(bpy.data.objects))
