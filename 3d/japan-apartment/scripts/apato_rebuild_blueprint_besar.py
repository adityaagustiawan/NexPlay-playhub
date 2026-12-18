"""Rebuild the A2 apartment block (8 units) BIGGER for VRoid characters:
1LDK unit 8.4 m wide x 8.5 m deep (interior 6.6 m + 1.6 m back balcony),
4 units per floor, 2 floors = 8 doors. Right edge stays at x=12 next to MommyHouse;
building grows left (to x=-21.6) and the corridor, ground, road, sidewalk and curb follow.
MommyHouse is untouched.
Run: blender -b Apato_Japan_Textured_Scaled_LayoutFix.blend --python apato_rebuild_blueprint_besar.py
Output: Apato_Japan_Blueprint1LDK_Besar.blend
"""
import bpy, math
from mathutils import Vector

OUT = "/home/kar98k/Apato_Japan_Blueprint1LDK_Besar.blend"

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
    box(name + "_frL", c, x0, x0 + 0.05, yc - t / 2, yc + t / 2, z0, z1, frame_mat)
    box(name + "_frR", c, x1 - 0.05, x1, yc - t / 2, yc + t / 2, z0, z1, frame_mat)
    box(name + "_frB", c, x0, x1, yc - t / 2, yc + t / 2, z0, z0 + 0.05, frame_mat)
    box(name + "_frT", c, x0, x1, yc - t / 2, yc + t / 2, z1 - 0.05, z1, frame_mat)
    if mullion:
        xm = (x0 + x1) / 2
        box(name + "_mul", c, xm - 0.025, xm + 0.025, yc - t / 2, yc + t / 2, z0, z1, frame_mat)

def sliding_door(name, c, x0, x1, yc, z0, z1, frame_mat, glass_mat):
    """2-leaf sliding glass door in a wall along X."""
    w = (x1 - x0) / 2
    for i, (a, b, dy) in enumerate([(x0, x0 + w + 0.03, -0.025), (x0 + w - 0.03, x1, 0.025)]):
        nm = "%s_leaf%d" % (name, i)
        y = yc + dy
        box(nm + "_glass", c, a + 0.05, b - 0.05, y - 0.008, y + 0.008, z0 + 0.06, z1 - 0.06, glass_mat)
        box(nm + "_L", c, a, a + 0.05, y - 0.02, y + 0.02, z0, z1, frame_mat)
        box(nm + "_R", c, b - 0.05, b, y - 0.02, y + 0.02, z0, z1, frame_mat)
        box(nm + "_T", c, a, b, y - 0.02, y + 0.02, z1 - 0.05, z1, frame_mat)
        box(nm + "_B", c, a, b, y - 0.02, y + 0.02, z0, z0 + 0.06, frame_mat)
    box(name + "_track", c, x0, x1, yc - 0.05, yc + 0.05, z1 - 0.02, z1 + 0.04, frame_mat)

def aim(cam, target):
    d = Vector(target) - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

# ---------------------------------------------------------------- constants
UW = 8.4             # unit width (bigger than blueprint 6.0 so VRoid characters fit)
N = 4                # units per floor
UXX = 12.0           # building right edge (next to MommyHouse, gap 1.88 m)
UX0 = UXX - N * UW   # building left edge = -21.6
YF, YFIN = -4.65, -4.50   # front facade outer / inner (aligned to street)
YBIN, YB = 2.10, 2.25     # back wall inner / outer (interior depth 6.6 m)
YBAL = 3.85               # balcony outer edge (balcony 1.6 m deep)
Z0 = 0.10                 # foundation top
ZGF = 0.16                # ground floor finish top
ZCEIL, ZCEIL2 = 2.82, 2.88
Z2F, Z2FTOP = 3.01, 3.17
ZCEILU, ZCEILU2 = 5.83, 5.89
H = 2.66                  # room height
WT = 0.15                 # exterior wall thickness
PT = 0.08                 # interior partition thickness

# unit interior x layout (local 0..UW)
SX0, SX1 = 0.08, 2.40     # service strip (genkan / kitchen / bath)
LV0, LV1 = 2.48, 5.56     # living
BR0, BR1 = 5.64, 8.325    # bedroom
YG = -2.70                # genkan / kitchen boundary
YK = -0.20                # kitchen / bath boundary

# ---------------------------------------------------------------- clean old A2
for cn in ["A2_01_Exterior_Shell", "A2_03_Door_Hardware", "A2_Furniture",
           "A2_04_Unit_G1", "A2_04_Unit_G2", "A2_04_Unit_G3", "A2_04_Unit_G4",
           "A2_04_Unit_U1", "A2_04_Unit_U2", "A2_04_Unit_U3", "A2_04_Unit_U4"]:
    clear_col(cn, keep=("A2_ApatoLotGround",) if cn == "A2_01_Exterior_Shell" else ())

