"""Rebuild the A2 apartment block (8 units) to the client blueprint:
1LDK unit 6.0 m wide x 5.5 m deep (incl. 1.2 m back balcony), 4 units per floor,
2 floors = 8 doors. MommyHouse and the corridor/stairs are kept.
Run: blender -b Apato_Japan_Textured_Scaled_LayoutFix.blend --python apato_rebuild_blueprint.py
Output: Apato_Japan_Blueprint1LDK.blend
"""
import bpy, math
from mathutils import Vector

OUT = "/home/kar98k/Apato_Japan_Blueprint1LDK.blend"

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

# ---------------------------------------------------------------- constants
UX0 = -12.0          # building left edge
UW = 6.0             # unit width (blueprint 6.0 m)
N = 4                # units per floor
YF, YFIN = -4.65, -4.50   # front facade outer / inner
YBIN, YB = -0.35, -0.20   # back wall inner / outer
YBAL = 1.00               # balcony outer edge
Z0 = 0.10                 # foundation top
ZGF = 0.16                # ground floor finish top
ZCEIL, ZCEIL2 = 2.82, 2.88
Z2F, Z2FTOP = 3.01, 3.17
ZCEILU, ZCEILU2 = 5.83, 5.89
H = 2.66                  # room height
WT = 0.15                 # exterior wall thickness
PT = 0.08                 # interior partition thickness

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

# shift corridor/stairs left so the side gallery clears the wider building
for o in bpy.data.collections["A2_02_Corridor_Stair"].objects:
    if o.parent is None:
        o.location.x -= 0.83

shell = col("A2_01_Exterior_Shell")
doors = col("A2_03_Door_Hardware")
lightcol = col("A2_06_Lighting")

# ---------------------------------------------------------------- shell
box("A2_Foundation", shell, UX0 - 0.15, UX0 + N * UW + 0.15, YF - 0.15, YBAL + 0.15, -0.50, Z0, M("MAT_A2_ConcretePBR"))
box("A2_Slab_1F", shell, UX0, UX0 + N * UW, YF, YBAL, Z0, ZGF, M("MAT_A2_ConcretePBR"))
box("A2_Slab_2F", shell, UX0, UX0 + N * UW, YF, YBAL, Z2F, Z2FTOP, M("MAT_A2_ConcretePBR"))
box("A2_Ceiling_Top", shell, UX0, UX0 + N * UW, YF, YBAL, ZCEILU2, ZCEILU2 + 0.08, M("MAT_A2_PlasterPBR"))

# roof (gable, ridge along X)
RIDGE_Y = (YF - 0.40 + YBAL + 0.40) / 2
EAVE_YF, EAVE_YB = YF - 0.40, YBAL + 0.40
EAVE_Z, RIDGE_Z = 6.05, 8.55
dy = RIDGE_Y - EAVE_YF; dz = RIDGE_Z - EAVE_Z
ang = math.atan2(dz, dy); slen = math.hypot(dy, dz)
roof_mat = M("MAT_A2_RoofSeamDark")
box_rot("A2_RoofFront", shell, (UX0 + UX0 + N * UW) / 2, (EAVE_YF + RIDGE_Y) / 2, (EAVE_Z + RIDGE_Z) / 2 + 0.06,
        N * UW + 0.9, slen + 0.15, 0.12, ang, roof_mat)
box_rot("A2_RoofBack", shell, (UX0 + UX0 + N * UW) / 2, (EAVE_YB + RIDGE_Y) / 2, (EAVE_Z + RIDGE_Z) / 2 + 0.06,
        N * UW + 0.9, slen + 0.15, 0.12, -ang, roof_mat)
