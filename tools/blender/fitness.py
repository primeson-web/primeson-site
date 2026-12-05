"""Блок сравнения, ниша «Спорт»: геометрия фитнес-набора для фотореалистичного рендера (tools/realism/fitness_turntable.py
запускает этот файл и сам ставит материалы, свет и камеру; отдельно его запускать не нужно).
Соревновательная гиря (плоская площадка спереди с цифрой «16 KG», стальная ручка-«окно»), гантель-гексагон (головы с фаской,
хромированные торцы и шайбы, рукоять), олимпийский блин «20 KG» со стальной втулкой и болтами. Подиум со светящейся кромкой
строится тоже, рендер его удаляет.
Ось Z вверх, камера смотрит с -Y. Пол на Z = 0.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
col = bpy.context.scene.collection


def mat(name, color, metal=0.0, rough=0.5, coat=0.0, coat_r=0.1, emit=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*color, 1)
    p.inputs['Metallic'].default_value = metal
    p.inputs['Roughness'].default_value = rough
    p.inputs['Coat Weight'].default_value = coat
    p.inputs['Coat Roughness'].default_value = coat_r
    if emit:
        p.inputs['Emission Color'].default_value = (*emit, 1)
        p.inputs['Emission Strength'].default_value = 3.0
    return m


M = {
    'accent': mat('accent', (0.8, 0.8, 0.8), rough=0.62, coat=0.15, coat_r=0.4),
    'glow': mat('accent_glow', (1, 1, 1), rough=0.3, emit=(1, 1, 1)),
    'iron': mat('iron', (0.018, 0.019, 0.022), metal=0.35, rough=0.38, coat=0.8, coat_r=0.22),
    'rubber': mat('rubber', (0.022, 0.022, 0.025), rough=0.78, coat=0.1, coat_r=0.5),
    'floor': mat('floor', (0.007, 0.0075, 0.009), rough=0.72, coat=0.15, coat_r=0.6),
    'chrome': mat('chrome', (0.92, 0.93, 0.95), metal=1, rough=0.1),
    'steel': mat('steel', (0.62, 0.63, 0.66), metal=1, rough=0.32),
    'white': mat('paint_white', (0.86, 0.87, 0.9), rough=0.45, coat=0.5),
}


def obj(name, me, m, smooth=True):
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    me.materials.append(M[m])
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    return o


def bevel(o, w, seg=3, angle=35):
    b = o.modifiers.new('bevel', 'BEVEL')
    b.width = w
    b.segments = seg
    b.limit_method = 'ANGLE'
    b.angle_limit = math.radians(angle)
    b.harden_normals = True
    return b


def to_mesh(o):
    for x in bpy.context.selected_objects:
        x.select_set(False)
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.convert(target='MESH')
    return bpy.context.view_layer.objects.active


def text(body, size, depth, m, name):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body
    cu.size = size
    cu.extrude = depth
    cu.bevel_depth = depth * 0.35
    cu.bevel_resolution = 2
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    o = bpy.data.objects.new(name, cu)
    col.objects.link(o)
    o = to_mesh(o)
    o.data.materials.clear()
    o.data.materials.append(M[m])
    return o


def place(o, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    if parent:  # координаты в пространстве родителя
        o.parent = parent
        o.matrix_parent_inverse = Matrix.Identity(4)
    o.matrix_basis = Matrix.Translation(loc) @ Matrix.Rotation(rot[2], 4, 'Z') @ Matrix.Rotation(rot[1], 4, 'Y') @ Matrix.Rotation(rot[0], 4, 'X')
    return o


def empty(name, loc=(0, 0, 0), rz=0.0):
    e = bpy.data.objects.new(name, None)
    col.objects.link(e)
    e.matrix_world = Matrix.Translation(loc) @ Matrix.Rotation(rz, 4, 'Z')
    return e


def lathe(name, prof, m, seg=96):
    """Тело вращения вокруг Z по профилю [(радиус, z), …] снизу вверх."""
    bm = bmesh.new()
    rings = []
    for r, z in prof:
        ring = [bm.verts.new((r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), z)) if r > 1e-6 else None for i in range(seg)]
        rings.append(ring if r > 1e-6 else bm.verts.new((0, 0, z)))
    for a, b in zip(rings, rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            if isinstance(a, list) and isinstance(b, list):
                bm.faces.new((a[i], a[j], b[j], b[i]))
            elif isinstance(a, list):
                bm.faces.new((a[i], a[j], b))
            else:
                bm.faces.new((a, b[j], b[i]))
    me = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    return obj(name, me, m)


# ---------- подиум: резиновое покрытие зала, светящаяся кромка ----------
R = 1.32
pod = lathe('podium', [(0, -0.1), (R - 0.03, -0.1), (R, -0.08), (R, -0.025), (R - 0.025, 0), (0, 0)], 'floor', 128)
bevel(pod, 0.01, 2, 40)
ring = lathe('podium_glow', [(R + 0.004, -0.062), (R + 0.012, -0.055), (R + 0.012, -0.045), (R + 0.004, -0.038)], 'glow', 128)

# ---------- гиря: соревновательная форма, плоская площадка спереди, цифра ----------
kb = empty('kettlebell', (-0.3, 0.12, 0), math.radians(18))
KR = 0.5
bm = bmesh.new()
bmesh.ops.create_uvsphere(bm, u_segments=96, v_segments=48, radius=KR)
for co, no in (((0, 0, -0.42), (0, 0, -1)), ((0, -0.455, 0.02), (0, -1, 0))):
    res = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, clear_outer=True)
    edges = [e for e in res['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
    bmesh.ops.contextual_create(bm, geom=edges)
bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, 0.42))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
me = bpy.data.meshes.new('kb_body')
bm.to_mesh(me)
bm.free()
body = obj('kb_body', me, 'iron')
bevel(body, 0.03, 4, 30)
place(body, parent=kb)
# ручка: «окно» со скруглёнными углами, рога уходят в корпус
pts = []
X, Z0, Z1, RC = 0.27, 0.74, 1.24, 0.14
for i in range(8):
    pts.append((-X + 0.035 * (1 - i / 7) ** 2, Z0 + (Z1 - RC - Z0) * i / 7))
for i in range(1, 12):
    a = math.pi - math.pi / 2 * i / 11
    pts.append((-X + RC + RC * math.cos(a), Z1 - RC + RC * math.sin(a)))
pts += [(-pts[k][0], pts[k][1]) for k in range(len(pts) - 1, -1, -1)]
cu = bpy.data.curves.new('kb_handle', 'CURVE')
cu.dimensions = '3D'
cu.bevel_depth = 0.066
cu.bevel_resolution = 6
sp = cu.splines.new('POLY')
sp.points.add(len(pts) - 1)
for p, (x, z) in zip(sp.points, pts):
    p.co = (x, 0, z, 1)
sp.use_smooth = True
h = bpy.data.objects.new('kb_handle', cu)
col.objects.link(h)
h = to_mesh(h)
h.data.materials.clear()
h.data.materials.append(M['steel'])
for p in h.data.polygons:
    p.use_smooth = True
place(h, parent=kb)
n16 = text('16', 0.2, 0.012, 'white', 'kb_num')
place(n16, (0, -0.463, 0.46), (math.pi / 2, 0, 0), kb)
nkg = text('KG', 0.075, 0.008, 'white', 'kb_kg')
place(nkg, (0, -0.461, 0.335), (math.pi / 2, 0, 0), kb)


# ---------- гантель-гексагон: лежит на плоской грани ----------
def hexprism(name, r, x0, x1, m):
    bm = bmesh.new()
    a = [bm.verts.new((x0, r * math.cos(math.pi / 3 * i), r * math.sin(math.pi / 3 * i))) for i in range(6)]
    b = [bm.verts.new((x1, r * math.cos(math.pi / 3 * i), r * math.sin(math.pi / 3 * i))) for i in range(6)]
    bm.faces.new(a[::-1])
    bm.faces.new(b)
    for i in range(6):
        j = (i + 1) % 6
        bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = obj(name, me, m, smooth=False)
    bevel(o, 0.028, 4, 30)
    return o


def xcyl(name, prof, m, seg=48):
    """Тело вращения вокруг оси X: prof = [(радиус, x), …]."""
    o = lathe(name, prof, m, seg)
    o.data.transform(Matrix.Rotation(math.pi / 2, 4, 'Y'))
    return o


HR = 0.19
db = empty('dumbbell', (0.42, -0.66, HR * math.sqrt(3) / 2), math.radians(-20))
HX0, HX1 = 0.3, 0.53
for s in (-1, 1):
    place(hexprism(f'db_head{s}', HR, s * HX0, s * HX1, 'rubber'), parent=db)
    place(xcyl(f'db_cap{s}', [(0, 0), (0.085, 0), (0.09, 0.004), (0.09, 0.012), (0.07, 0.016), (0, 0.017)], 'chrome'),
          (s * HX1, 0, 0), (0, 0, 0 if s > 0 else math.pi), db)
    place(xcyl(f'db_collar{s}', [(0, 0), (0.07, 0), (0.075, 0.006), (0.075, 0.03), (0.06, 0.036)], 'chrome'),
          (s * HX0, 0, 0), (0, 0, math.pi if s > 0 else 0), db)
# рукоять: гладкий цилиндр, ромбовидную насечку рисует материал рендера
grip = xcyl('db_grip', [(0, -0.3), (0.05, -0.3), (0.05, 0.3), (0, 0.3)], 'chrome', 96)
place(grip, parent=db)

# ---------- олимпийский блин 20 KG: стоит за гирей, втулка, выпуклая надпись ----------
PR, PT = 0.5, 0.075
pl = empty('plate', (0.5, 0.42, PR), math.radians(-22))
prof = [(0.03, -PT / 2), (PR - 0.02, -PT / 2), (PR, -PT / 2 + 0.018), (PR, PT / 2 - 0.018), (PR - 0.02, PT / 2),
        (PR - 0.06, PT / 2), (PR - 0.075, PT / 2 - 0.012), (0.16, PT / 2 - 0.012), (0.145, PT / 2), (0.03, PT / 2)]
plate = lathe('plate_rubber', [(r, z) for r, z in prof], 'accent', 128)
# блин — тело вращения вокруг Z, ставим на ребро: ось смотрит на камеру, утопленная сторона с надписью спереди (-Y)
plate.data.transform(Matrix.Rotation(math.pi / 2, 4, 'X'))
place(plate, parent=pl)
hub = lathe('plate_hub', [(0.026, -PT / 2 - 0.006), (0.135, -PT / 2 - 0.006), (0.14, -PT / 2), (0.14, PT / 2), (0.135, PT / 2 + 0.006),
                          (0.026, PT / 2 + 0.006)], 'steel', 64)
hub.data.transform(Matrix.Rotation(math.pi / 2, 4, 'X'))
place(hub, parent=pl)
t20 = text('20 KG', 0.1, 0.008, 'white', 'plate_txt')
FY = -(PT / 2 - 0.012) - 0.005  # утопленная лицевая сторона блина
place(t20, (0, FY, 0.29), (math.pi / 2, 0, 0), pl)
# болты втулки: шесть шестигранных головок по кругу
for k in range(6):
    a = math.pi / 3 * k + math.pi / 6
    bh = lathe(f'plate_bolt{k}', [(0, 0), (0.016, 0), (0.016, 0.008), (0.012, 0.011), (0, 0.011)], 'steel', 6)
    bh.data.transform(Matrix.Rotation(math.pi / 2, 4, 'X'))
    place(bh, (0.098 * math.cos(a), -(PT / 2 + 0.006), 0.098 * math.sin(a)), (0, 0, 0), pl)