# remove old per-unit lights (keep sun)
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
NCOL = 8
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
NEWL = -29.0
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
# gable end triangles
for gi, gx in enumerate([UX0, UXX]):
    me = bpy.data.meshes.new("A2_Gable_%d" % gi)
    x0, x1 = gx - 0.075, gx + 0.075
    v = [(x0, EAVE_YF, ZCEILU2), (x0, EAVE_YB, ZCEILU2), (x0, RIDGE_Y, RIDGE_Z),
         (x1, EAVE_YF, ZCEILU2), (x1, EAVE_YB, ZCEILU2), (x1, RIDGE_Y, RIDGE_Z)]
    f = [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)]
    me.from_pydata(v, [], f); me.update()
    ob = bpy.data.objects.new("A2_Gable_%d" % gi, me); shell.objects.link(ob)
    me.materials.append(M("MAT_A2_PlasterPBR"))

# exterior walls per unit (plaster core + siding cladding outside)
siding = M("MAT_A2_SidingBeige"); plaster = M("MAT_A2_PlasterPBR")
for i in range(N):
    ux = UX0 + i * UW
    for fl, zb, zt in ((0, Z0, ZCEIL2), (1, Z2F, ZCEILU2)):
        off = 0.0 if fl == 0 else (Z2FTOP - ZGF)
        # front wall: door, living window, bedroom window
        gaps = [(ux + 0.36, ux + 1.34, ZGF + off, ZGF + off + 2.14),
                (ux + 2.80, ux + 5.25, ZGF + off + 0.80, ZGF + off + 1.92),
                (ux + 6.10, ux + 7.90, ZGF + off + 0.80, ZGF + off + 1.92)]
        wall_along("A2_FrontWall_%d_%d" % (fl, i), shell, 'x', ux, ux + UW, YF, YFIN, zb, zt, plaster, gaps)
        wall_along("A2_FrontClad_%d_%d" % (fl, i), shell, 'x', ux, ux + UW, YF - 0.03, YF, zb, zt, siding, gaps)
        # back wall: sliding door + bedroom window
        gapsb = [(ux + 3.00, ux + 5.40, ZGF + off, ZGF + off + 2.15),
                 (ux + 6.15, ux + 7.95, ZGF + off + 0.80, ZGF + off + 1.95)]
        wall_along("A2_BackWall_%d_%d" % (fl, i), shell, 'x', ux, ux + UW, YBIN, YB, zb, zt, plaster, gapsb)
        wall_along("A2_BackClad_%d_%d" % (fl, i), shell, 'x', ux, ux + UW, YB, YB + 0.03, zb, zt, siding, gapsb)
# side walls
for sx, nm in ((UX0, "L"), (UXX, "R")):
    for fl, zb, zt in ((0, Z0, ZCEIL2), (1, Z2F, ZCEILU2)):
        wall_along("A2_SideWall_%s_%d" % (nm, fl), shell, 'y', YF, YBAL, sx - WT, sx, zb, zt, plaster)
        wall_along("A2_SideClad_%s_%d" % (nm, fl), shell, 'y', YF, YBAL, sx - WT - 0.03, sx - WT, zb, zt, siding)