box("A2_RidgeCap", shell, UX0 - 0.45, UX0 + N * UW + 0.45, RIDGE_Y - 0.10, RIDGE_Y + 0.10, RIDGE_Z + 0.02, RIDGE_Z + 0.14, roof_mat)
# gable end triangles
for gi, gx in enumerate([UX0, UX0 + N * UW]):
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
        # front wall
        gaps = [(ux + 0.35, ux + 1.25, ZGF + off, ZGF + off + 2.14),
                (ux + 1.95, ux + 3.45, ZGF + off + 0.76, ZGF + off + 1.76),
                (ux + 4.10, ux + 5.50, ZGF + off + 0.76, ZGF + off + 1.76)]
        wall_along("A2_FrontWall_%d_%d" % (fl, i), shell, 'x', ux, ux + UW, YF, YFIN, zb, zt, plaster, gaps)
        wall_along("A2_FrontClad_%d_%d" % (fl, i), shell, 'x', ux, ux + UW, YF - 0.03, YF, zb, zt, siding, gaps)
        # back wall
        gapsb = [(ux + 1.90, ux + 4.00, ZGF + off, ZGF + off + 2.10),
                 (ux + 4.30, ux + 5.50, ZGF + off + 0.76, ZGF + off + 1.84)]
        wall_along("A2_BackWall_%d_%d" % (fl, i), shell, 'x', ux, ux + UW, YBIN, YB, zb, zt, plaster, gapsb)
        wall_along("A2_BackClad_%d_%d" % (fl, i), shell, 'x', ux, ux + UW, YB, YB + 0.03, zb, zt, siding, gapsb)