# party walls between units + balcony dividers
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
    # service strip wall (x = SX1..LV0)
    wall_along(tag + "_WallService", c, 'y', YFIN, YBIN, ux + SX1, ux + LV0, zb, zt, plaster,
               [(YFIN + 0.25, -3.10, zb, zb + 2.30),      # genkan -> living opening
                (-2.25, -1.35, zb, zb + 2.10),            # kitchen door
                (0.35, 1.25, zb, zb + 2.10)])             # bath door
    wall_along(tag + "_WallGenkan", c, 'x', ux + SX0, ux + SX1, YG - 0.08, YG, zb, zt, plaster)
    wall_along(tag + "_WallKitchen", c, 'x', ux + SX0, ux + SX1, YK - 0.08, YK, zb, zt, plaster)
    # living / bedroom partition with sliding door opening
    wall_along(tag + "_WallBedroom", c, 'y', YFIN, YBIN, ux + LV1, ux + BR0, zb, zt, plaster,
               [(-3.25, -1.65, zb, zb + 2.20)])
    box(tag + "_SlidingDoorLeaf", c, ux + LV1 + 0.02, ux + LV1 + 0.06, -3.29, -2.44, zb + 0.02, zb + 2.16, M("MAT_A2_FurnitureWood"), 0.01)
    box(tag + "_SlidingDoorHandle", c, ux + LV1, ux + LV1 + 0.08, -2.52, -2.48, zb + 0.95, zb + 1.15, M("MAT_A2_Chrome"))
    # baseboards (living)
    box(tag + "_Baseboard_L", c, ux + LV0 + 0.005, ux + LV0 + 0.02, -3.20, -1.70, zb, zb + 0.08, M("MAT_A2_TrimChocolate"))
    box(tag + "_Baseboard_R", c, ux + LV1 - 0.02, ux + LV1 - 0.005, -3.20, -1.70, zb, zb + 0.08, M("MAT_A2_TrimChocolate"))

    # ---- front door (0.9 m wide)
    box(tag + "_FrontDoorPanel", c, ux + 0.40, ux + 1.30, YF + 0.05, YF + 0.10, zb + 0.02, zb + 2.12, M("MAT_A2_FrontDoorBeige"), 0.01)
    box(tag + "_FrontDoorFrameT", c, ux + 0.36, ux + 1.34, YF - 0.01, YFIN + 0.01, zb + 2.12, zb + 2.30, M("MAT_A2_TrimChocolate"))
    box(tag + "_FrontDoorFrameL", c, ux + 0.36, ux + 0.40, YF - 0.01, YFIN + 0.01, zb, zb + 2.12, M("MAT_A2_TrimChocolate"))
    box(tag + "_FrontDoorFrameR", c, ux + 1.30, ux + 1.34, YF - 0.01, YFIN + 0.01, zb, zb + 2.12, M("MAT_A2_TrimChocolate"))
    box(tag + "_FrontDoorHandle", c, ux + 1.14, ux + 1.24, YF + 0.03, YF + 0.07, zb + 1.00, zb + 1.05, M("MAT_A2_Chrome"))
    box(tag + "_FrontDoorPeep", c, ux + 0.82, ux + 0.86, YF + 0.045, YF + 0.055, zb + 1.52, zb + 1.56, M("MAT_A2_Chrome"))
    # ---- front windows
    window_x(tag + "_WinLiving", doors, ux + 2.80, ux + 5.25, YF + 0.075, zb + 0.80, zb + 1.92, M("MAT_A2_AluFrame"), M("MAT_A2_GlassReflect"))
    window_x(tag + "_WinBedroom", doors, ux + 6.10, ux + 7.90, YF + 0.075, zb + 0.80, zb + 1.92, M("MAT_A2_AluFrame"), M("MAT_A2_GlassReflect"))
    # sheer curtains (front)
    box(tag + "_CurtainLiving", c, ux + 2.84, ux + 5.21, YFIN - 0.05, YFIN - 0.03, zb + 0.10, zb + 2.26, M("MAT_A2_SheerCurtain"))
    box(tag + "_CurtainBedroom", c, ux + 6.14, ux + 7.86, YFIN - 0.05, YFIN - 0.03, zb + 0.10, zb + 2.26, M("MAT_A2_SheerCurtain"))
    box(tag + "_CurtainRail", c, ux + 2.74, ux + 7.96, YFIN - 0.07, YFIN - 0.05, zb + 2.24, zb + 2.28, M("MAT_A2_AluFrame"))
    # ---- back sliding door + bedroom window
    sliding_door(tag + "_BackSliding", doors, ux + 3.00, ux + 5.40, YBIN + 0.075, zb, zb + 2.15, M("MAT_A2_AluFrame"), M("MAT_A2_GlassReflect"))
    window_x(tag + "_WinBedBack", doors, ux + 6.15, ux + 7.95, YBIN + 0.075, zb + 0.80, zb + 1.95, M("MAT_A2_AluFrame"), M("MAT_A2_GlassReflect"))
    box(tag + "_CurtainBack", c, ux + 5.05, ux + 5.40, YBIN + 0.03, YBIN + 0.05, zb + 0.10, zb + 2.26, M("MAT_A2_SheerCurtain"))

    # ---- GENKAN (x 0.08..2.40, y -4.50..-2.70)
    box(tag + "_ShoeCabinet", c, ux + 0.10, ux + 0.50, YFIN + 0.05, -2.95, zb + 0.02, zb + 0.92, M("MAT_A2_FurnitureWood"), 0.01)
    box(tag + "_ShoeCabinetTop", c, ux + 0.08, ux + 0.52, YFIN + 0.03, -2.93, zb + 0.92, zb + 0.96, M("MAT_A2_LightOakWood"))
    box(tag + "_Shoe_0", c, ux + 0.70, ux + 0.84, -3.36, -3.04, zb + 0.02, zb + 0.10, M("MAT_A2_DarkWood"))
    box(tag + "_Shoe_1", c, ux + 0.90, ux + 1.04, -3.34, -3.02, zb + 0.02, zb + 0.10, M("MAT_A2_DarkWood"))
    cyl(tag + "_UmbrellaStand", c, ux + 2.12, YFIN + 0.25, zb + 0.02, zb + 0.50, 0.07, M("MAT_A2_DarkMetal"))
    box(tag + "_StepMat", c, ux + 0.66, ux + 1.70, -4.06, -3.46, zb + 0.02, zb + 0.035, M("MAT_A2_FabricWarm"))

    # ---- KITCHEN / PANTRY (x 0.08..2.40, y -2.70..-0.20)
    box(tag + "_KitchenCab", c, ux + 0.08, ux + 0.70, -2.65, -0.95, zb + 0.02, zb + 0.80, M("MAT_A2_FurnitureWood"), 0.01)
    box(tag + "_KitchenTop", c, ux + 0.06, ux + 0.72, -2.67, -0.93, zb + 0.80, zb + 0.85, M("MAT_A2_Stainless"), 0.01)
    box(tag + "_SinkBasin", c, ux + 0.18, ux + 0.60, -2.45, -1.85, zb + 0.845, zb + 0.86, M("MAT_A2_Chrome"))
    cyl(tag + "_FaucetStem", c, ux + 0.12, -2.15, zb + 0.85, zb + 1.08, 0.015, M("MAT_A2_Chrome"))
    cyl(tag + "_FaucetSpout", c, ux + 0.20, -2.15, zb + 1.05, zb + 1.08, 0.015, M("MAT_A2_Chrome"), axis='x')
    box(tag + "_StoveTop", c, ux + 0.14, ux + 0.64, -1.64, -0.98, zb + 0.85, zb + 0.87, M("MAT_A2_DarkMetal"))
    cyl(tag + "_Burner_0", c, ux + 0.39, -1.47, zb + 0.87, zb + 0.885, 0.10, M("MAT_A2_DarkMetal"))
    cyl(tag + "_Burner_1", c, ux + 0.39, -1.15, zb + 0.87, zb + 0.885, 0.10, M("MAT_A2_DarkMetal"))
    box(tag + "_RangeHoodBox", c, ux + 0.08, ux + 0.56, -1.70, -0.94, zb + 1.78, zb + 1.96, M("MAT_A2_Stainless"), 0.01)
    box(tag + "_RangeHoodDuct", c, ux + 0.20, ux + 0.44, -1.42, -1.22, zb + 1.96, zt, M("MAT_A2_Stainless"))
    box(tag + "_WallCabinet", c, ux + 0.08, ux + 0.42, -2.65, -1.75, zb + 1.50, zb + 2.10, M("MAT_A2_FurnitureWood"), 0.01)
    # fridge against the service partition near the genkan wall
    box(tag + "_Fridge", c, ux + 1.74, ux + 2.38, -2.66, -2.04, zb + 0.02, zb + 1.60, M("MAT_A2_WhitePaint"), 0.02)
    box(tag + "_FridgeSeam", c, ux + 1.73, ux + 1.745, -2.64, -2.06, zb + 0.98, zb + 1.00, M("MAT_A2_DarkMetal"))
    box(tag + "_FridgeHandle", c, ux + 1.71, ux + 1.73, -2.32, -2.28, zb + 1.05, zb + 1.35, M("MAT_A2_Chrome"))
    # small dining table + 2 stools
    box(tag + "_DiningTop", c, ux + 1.15, ux + 2.05, -1.12, -0.36, zb + 0.72, zb + 0.76, M("MAT_A2_LightOakWood"), 0.01)
    for k, (lx, ly) in enumerate([(1.19, -1.08), (1.97, -1.08), (1.19, -0.44), (1.97, -0.44)]):
        box(tag + "_DiningLeg%d" % k, c, ux + lx, ux + lx + 0.04, ly, ly + 0.04, zb, zb + 0.72, M("MAT_A2_DarkWood"))
    cyl(tag + "_Stool_0", c, ux + 0.88, -0.92, zb, zb + 0.46, 0.16, M("MAT_A2_FurnitureWood"), segs=20)
    cyl(tag + "_Stool_1", c, ux + 0.88, -0.56, zb, zb + 0.46, 0.16, M("MAT_A2_FurnitureWood"), segs=20)

    # ---- K. MANDI / TOILET (x 0.08..2.40, y -0.20..2.10)
    box(tag + "_TubOuter", c, ux + 0.10, ux + 1.05, 0.80, 2.02, zb + 0.02, zb + 0.52, M("MAT_A2_WhitePaint"), 0.02)
    box(tag + "_TubInner", c, ux + 0.17, ux + 0.98, 0.87, 1.95, zb + 0.50, zb + 0.53, M("MAT_A2_BathTileBeige"))
    box(tag + "_TubRim", c, ux + 0.10, ux + 1.05, 0.80, 2.02, zb + 0.52, zb + 0.55, M("MAT_A2_WhitePaint"))
    box(tag + "_ToiletBase", c, ux + 1.62, ux + 2.12, 1.28, 1.72, zb + 0.02, zb + 0.42, M("MAT_A2_WhitePaint"), 0.02)
    box(tag + "_ToiletTank", c, ux + 2.06, ux + 2.38, 1.22, 1.78, zb + 0.42, zb + 0.86, M("MAT_A2_WhitePaint"), 0.01)
    box(tag + "_ToiletSeat", c, ux + 1.62, ux + 2.16, 1.25, 1.75, zb + 0.42, zb + 0.46, M("MAT_A2_Ceramic"))
    box(tag + "_VanityCab", c, ux + 1.72, ux + 2.38, -0.12, 0.55, zb + 0.55, zb + 0.80, M("MAT_A2_WhitePaint"), 0.01)
    box(tag + "_VanityBasin", c, ux + 1.78, ux + 2.32, -0.04, 0.47, zb + 0.80, zb + 0.86, M("MAT_A2_Ceramic"))
    box(tag + "_BathMirror", c, ux + 2.385, ux + 2.40, 0.02, 0.62, zb + 1.05, zb + 1.65, M("MAT_A2_Mirror"))
    # washing machine
    box(tag + "_WasherBody", c, ux + 0.15, ux + 0.80, -0.12, 0.50, zb + 0.02, zb + 0.88, M("MAT_A2_WhitePaint"), 0.02)
    cyl(tag + "_WasherDoor", c, ux + 0.475, 0.512, zb + 0.505, zb + 0.535, 0.20, M("MAT_A2_DarkMetal"), axis='y', segs=24)
    cyl(tag + "_WasherGlass", c, ux + 0.475, 0.532, zb + 0.498, zb + 0.512, 0.14, M("MAT_A2_GlassReflect"), axis='y', segs=24)
    box(tag + "_BathDoorPanel", c, ux + 2.42, ux + 2.46, 0.40, 1.20, zb + 0.02, zb + 2.08, M("MAT_A2_FrontDoorBeige"), 0.005)
    box(tag + "_BathDoorHandle", c, ux + 2.40, ux + 2.47, 1.12, 1.16, zb + 0.98, zb + 1.06, M("MAT_A2_Chrome"))

    # ---- LIVING (x 2.48..5.56, y -4.50..-0.20)
    # sofa 1 (against front wall, faces back)
    box(tag + "_Sofa1Base", c, ux + 2.74, ux + 5.32, -4.38, -3.55, zb + 0.10, zb + 0.40, M("MAT_A2_FabricCream"), 0.03)
    box(tag + "_Sofa1Back", c, ux + 2.74, ux + 5.32, -4.38, -4.24, zb + 0.40, zb + 0.88, M("MAT_A2_FabricCream"), 0.03)
    box(tag + "_Sofa1ArmL", c, ux + 2.74, ux + 2.88, -4.38, -3.55, zb + 0.40, zb + 0.64, M("MAT_A2_FabricCream"), 0.02)
    box(tag + "_Sofa1ArmR", c, ux + 5.18, ux + 5.32, -4.38, -3.55, zb + 0.40, zb + 0.64, M("MAT_A2_FabricCream"), 0.02)
    box(tag + "_Sofa1Cushion0", c, ux + 2.90, ux + 3.98, -4.22, -3.58, zb + 0.40, zb + 0.52, M("MAT_A2_FabricWarm"), 0.03)
    box(tag + "_Sofa1Cushion1", c, ux + 4.02, ux + 5.10, -4.22, -3.58, zb + 0.40, zb + 0.52, M("MAT_A2_FabricWarm"), 0.03)
    # sofa 2 (faces front)
    box(tag + "_Sofa2Base", c, ux + 2.74, ux + 5.32, -2.25, -1.42, zb + 0.10, zb + 0.40, M("MAT_A2_FabricCream"), 0.03)
    box(tag + "_Sofa2Back", c, ux + 2.74, ux + 5.32, -1.56, -1.42, zb + 0.40, zb + 0.88, M("MAT_A2_FabricCream"), 0.03)
    box(tag + "_Sofa2ArmL", c, ux + 2.74, ux + 2.88, -2.25, -1.42, zb + 0.40, zb + 0.64, M("MAT_A2_FabricCream"), 0.02)
    box(tag + "_Sofa2ArmR", c, ux + 5.18, ux + 5.32, -2.25, -1.42, zb + 0.40, zb + 0.64, M("MAT_A2_FabricCream"), 0.02)
    box(tag + "_Sofa2Cushion0", c, ux + 2.90, ux + 3.98, -2.22, -1.58, zb + 0.40, zb + 0.52, M("MAT_A2_FabricWarm"), 0.03)
    box(tag + "_Sofa2Cushion1", c, ux + 4.02, ux + 5.10, -2.22, -1.58, zb + 0.40, zb + 0.52, M("MAT_A2_FabricWarm"), 0.03)
    # coffee table
    box(tag + "_CoffeeTableTop", c, ux + 3.45, ux + 4.65, -3.18, -2.62, zb + 0.38, zb + 0.42, M("MAT_A2_LightOakWood"), 0.01)
    for k, (lx, ly) in enumerate([(3.49, -3.14), (4.61, -3.14), (3.49, -2.66), (4.61, -2.66)]):
        box(tag + "_CoffeeTableLeg%d" % k, c, ux + lx - 0.02, ux + lx + 0.02, ly - 0.02, ly + 0.02, zb, zb + 0.38, M("MAT_A2_DarkWood"))
    box(tag + "_Mug", c, ux + 3.90, ux + 3.98, -2.98, -2.90, zb + 0.42, zb + 0.50, M("MAT_A2_Ceramic"))
    # TV stand + TV on left wall of living
    box(tag + "_TVStand", c, ux + 2.50, ux + 2.96, -3.30, -2.32, zb + 0.02, zb + 0.48, M("MAT_A2_DarkWood"), 0.01)
    box(tag + "_TVStandShelf", c, ux + 2.50, ux + 2.94, -3.25, -2.37, zb + 0.20, zb + 0.23, M("MAT_A2_FurnitureWood"))
    box(tag + "_TVFoot", c, ux + 2.62, ux + 2.78, -2.95, -2.67, zb + 0.48, zb + 0.52, M("MAT_A2_DarkMetal"))
    box(tag + "_TVNeck", c, ux + 2.67, ux + 2.73, -2.84, -2.78, zb + 0.52, zb + 0.62, M("MAT_A2_DarkMetal"))
    box(tag + "_TVBody", c, ux + 2.60, ux + 2.66, -3.10, -2.52, zb + 0.60, zb + 1.30, M("MAT_A2_DarkMetal"))
    box(tag + "_TVScreen", c, ux + 2.66, ux + 2.675, -3.07, -2.55, zb + 0.63, zb + 1.27, M("MAT_A2_TVGlowUI"))
    # AC indoor on service wall near kitchen end
    box(tag + "_AC_Body", c, ux + 2.50, ux + 2.76, -0.75, -0.05, zb + 2.18, zb + 2.44, M("MAT_A2_WhitePaint"), 0.02)
    box(tag + "_AC_Louver", c, ux + 2.76, ux + 2.78, -0.72, -0.08, zb + 2.20, zb + 2.26, M("MAT_A2_DarkMetal"))

    # ---- BEDROOM (x 5.64..8.325, y -4.50..2.10)
    box(tag + "_BedFrame", c, ux + 6.08, ux + 7.76, -4.24, -2.08, zb + 0.02, zb + 0.30, M("MAT_A2_DarkWood"), 0.02)
    box(tag + "_BedMattress", c, ux + 6.12, ux + 7.72, -4.20, -2.12, zb + 0.30, zb + 0.54, M("MAT_A2_WhitePaint"), 0.03)
    box(tag + "_BedDuvet", c, ux + 6.10, ux + 7.74, -3.55, -2.10, zb + 0.54, zb + 0.62, M("MAT_A2_FabricBlue"), 0.03)
    box(tag + "_BedPillow0", c, ux + 6.26, ux + 6.86, -4.10, -3.68, zb + 0.54, zb + 0.66, M("MAT_A2_FabricCream"), 0.03)
    box(tag + "_BedPillow1", c, ux + 6.96, ux + 7.56, -4.10, -3.68, zb + 0.54, zb + 0.66, M("MAT_A2_FabricCream"), 0.03)
    box(tag + "_BedHeadboard", c, ux + 6.04, ux + 7.80, -4.30, -4.24, zb + 0.02, zb + 1.05, M("MAT_A2_DarkWood"), 0.02)
    box(tag + "_NightstandL", c, ux + 5.68, ux + 6.02, -4.28, -3.88, zb + 0.02, zb + 0.50, M("MAT_A2_FurnitureWood"), 0.01)
    box(tag + "_NightstandR", c, ux + 7.84, ux + 8.22, -4.28, -3.88, zb + 0.02, zb + 0.50, M("MAT_A2_FurnitureWood"), 0.01)
    cyl(tag + "_BedLampL", c, ux + 5.85, -4.08, zb + 0.50, zb + 0.73, 0.06, M("MAT_A2_WarmLamp"))
    cyl(tag + "_BedLampR", c, ux + 8.03, -4.08, zb + 0.50, zb + 0.73, 0.06, M("MAT_A2_WarmLamp"))
    # wardrobe along the right wall
    box(tag + "_Wardrobe", c, ux + 7.75, ux + 8.30, -1.95, -0.35, zb + 0.02, zb + 2.08, M("MAT_A2_FurnitureWood"), 0.01)
    box(tag + "_WardrobeSeam", c, ux + 7.74, ux + 7.75, -1.16, -1.14, zb + 0.04, zb + 2.06, M("MAT_A2_DarkMetal"))
    box(tag + "_WardrobeHandleL", c, ux + 7.72, ux + 7.74, -1.28, -1.24, zb + 1.00, zb + 1.22, M("MAT_A2_Chrome"))
    box(tag + "_WardrobeHandleR", c, ux + 7.72, ux + 7.74, -1.06, -1.02, zb + 1.00, zb + 1.22, M("MAT_A2_Chrome"))
    # vanity / study desk near the back window
    box(tag + "_VanityTop", c, ux + 6.20, ux + 8.00, 1.30, 2.00, zb + 0.70, zb + 0.74, M("MAT_A2_LightOakWood"), 0.01)
    box(tag + "_VanityLegL", c, ux + 6.22, ux + 6.28, 1.32, 1.98, zb + 0.02, zb + 0.70, M("MAT_A2_DarkWood"))
    box(tag + "_VanityLegR", c, ux + 7.92, ux + 7.98, 1.32, 1.98, zb + 0.02, zb + 0.70, M("MAT_A2_DarkWood"))
    box(tag + "_VanityMirror", c, ux + 6.55, ux + 7.65, YBIN - 0.015, YBIN, zb + 1.00, zb + 1.62, M("MAT_A2_Mirror"))
    box(tag + "_VanityChairSeat", c, ux + 6.96, ux + 7.36, 0.82, 1.22, zb + 0.42, zb + 0.46, M("MAT_A2_FabricWarm"), 0.02)
    box(tag + "_VanityChairBack", c, ux + 6.96, ux + 7.36, 0.80, 0.84, zb + 0.46, zb + 0.88, M("MAT_A2_FabricWarm"), 0.02)
    for k, (lx, ly) in enumerate([(6.98, 0.84), (7.34, 0.84), (6.98, 1.20), (7.34, 1.20)]):
        box(tag + "_VanityChairLeg%d" % k, c, ux + lx - 0.015, ux + lx + 0.015, ly - 0.015, ly + 0.015, zb, zb + 0.42, M("MAT_A2_DarkWood"))
    box(tag + "_AC_BedBody", c, ux + 8.08, ux + 8.32, -0.10, 0.60, zb + 2.18, zb + 2.44, M("MAT_A2_WhitePaint"), 0.02)
    box(tag + "_AC_BedLouver", c, ux + 8.06, ux + 8.08, -0.07, 0.57, zb + 2.20, zb + 2.26, M("MAT_A2_DarkMetal"))

    # ---- BALCONY (x 2.48..8.325, y 2.25..3.85)
    box(tag + "_BalDeck", c, ux + 2.48, ux + 8.325, YB, YBAL, 0.06, 0.14, M("MAT_A2_FurnitureWood"))
    box(tag + "_BalParapet", c, ux + 2.48, ux + 8.325, YBAL - 0.08, YBAL, 0.14, 1.14, plaster)
    box(tag + "_BalTopRail", c, ux + 2.48, ux + 8.325, YBAL - 0.10, YBAL + 0.02, 1.14, 1.20, M("MAT_A2_TrimChocolate"))
    box(tag + "_BalSideL", c, ux + 2.40, ux + 2.48, YB, YBAL, 0.14, 1.14, plaster)
    box(tag + "_BalSideR", c, ux + 8.325, ux + 8.40, YB, YBAL, 0.14, 1.14, plaster)
    # laundry pole + cloths
    cyl(tag + "_LaundryPole", c, ux + 4.90, 3.45, 1.82 - 1.35, 1.82 + 1.35, 0.02, M("MAT_A2_Stainless"), axis='x')
    cyl(tag + "_LaundryPostL", c, ux + 3.62, 3.45, 0.14, 1.84, 0.02, M("MAT_A2_Stainless"))
    cyl(tag + "_LaundryPostR", c, ux + 6.18, 3.45, 0.14, 1.84, 0.02, M("MAT_A2_Stainless"))
    for k, (lx, matn) in enumerate([(4.00, "MAT_A2_LaundryBeige"), (4.62, "MAT_A2_LaundryCoral"), (5.24, "MAT_A2_LaundrySkyBlue"), (5.86, "MAT_A2_LaundryBeige")]):
        box(tag + "_LaundryCloth%d" % k, c, ux + lx, ux + lx + 0.42, 3.42, 3.47, 1.26, 1.80, M(matn))
    # AC outdoor unit
    box(tag + "_ACOutdoor", c, ux + 7.15, ux + 8.05, 3.15, 3.50, 0.14, 0.78, M("MAT_A2_WhitePaint"), 0.02)
    box(tag + "_ACOutdoorGrille", c, ux + 7.20, ux + 7.80, 3.13, 3.15, 0.24, 0.68, M("MAT_A2_DarkMetal"))
    box(tag + "_ACOutdoorPipe", c, ux + 7.95, ux + 8.03, 3.05, 3.15, 0.14, 0.92, M("MAT_A2_WhitePaint"))
    # plant + slippers
    cyl(tag + "_PlantPot", c, ux + 2.78, 3.50, 0.14, 0.38, 0.12, M("MAT_A2_Terracotta"))
    box(tag + "_PlantLeaves", c, ux + 2.64, ux + 2.92, 3.34, 3.64, 0.38, 0.80, M("MAT_A2_LeafGreen"), 0.05)
    box(tag + "_Slipper0", c, ux + 3.05, ux + 3.24, 2.38, 2.66, 0.14, 0.17, M("MAT_A2_FabricWarm"))
    box(tag + "_Slipper1", c, ux + 3.28, ux + 3.47, 2.38, 2.66, 0.14, 0.17, M("MAT_A2_FabricWarm"))

    # ---- lights
    def add_light(nm, x, y, z, energy, color=(1.0, 0.86, 0.70)):
        ld = bpy.data.lights.new(nm, 'POINT'); ld.energy = energy; ld.color = color
        lo = bpy.data.objects.new(nm, ld); lightcol.objects.link(lo); lo.location = (x, y, z)
    add_light("A2_RoomLight_%d_%d" % (fl, idx), ux + 4.0, -2.3, zb + 2.45, 60)
    add_light("A2_HallLight_%d_%d" % (fl, idx), ux + 1.2, -2.2, zb + 2.45, 45)
    add_light("A2_BedLampLight_%d_%d" % (fl, idx), ux + 8.03, -4.08, zb + 0.85, 18)
    add_light("A2_BalconyDay_%d_%d" % (fl, idx), ux + 5.4, 3.0, zb + 1.9, 60, (0.85, 0.92, 1.0))