# side walls
for sx, nm in ((UX0, "L"), (UX0 + N * UW, "R")):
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
    box(tag + "_GenkanTile", c, ux + 0.08, ux + 1.50, YFIN, -3.25, zb, zb + 0.02, M("MAT_A2_GenkanTile"))
    box(tag + "_BathTileFloor", c, ux + 0.08, ux + 1.50, -1.35, YBIN, zb, zb + 0.02, M("MAT_A2_BathTileBeige"))
    # ---- interior partitions
    # left service strip wall (x = ux+1.50..1.58)
    wall_along(tag + "_WallService", c, 'y', YFIN, YBIN, ux + 1.50, ux + 1.58, zb, zt, plaster,
               [(YFIN + 0.35, -3.40, zb, zb + 2.30),      # genkan -> living opening
                (-2.90, -2.10, zb, zb + 2.10),            # kitchen door
                (-1.15, -0.55, zb, zb + 2.10)])           # bath door
    wall_along(tag + "_WallGenkan", c, 'x', ux + 0.08, ux + 1.50, -3.33, -3.25, zb, zt, plaster)
    wall_along(tag + "_WallKitchen", c, 'x', ux + 0.08, ux + 1.50, -1.43, -1.35, zb, zt, plaster)
    # living / bedroom partition with sliding door opening
    wall_along(tag + "_WallBedroom", c, 'y', YFIN, YBIN, ux + 3.68, ux + 3.76, zb, zt, plaster,
               [(-3.20, -1.70, zb, zb + 2.20)])
    box(tag + "_SlidingDoorLeaf", c, ux + 3.70, ux + 3.74, -3.24, -2.44, zb + 0.02, zb + 2.16, M("MAT_A2_FurnitureWood"), 0.01)
    box(tag + "_SlidingDoorHandle", c, ux + 3.68, ux + 3.76, -2.52, -2.48, zb + 0.95, zb + 1.15, M("MAT_A2_Chrome"))
    # baseboards (living + bedroom front/back)
    box(tag + "_Baseboard_L", c, ux + 1.585, ux + 1.60, -3.20, -1.70, zb, zb + 0.08, M("MAT_A2_TrimChocolate"))
    box(tag + "_Baseboard_R", c, ux + 3.66, ux + 3.675, -3.20, -1.70, zb, zb + 0.08, M("MAT_A2_TrimChocolate"))

    # ---- front door
    box(tag + "_FrontDoorPanel", c, ux + 0.37, ux + 1.23, YF + 0.05, YF + 0.10, zb + 0.02, zb + 2.12, M("MAT_A2_FrontDoorBeige"), 0.01)
    box(tag + "_FrontDoorFrameT", c, ux + 0.33, ux + 1.27, YF - 0.01, YFIN + 0.01, zb + 2.12, zb + 2.30, M("MAT_A2_TrimChocolate"))
    box(tag + "_FrontDoorFrameL", c, ux + 0.33, ux + 0.37, YF - 0.01, YFIN + 0.01, zb, zb + 2.12, M("MAT_A2_TrimChocolate"))
    box(tag + "_FrontDoorFrameR", c, ux + 1.23, ux + 1.27, YF - 0.01, YFIN + 0.01, zb, zb + 2.12, M("MAT_A2_TrimChocolate"))
    box(tag + "_FrontDoorHandle", c, ux + 1.08, ux + 1.18, YF + 0.03, YF + 0.07, zb + 1.00, zb + 1.05, M("MAT_A2_Chrome"))
    box(tag + "_FrontDoorPeep", c, ux + 0.78, ux + 0.82, YF + 0.045, YF + 0.055, zb + 1.52, zb + 1.56, M("MAT_A2_Chrome"))
    # ---- front windows
    window_x(tag + "_WinLiving", doors, ux + 1.95, ux + 3.45, YF + 0.075, zb + 0.76, zb + 1.76, M("MAT_A2_AluFrame"), M("MAT_A2_GlassReflect"))
    window_x(tag + "_WinBedroom", doors, ux + 4.10, ux + 5.50, YF + 0.075, zb + 0.76, zb + 1.76, M("MAT_A2_AluFrame"), M("MAT_A2_GlassReflect"))
    # sheer curtains (front)
    box(tag + "_CurtainLiving", c, ux + 1.98, ux + 3.42, YFIN - 0.05, YFIN - 0.03, zb + 0.10, zb + 2.20, M("MAT_A2_SheerCurtain"))
    box(tag + "_CurtainBedroom", c, ux + 4.12, ux + 5.48, YFIN - 0.05, YFIN - 0.03, zb + 0.10, zb + 2.20, M("MAT_A2_SheerCurtain"))
    box(tag + "_CurtainRail", c, ux + 1.90, ux + 5.55, YFIN - 0.07, YFIN - 0.05, zb + 2.20, zb + 2.24, M("MAT_A2_AluFrame"))
    # ---- back sliding door + bedroom window
    sliding_door(tag + "_BackSliding", doors, ux + 1.90, ux + 4.00, YBIN + 0.075, zb, zb + 2.10, M("MAT_A2_AluFrame"), M("MAT_A2_GlassReflect"))
    window_x(tag + "_WinBedBack", doors, ux + 4.30, ux + 5.50, YBIN + 0.075, zb + 0.76, zb + 1.84, M("MAT_A2_AluFrame"), M("MAT_A2_GlassReflect"))
    box(tag + "_CurtainBack", c, ux + 1.94, ux + 3.96, YBIN + 0.03, YBIN + 0.05, zb + 0.10, zb + 2.20, M("MAT_A2_SheerCurtain"))

    # ---- GENKAN (x 0.08..1.50, y -4.50..-3.25)
    box(tag + "_ShoeCabinet", c, ux + 0.10, ux + 0.42, YFIN + 0.05, -3.45, zb + 0.02, zb + 0.92, M("MAT_A2_FurnitureWood"), 0.01)
    box(tag + "_ShoeCabinetTop", c, ux + 0.08, ux + 0.44, YFIN + 0.03, -3.43, zb + 0.92, zb + 0.96, M("MAT_A2_LightOakWood"))
    box(tag + "_Shoe_0", c, ux + 0.62, ux + 0.74, -3.72, -3.44, zb + 0.02, zb + 0.10, M("MAT_A2_DarkWood"))
    box(tag + "_Shoe_1", c, ux + 0.80, ux + 0.92, -3.70, -3.42, zb + 0.02, zb + 0.10, M("MAT_A2_DarkWood"))
    cyl(tag + "_UmbrellaStand", c, ux + 1.36, YFIN + 0.22, zb + 0.02, zb + 0.48, 0.07, M("MAT_A2_DarkMetal"))
    box(tag + "_StepMat", c, ux + 0.55, ux + 1.35, -3.95, -3.55, zb + 0.02, zb + 0.035, M("MAT_A2_FabricWarm"))

    # ---- KITCHEN / PANTRY (x 0.08..1.50, y -3.25..-1.35)
    box(tag + "_KitchenCab", c, ux + 0.08, ux + 0.68, -3.20, -2.10, zb + 0.02, zb + 0.80, M("MAT_A2_FurnitureWood"), 0.01)
    box(tag + "_KitchenTop", c, ux + 0.06, ux + 0.70, -3.22, -2.08, zb + 0.80, zb + 0.85, M("MAT_A2_Stainless"), 0.01)
    box(tag + "_SinkBasin", c, ux + 0.18, ux + 0.58, -3.05, -2.55, zb + 0.845, zb + 0.86, M("MAT_A2_Chrome"))
    cyl(tag + "_FaucetStem", c, ux + 0.13, -2.80, zb + 0.85, zb + 1.07, 0.015, M("MAT_A2_Chrome"))
    cyl(tag + "_FaucetSpout", c, ux + 0.24, -2.80, zb + 1.05, zb + 1.07, 0.015, M("MAT_A2_Chrome"), axis='x')
    box(tag + "_StoveTop", c, ux + 0.14, ux + 0.62, -2.42, -1.82, zb + 0.85, zb + 0.87, M("MAT_A2_DarkMetal"))
    cyl(tag + "_Burner_0", c, ux + 0.38, -2.28, zb + 0.87, zb + 0.885, 0.09, M("MAT_A2_DarkMetal"))
    cyl(tag + "_Burner_1", c, ux + 0.38, -1.96, zb + 0.87, zb + 0.885, 0.09, M("MAT_A2_DarkMetal"))
    box(tag + "_RangeHoodBox", c, ux + 0.08, ux + 0.55, -2.46, -1.78, zb + 1.78, zb + 1.96, M("MAT_A2_Stainless"), 0.01)
    box(tag + "_RangeHoodDuct", c, ux + 0.20, ux + 0.42, -2.22, -2.02, zb + 1.96, zt, M("MAT_A2_Stainless"))
    box(tag + "_WallCabinet", c, ux + 0.08, ux + 0.40, -3.20, -2.55, zb + 1.50, zb + 2.10, M("MAT_A2_FurnitureWood"), 0.01)
    box(tag + "_Fridge", c, ux + 0.10, ux + 0.68, -2.05, -1.47, zb + 0.02, zb + 1.55, M("MAT_A2_WhitePaint"), 0.02)
    box(tag + "_FridgeSeam", c, ux + 0.09, ux + 0.10, -2.03, -1.49, zb + 0.98, zb + 1.00, M("MAT_A2_DarkMetal"))
    box(tag + "_FridgeHandle", c, ux + 0.08, ux + 0.10, -1.62, -1.58, zb + 1.05, zb + 1.35, M("MAT_A2_Chrome"))

    # ---- K. MANDI / TOILET (x 0.08..1.50, y -1.35..-0.35)
    box(tag + "_TubOuter", c, ux + 0.10, ux + 0.95, -1.30, -0.42, zb + 0.02, zb + 0.52, M("MAT_A2_WhitePaint"), 0.02)
    box(tag + "_TubInner", c, ux + 0.17, ux + 0.88, -1.23, -0.49, zb + 0.50, zb + 0.53, M("MAT_A2_BathTileBeige"))
    box(tag + "_TubRim", c, ux + 0.10, ux + 0.95, -1.30, -0.42, zb + 0.52, zb + 0.55, M("MAT_A2_WhitePaint"))
    box(tag + "_ToiletBase", c, ux + 1.02, ux + 1.42, -0.98, -0.58, zb + 0.02, zb + 0.42, M("MAT_A2_WhitePaint"), 0.02)
    box(tag + "_ToiletTank", c, ux + 1.02, ux + 1.42, -0.50, -0.38, zb + 0.42, zb + 0.86, M("MAT_A2_WhitePaint"), 0.01)
    box(tag + "_ToiletSeat", c, ux + 1.05, ux + 1.39, -1.00, -0.60, zb + 0.42, zb + 0.46, M("MAT_A2_Ceramic"))
    box(tag + "_VanityCab", c, ux + 1.00, ux + 1.46, -1.31, -1.06, zb + 0.55, zb + 0.80, M("MAT_A2_WhitePaint"), 0.01)
    box(tag + "_VanityBasin", c, ux + 1.06, ux + 1.40, -1.28, -1.10, zb + 0.80, zb + 0.86, M("MAT_A2_Ceramic"))
    box(tag + "_BathMirror", c, ux + 1.02, ux + 1.44, -1.345, -1.335, zb + 1.05, zb + 1.65, M("MAT_A2_Mirror"))
    box(tag + "_BathDoorPanel", c, ux + 1.53, ux + 1.56, -1.13, -0.57, zb + 0.02, zb + 2.08, M("MAT_A2_FrontDoorBeige"), 0.005)
    box(tag + "_BathDoorHandle", c, ux + 1.51, ux + 1.58, -0.66, -0.62, zb + 0.98, zb + 1.06, M("MAT_A2_Chrome"))

    # ---- LIVING (x 1.58..3.68, y -4.50..-0.35)
    # sofa 1 (against front wall, faces back)
    box(tag + "_Sofa1Base", c, ux + 1.80, ux + 3.45, -4.38, -3.63, zb + 0.10, zb + 0.40, M("MAT_A2_FabricCream"), 0.03)
    box(tag + "_Sofa1Back", c, ux + 1.80, ux + 3.45, -4.38, -4.24, zb + 0.40, zb + 0.86, M("MAT_A2_FabricCream"), 0.03)
    box(tag + "_Sofa1ArmL", c, ux + 1.80, ux + 1.93, -4.38, -3.63, zb + 0.40, zb + 0.62, M("MAT_A2_FabricCream"), 0.02)
    box(tag + "_Sofa1ArmR", c, ux + 3.32, ux + 3.45, -4.38, -3.63, zb + 0.40, zb + 0.62, M("MAT_A2_FabricCream"), 0.02)
    box(tag + "_Sofa1Cushion0", c, ux + 1.96, ux + 2.60, -4.22, -3.66, zb + 0.40, zb + 0.50, M("MAT_A2_FabricWarm"), 0.03)
    box(tag + "_Sofa1Cushion1", c, ux + 2.65, ux + 3.29, -4.22, -3.66, zb + 0.40, zb + 0.50, M("MAT_A2_FabricWarm"), 0.03)
    # sofa 2 (faces front)
    box(tag + "_Sofa2Base", c, ux + 1.80, ux + 3.45, -2.65, -1.90, zb + 0.10, zb + 0.40, M("MAT_A2_FabricCream"), 0.03)
    box(tag + "_Sofa2Back", c, ux + 1.80, ux + 3.45, -2.04, -1.90, zb + 0.40, zb + 0.86, M("MAT_A2_FabricCream"), 0.03)
    box(tag + "_Sofa2ArmL", c, ux + 1.80, ux + 1.93, -2.65, -1.90, zb + 0.40, zb + 0.62, M("MAT_A2_FabricCream"), 0.02)
    box(tag + "_Sofa2ArmR", c, ux + 3.32, ux + 3.45, -2.65, -1.90, zb + 0.40, zb + 0.62, M("MAT_A2_FabricCream"), 0.02)
    box(tag + "_Sofa2Cushion0", c, ux + 1.96, ux + 2.60, -2.62, -2.06, zb + 0.40, zb + 0.50, M("MAT_A2_FabricWarm"), 0.03)
    box(tag + "_Sofa2Cushion1", c, ux + 2.65, ux + 3.29, -2.62, -2.06, zb + 0.40, zb + 0.50, M("MAT_A2_FabricWarm"), 0.03)
    # coffee table
    box(tag + "_CoffeeTableTop", c, ux + 2.25, ux + 3.05, -3.35, -2.85, zb + 0.38, zb + 0.42, M("MAT_A2_LightOakWood"), 0.01)
    for k, (lx, ly) in enumerate([(2.30, -3.30), (3.00, -3.30), (2.30, -2.90), (3.00, -2.90)]):
        box(tag + "_CoffeeTableLeg%d" % k, c, ux + lx - 0.02, ux + lx + 0.02, ly - 0.02, ly + 0.02, zb, zb + 0.38, M("MAT_A2_DarkWood"))
    box(tag + "_Mug", c, ux + 2.55, ux + 2.63, -3.15, -3.07, zb + 0.42, zb + 0.50, M("MAT_A2_Ceramic"))
    # TV stand + TV on left wall of living
    box(tag + "_TVStand", c, ux + 1.60, ux + 1.98, -2.05, -1.15, zb + 0.02, zb + 0.45, M("MAT_A2_DarkWood"), 0.01)
    box(tag + "_TVStandShelf", c, ux + 1.60, ux + 1.96, -2.00, -1.20, zb + 0.20, zb + 0.23, M("MAT_A2_FurnitureWood"))
    box(tag + "_TVFoot", c, ux + 1.72, ux + 1.86, -1.72, -1.48, zb + 0.45, zb + 0.50, M("MAT_A2_DarkMetal"))
    box(tag + "_TVNeck", c, ux + 1.76, ux + 1.82, -1.63, -1.57, zb + 0.50, zb + 0.62, M("MAT_A2_DarkMetal"))
    box(tag + "_TVBody", c, ux + 1.70, ux + 1.76, -2.00, -1.20, zb + 0.60, zb + 1.22, M("MAT_A2_DarkMetal"))
    box(tag + "_TVScreen", c, ux + 1.76, ux + 1.775, -1.97, -1.23, zb + 0.63, zb + 1.19, M("MAT_A2_TVGlowUI"))
    # AC indoor on service wall above bath door
    box(tag + "_AC_Body", c, ux + 1.60, ux + 1.82, -1.05, -0.45, zb + 2.18, zb + 2.44, M("MAT_A2_WhitePaint"), 0.02)
    box(tag + "_AC_Louver", c, ux + 1.82, ux + 1.84, -1.02, -0.48, zb + 2.20, zb + 2.26, M("MAT_A2_DarkMetal"))

    # ---- BEDROOM (x 3.76..5.92, y -4.50..-0.35)
    box(tag + "_BedFrame", c, ux + 4.12, ux + 5.52, -3.60, -1.60, zb + 0.02, zb + 0.30, M("MAT_A2_DarkWood"), 0.02)
    box(tag + "_BedMattress", c, ux + 4.16, ux + 5.48, -3.56, -1.64, zb + 0.30, zb + 0.52, M("MAT_A2_WhitePaint"), 0.03)
    box(tag + "_BedDuvet", c, ux + 4.14, ux + 5.50, -2.95, -1.62, zb + 0.52, zb + 0.60, M("MAT_A2_FabricBlue"), 0.03)
    box(tag + "_BedPillow0", c, ux + 4.30, ux + 4.75, -3.45, -3.05, zb + 0.52, zb + 0.64, M("MAT_A2_FabricCream"), 0.03)
    box(tag + "_BedPillow1", c, ux + 4.89, ux + 5.34, -3.45, -3.05, zb + 0.52, zb + 0.64, M("MAT_A2_FabricCream"), 0.03)
    box(tag + "_BedHeadboard", c, ux + 4.08, ux + 5.56, -3.66, -3.60, zb + 0.02, zb + 0.98, M("MAT_A2_DarkWood"), 0.02)
    box(tag + "_NightstandL", c, ux + 3.80, ux + 4.08, -3.60, -3.20, zb + 0.02, zb + 0.50, M("MAT_A2_FurnitureWood"), 0.01)
    box(tag + "_NightstandR", c, ux + 5.56, ux + 5.88, -3.60, -3.20, zb + 0.02, zb + 0.50, M("MAT_A2_FurnitureWood"), 0.01)
    cyl(tag + "_BedLampL", c, ux + 3.94, -3.40, zb + 0.50, zb + 0.72, 0.06, M("MAT_A2_WarmLamp"))
    cyl(tag + "_BedLampR", c, ux + 5.72, -3.40, zb + 0.50, zb + 0.72, 0.06, M("MAT_A2_WarmLamp"))
    # vanity / meja rias near back window
    box(tag + "_VanityTop", c, ux + 4.85, ux + 5.88, -1.25, -0.55, zb + 0.70, zb + 0.74, M("MAT_A2_LightOakWood"), 0.01)
    box(tag + "_VanityLegL", c, ux + 4.87, ux + 4.93, -1.23, -0.57, zb + 0.02, zb + 0.70, M("MAT_A2_DarkWood"))
    box(tag + "_VanityLegR", c, ux + 5.80, ux + 5.86, -1.23, -0.57, zb + 0.02, zb + 0.70, M("MAT_A2_DarkWood"))
    box(tag + "_VanityMirror", c, ux + 5.00, ux + 5.72, YBIN - 0.015, YBIN, zb + 1.00, zb + 1.62, M("MAT_A2_Mirror"))
    box(tag + "_VanityChairSeat", c, ux + 5.16, ux + 5.56, -1.78, -1.38, zb + 0.42, zb + 0.46, M("MAT_A2_FabricWarm"), 0.02)
    box(tag + "_VanityChairBack", c, ux + 5.16, ux + 5.56, -1.80, -1.76, zb + 0.46, zb + 0.86, M("MAT_A2_FabricWarm"), 0.02)
    for k, (lx, ly) in enumerate([(5.18, -1.76), (5.54, -1.76), (5.18, -1.40), (5.54, -1.40)]):
        box(tag + "_VanityChairLeg%d" % k, c, ux + lx - 0.015, ux + lx + 0.015, ly - 0.015, ly + 0.015, zb, zb + 0.42, M("MAT_A2_DarkWood"))
    box(tag + "_AC_BedBody", c, ux + 5.70, ux + 5.92, -2.65, -1.85, zb + 2.18, zb + 2.44, M("MAT_A2_WhitePaint"), 0.02)
    box(tag + "_AC_BedLouver", c, ux + 5.68, ux + 5.70, -2.62, -1.88, zb + 2.20, zb + 2.26, M("MAT_A2_DarkMetal"))

    # ---- BALCONY (x 1.58..5.92, y -0.20..1.00)
    box(tag + "_BalDeck", c, ux + 1.58, ux + 5.92, YB, YBAL, 0.06, 0.14, M("MAT_A2_FurnitureWood"))
    box(tag + "_BalParapet", c, ux + 1.58, ux + 5.92, YBAL - 0.08, YBAL, 0.14, 1.14, plaster)
    box(tag + "_BalTopRail", c, ux + 1.58, ux + 5.92, YBAL - 0.10, YBAL + 0.02, 1.14, 1.20, M("MAT_A2_TrimChocolate"))
    box(tag + "_BalSideL", c, ux + 1.50, ux + 1.58, YB, YBAL, 0.14, 1.14, plaster)
    box(tag + "_BalSideR", c, ux + 5.92, ux + 6.00, YB, YBAL, 0.14, 1.14, plaster)
    # laundry pole + cloths
    cyl(tag + "_LaundryPole", c, ux + 3.25, 0.55, 0, 1.0, 0.02, M("MAT_A2_Stainless"), axis='x')
    ob = bpy.data.objects[tag + "_LaundryPole"]; ob.location = (ux + 3.25, 0.55, 1.78); ob.scale = (1, 1, 2.3)
    cyl(tag + "_LaundryPostL", c, ux + 2.10, 0.55, 0.14, 1.80, 0.02, M("MAT_A2_Stainless"))
    cyl(tag + "_LaundryPostR", c, ux + 4.40, 0.55, 0.14, 1.80, 0.02, M("MAT_A2_Stainless"))
    for k, (lx, matn) in enumerate([(2.45, "MAT_A2_LaundryBeige"), (2.95, "MAT_A2_LaundryCoral"), (3.45, "MAT_A2_LaundrySkyBlue")]):
        box(tag + "_LaundryCloth%d" % k, c, ux + lx, ux + lx + 0.38, 0.53, 0.57, 1.22, 1.76, M(matn))
    # AC outdoor unit
    box(tag + "_ACOutdoor", c, ux + 4.95, ux + 5.80, 0.30, 0.62, 0.14, 0.76, M("MAT_A2_WhitePaint"), 0.02)
    box(tag + "_ACOutdoorGrille", c, ux + 5.00, ux + 5.60, 0.28, 0.30, 0.24, 0.66, M("MAT_A2_DarkMetal"))
    box(tag + "_ACOutdoorPipe", c, ux + 5.70, ux + 5.78, 0.20, 0.30, 0.14, 0.90, M("MAT_A2_WhitePaint"))
    # plant + slippers
    cyl(tag + "_PlantPot", c, ux + 1.80, 0.72, 0.14, 0.36, 0.11, M("MAT_A2_Terracotta"))
    box(tag + "_PlantLeaves", c, ux + 1.68, ux + 1.92, 0.60, 0.84, 0.36, 0.72, M("MAT_A2_LeafGreen"), 0.05)
    box(tag + "_Slipper0", c, ux + 2.05, ux + 2.20, 0.05, 0.28, 0.14, 0.17, M("MAT_A2_FabricWarm"))
    box(tag + "_Slipper1", c, ux + 2.24, ux + 2.39, 0.05, 0.28, 0.14, 0.17, M("MAT_A2_FabricWarm"))

    # ---- lights
    def add_light(nm, x, y, z, energy, color=(1.0, 0.86, 0.70)):
        ld = bpy.data.lights.new(nm, 'POINT'); ld.energy = energy; ld.color = color
        lo = bpy.data.objects.new(nm, ld); lightcol.objects.link(lo); lo.location = (x, y, z)
    add_light("A2_RoomLight_%d_%d" % (fl, idx), ux + 2.6, -2.4, zb + 2.45, 55)
    add_light("A2_HallLight_%d_%d" % (fl, idx), ux + 0.8, -2.3, zb + 2.45, 38)
    add_light("A2_BedLampLight_%d_%d" % (fl, idx), ux + 5.7, -3.4, zb + 0.8, 18)
    add_light("A2_BalconyDay_%d_%d" % (fl, idx), ux + 3.7, 0.4, zb + 1.9, 60, (0.85, 0.92, 1.0))

for i in range(N):
    build_unit(i, 0)
    build_unit(i, 1)

# ---------------------------------------------------------------- cameras
cam = bpy.data.objects.get("Cam_A2_Studio")
if cam:
    cam.location = (-3.4, -4.25, 1.55); cam.rotation_euler = (math.radians(87), 0, 0)
cam = bpy.data.objects.get("Cam_A2_StudioHallway")
if cam:
    cam.location = (-3.4, -0.75, 1.55); cam.rotation_euler = (math.radians(87), 0, math.radians(180))

# ---------------------------------------------------------------- save
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("SAVED", OUT, "objects", len(bpy.data.objects))