for i in range(N):
    build_unit(i, 0)
    build_unit(i, 1)

# ---------------------------------------------------------------- cameras
BCX = (UX0 + UXX) / 2          # building centre x = -4.8
BCY = (YF + YBAL) / 2          # building centre y = -0.4
G2X = UX0 + UW + 4.0           # living centre of G2 = -9.2

cam = bpy.data.objects.get("Cam_A2_Studio")
if cam:
    cam.location = (G2X, -4.25, 1.55); cam.rotation_euler = (math.radians(87), 0, 0)
cam = bpy.data.objects.get("Cam_A2_StudioHallway")
if cam:
    cam.location = (G2X, 1.45, 1.55); cam.rotation_euler = (math.radians(87), 0, math.radians(180))
cam = bpy.data.objects.get("Cam_A2_Cutaway")
if cam:
    cam.location = (BCX - 6, BCY - 24, 20); aim(cam, (BCX, BCY, 2.0))
cam = bpy.data.objects.get("Cam_A2_RearBalcony")
if cam:
    cam.location = (2.0, 14.5, 5.6); aim(cam, (-2.0, 3.2, 2.2))
cam = bpy.data.objects.get("Cam_A2_BothHouses")
if cam:
    cam.location = (7.6, -34.0, 12.0); aim(cam, (7.6, -0.5, 3.0))
cam = bpy.data.objects.get("Cam_A2_StreetCorner")
if cam:
    cam.location = (-25.0, -19.5, 8.0); aim(cam, (0.0, -2.0, 3.0))
cam = bpy.data.objects.get("Cam_A2_StairCanopy")
if cam:
    cam.location = (UX0 - 5.5, 7.5, 5.8); aim(cam, (UX0 - 2.2, 1.5, 3.4))

# ---------------------------------------------------------------- save
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("SAVED", OUT, "objects", len(bpy.data.objects))
