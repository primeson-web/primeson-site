"""Ноутбук, телефон и планшет для первого экрана: модели, запечённый ambient occlusion, экспорт в .glb.

Запуск (из папки проекта):
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P tools/blender/devices.py -- media/devices.glb

Координаты в скрипте даны в системе Three.js (Y вверх, Z к зрителю) и в локальном пространстве той группы,
куда деталь добавляется на странице: lap.g, lid, phone.g, pb, crm.g, tb. Размеры сняты со сцены index.html.
В .glb шесть узлов: Laptop_Base, Laptop_Lid, Phone_Body, Phone_Stand, Tablet_Body, Tablet_Leg.
Материалы на странице заменяются кодовыми по имени (alu, chamfer, titan, black, keys, darkalu, band, pad, hinge),
из .glb берутся форма, карта AO (лежит в baseColor, страница переносит её в aoMap) и у Laptop_Base карта нормалей
(вогнутые клавиши и отверстия динамиков, запечены из процедурного рельефа).
chamfer: алмазная фаска по краю корпуса и крышки, на странице полированный алюминий.
"""
import math
import os
import sys
import tempfile

import bmesh
import bpy
from mathutils import Matrix, Vector

OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp/devices.glb'
SAMPLES = 96
TMP = tempfile.mkdtemp()

# ---------- сцена ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = SAMPLES
scene.cycles.device = 'CPU'
if scene.world is None:
    scene.world = bpy.data.worlds.new('World')
scene.world.light_settings.distance = 0.35  # радиус AO в единицах сцены


def b(x, y, z):
    """Three.js (Y вверх) -> Blender (Z вверх)."""
    return Vector((x, -z, y))


def rot_x(a):
    c, s = math.cos(a), math.sin(a)
    return lambda p: (p[0], p[1] * c - p[2] * s, p[1] * s + p[2] * c)


def chain(*fs):
    def f(p):
        for g in fs:
            p = g(p)
        return p
    return f


def move(dx, dy, dz):
    return lambda p: (p[0] + dx, p[1] + dy, p[2] + dz)


ID = lambda p: p

# ---------- материалы ----------
MATS = {}


def mat(name):
    if name not in MATS:
        m = bpy.data.materials.new(name)
        try:
            m.use_nodes = True
        except Exception:
            pass
        MATS[name] = m
    return MATS[name]


# ---------- примитивы ----------
def rr_loop(w, h, r, seg=10, cx=0.0, cy=0.0):
    """Скруглённый прямоугольник против часовой стрелки."""
    r = min(r, w / 2 - 1e-4, h / 2 - 1e-4)
    pts = []
    for (ox, oy, a0) in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            pts.append((cx + ox + r * math.cos(a), cy + oy + r * math.sin(a)))
    return pts


def prism(name, loop, plane, t0, t1, material, xf=ID, bevel=0.0, bseg=3, chamfer=None):
    """Призма из 2D-контура. plane='xz': лежит, толщина по Y от t0 до t1; plane='xy': стоит, толщина по Z."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()

    def P(a, c, t):
        p = (a, t, c) if plane == 'xz' else (a, c, t)
        return bm.verts.new(b(*xf(p)))

    lo = [P(a, c, t0) for a, c in loop]
    hi = [P(a, c, t1) for a, c in loop]
    bm.faces.new(lo[::-1])
    bm.faces.new(hi)
    n = len(loop)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(mat(material))
    if bevel > 0:
        md = ob.modifiers.new('bevel', 'BEVEL')
        md.width = bevel
        md.segments = bseg
        if chamfer:
            # грани фаски получают свой материал: на странице это полированная кромка
            ob.data.materials.append(mat(chamfer))
            md.material = len(ob.data.materials) - 1
        md.limit_method = 'ANGLE'
        md.angle_limit = math.radians(40)
        apply_mods(ob)
    return ob


def cylinder(name, r, length, axis, center, material, seg=32, bevel=0.0, xf=ID):
    """Цилиндр вдоль оси 'x' или 'y' (Three.js)."""
    loop = [(r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg)) for i in range(seg)]
    cx, cy, cz = center
    if axis == 'y':
        f = chain(lambda p: (p[0] + cx, p[1], p[2] + cz), xf)
        return prism(name, loop, 'xz', cy - length / 2, cy + length / 2, material, f, bevel)
    # ось X: строим вдоль Y и поворачиваем
    def f(p):
        a, t, c = p
        return xf((t + cx, a + cy, c + cz))
    return prism(name, loop, 'xz', -length / 2, length / 2, material, f, bevel)


def apply_mods(ob):
    bpy.context.view_layer.objects.active = ob
    for o in bpy.context.selected_objects:
        o.select_set(False)
    ob.select_set(True)
    for md in list(ob.modifiers):
        bpy.ops.object.modifier_apply(modifier=md.name)


def cut(target, cutter):
    md = target.modifiers.new('cut', 'BOOLEAN')
    md.operation = 'DIFFERENCE'
    md.object = cutter
    try:
        md.solver = 'EXACT'
    except Exception:
        pass
    apply_mods(target)
    bpy.data.objects.remove(cutter, do_unlink=True)


def join(name, parts):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = name
    ob.data.name = name
    return ob


# ---------- ноутбук: основание (пространство lap.g) ----------
TOP = 0.165
base = prism('base', rr_loop(4.5, 2.9, 0.16, 12), 'xz', 0.015, TOP, 'alu', bevel=0.016, bseg=1, chamfer='chamfer')
# углубление под клавиатуру
cut(base, prism('c_well', rr_loop(4.02, 1.5, 0.07, 8, 0, -0.38), 'xz', TOP - 0.012, TOP + 0.05, 'alu'))
# неглубокий вырез под трекпад (тёмный шов вокруг)
cut(base, prism('c_pad', rr_loop(1.61, 0.89, 0.075, 8, 0, 0.9), 'xz', TOP - 0.004, TOP + 0.05, 'alu'))
# выемка для пальца на переднем торце
cut(base, cylinder('c_scoop', 0.07, 0.8, 'x', (0, TOP + 0.035, 1.47), 'alu', 48))
# порты USB-C по бокам
for s, z in ((-1, -0.55), (-1, -0.3), (1, -0.55)):
    cut(base, prism('c_port', rr_loop(0.14, 0.04, 0.02, 6), 'xy', -0.06, 0.06, 'alu',
                    chain(lambda p: (p[2], p[1], p[0]), move(s * 2.25, 0.08, z))))
parts_base = [base]
# дно углубления: тёмный алюминий
parts_base.append(prism('well', rr_loop(4.0, 1.48, 0.065, 8, 0, -0.38), 'xz', TOP - 0.0125, TOP - 0.011, 'darkalu'))
# клавиши: та же раскладка, что в коде страницы (подписи остаются кодовой текстурой)
ROWS = [['esc'] + ['F'] * 12, ['k'] * 12 + ['bs'], ['tab'] + ['k'] * 12, ['caps'] + ['k'] * 10 + ['ent'], ['sh'] + ['k'] * 10 + ['sh'],
        ['k'] * 4 + ['sp'] + ['k'] * 5]
WID = {'sp': 5, 'tab': 1.5, 'bs': 1.5, 'caps': 1.9, 'ent': 1.9, 'sh': 2.4}
for r, row in enumerate(ROWS):
    widths = [WID.get(k, 1) for k in row]
    unit = 3.9 / sum(widths)
    depth = 0.225 if r else 0.16
    z = -1.03 + (0.2 + (r - 1) * 0.245 + 0.025 if r else 0.035) + 0.03
    x = -1.95
    for wk in widths:
        w = wk * unit
        k = prism('key', rr_loop(w - 0.035, depth - 0.012, 0.024, 4, x + w / 2, z), 'xz', TOP - 0.011, TOP + 0.011, 'keys',
                  bevel=0.008, bseg=3)
        # центр и полуразмеры клавиши (в осях Blender) для запекания вогнутости
        n = len(k.data.vertices)
        k.data.attributes.new('kc', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', [x + w / 2, -z, 1.0] * n)
        k.data.attributes.new('ks', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', [(w - 0.035) / 2, (depth - 0.012) / 2, 0.0] * n)
        parts_base.append(k)
        x += w
# трекпад
parts_base.append(prism('pad', rr_loop(1.6, 0.88, 0.07, 8, 0, 0.9), 'xz', TOP - 0.004, TOP - 0.0006, 'pad', bevel=0.0015, bseg=2))
# петля: бочонок с торцами
parts_base.append(cylinder('hinge', 0.06, 3.4, 'x', (0, 0.17, -1.4), 'hinge', 40, bevel=0.012))
laptop_base = join('Laptop_Base', parts_base)

# ---------- ноутбук: крышка (пространство lid, начало в оси петли) ----------
shell = prism('shell', rr_loop(4.46, 2.96, 0.15, 12, 0, 1.5), 'xy', -0.06, 0.0, 'alu', bevel=0.013, bseg=1, chamfer='chamfer')
# нижний край крышки обнимает петлю
lid_parts = [shell, cylinder('lidroll', 0.07, 3.0, 'x', (0, 0.0, -0.03), 'hinge', 40, bevel=0.01)]
# фронтальная чёрная панель под стеклом
lid_parts.append(prism('bezel', rr_loop(4.38, 2.88, 0.12, 10, 0, 1.5), 'xy', -0.002, 0.0035, 'black', bevel=0.0015, bseg=2))
# резиновый уплотнитель по периметру панели
lid_parts.append(prism('gasket', rr_loop(4.42, 2.92, 0.135, 10, 0, 1.5), 'xy', -0.004, 0.0015, 'band'))
laptop_lid = join('Laptop_Lid', lid_parts)

# ---------- телефон (пространство pb) ----------
body = prism('pbody', rr_loop(1.45, 2.82, 0.24, 14, 0, 1.41), 'xy', -0.149, 0.0, 'titan', bevel=0.03, bseg=4)
phone_parts = [body]
phone_parts.append(prism('pfront', rr_loop(1.39, 2.76, 0.215, 12, 0, 1.41), 'xy', -0.002, 0.003, 'black', bevel=0.0015, bseg=2))
phone_parts.append(prism('pback', rr_loop(1.39, 2.76, 0.215, 12, 0, 1.41), 'xy', -0.152, -0.146, 'black', bevel=0.0015, bseg=2))
# кнопки: скруглённые бруски на боковых гранях
for x, y, h in ((-0.735, 1.9, 0.3), (-0.735, 1.5, 0.3), (0.735, 1.75, 0.45)):
    phone_parts.append(prism('pbtn', rr_loop(0.05, h, 0.024, 6), 'xy', -0.03, 0.03, 'titan',
                             chain(lambda p: (p[2], p[1], p[0]), move(x, y, -0.075)), bevel=0.006, bseg=2))
# полоски антенн
for s in (-1, 1):
    for y in (0.42, 2.42):
        phone_parts.append(prism('pband', rr_loop(0.13, 0.018, 0.004, 2), 'xy', -0.0065, 0.0065, 'band',
                                 chain(lambda p: (p[2], p[1], p[0]), move(s * 0.7285, y, -0.075))))
phone_body = join('Phone_Body', phone_parts)

# ---------- подставка телефона (пространство phone.g) ----------
PB = chain(rot_x(-0.12), move(0, 0.09, 0.05))  # pb -> phone.g
stand = cylinder('disc', 0.62, 0.1, 'y', (0, 0.05, 0), 'alu', 72, bevel=0.025)
stand_parts = [stand]
# прорезиненная вставка сверху
stand_parts.append(cylinder('ring', 0.5, 0.006, 'y', (0, 0.1, 0), 'band', 64))
# опора за спиной телефона
stand_parts.append(prism('post', rr_loop(0.5, 1.45, 0.1, 8, 0, 0.6), 'xy', -0.205, -0.152, 'alu', PB, bevel=0.012))
# передний бортик, на котором стоит телефон
stand_parts.append(prism('lip', rr_loop(0.95, 0.07, 0.03, 6, 0, 0.0), 'xy', 0.0, 0.06, 'alu', chain(move(0, 0.0, 0.0), PB, move(0, 0.03, 0.0)), bevel=0.012))
phone_stand = join('Phone_Stand', stand_parts)

# ---------- планшет (пространство tb) ----------
tbody = prism('tbody', rr_loop(3.02, 2.4, 0.17, 12, 0, 1.2), 'xy', -0.1, 0.0, 'alu', bevel=0.014, bseg=1, chamfer='chamfer')
tab_parts = [tbody]
tab_parts.append(prism('tfront', rr_loop(2.96, 2.34, 0.15, 10, 0, 1.2), 'xy', -0.002, 0.003, 'black', bevel=0.0015, bseg=2))
for x in (1.0, 1.22):
    tab_parts.append(prism('tbtn', rr_loop(0.16, 0.04, 0.018, 4), 'xz', 2.39, 2.412, 'titan',
                           move(x, 0, -0.05), bevel=0.005, bseg=2))
tablet_body = join('Tablet_Body', tab_parts)

# ---------- ножка планшета (пространство crm.g) ----------
LEG = chain(rot_x(0.5), move(0, 0.66, -0.78))
leg = prism('leg', rr_loop(1.0, 1.5, 0.1, 8), 'xy', -0.035, 0.0, 'alu', LEG, bevel=0.012)
leg_hinge = cylinder('leghinge', 0.03, 0.9, 'x', (0, 0.72, 0.0), 'hinge', 24, xf=LEG)
tablet_leg = join('Tablet_Leg', [leg, leg_hinge])

# ---------- раскладка для запекания ----------
# каждое устройство на своём месте, детали с трансформацией своей группы на странице
OPEN = -0.16
PLACE = {
    'Laptop_Base': ((0, 0, 0), 0.0),
    'Laptop_Lid': ((0, 0.2, -1.4), OPEN),
    'Phone_Stand': ((10, 0, 0), 0.0),
    'Phone_Body': ((10, 0.09, 0.05), -0.12),
    'Tablet_Leg': ((20, 0, 0), 0.0),
    'Tablet_Body': ((20, 0.05, 0.08), -0.2),
}
PARTS = [laptop_base, laptop_lid, phone_stand, phone_body, tablet_leg, tablet_body]
for ob in PARTS:
    (x, y, z), rx = PLACE[ob.name]
    ob.location = b(x, y, z)
    ob.rotation_euler = (rx, 0, 0)
    bpy.context.view_layer.objects.active = ob
    for o in bpy.context.selected_objects:
        o.select_set(False)
    ob.select_set(True)
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
    except Exception:
        bpy.ops.object.shade_smooth()

# стол: даёт контактные тени снизу, в .glb не попадает
bpy.ops.mesh.primitive_plane_add(size=60, location=(10, 0, 0))
floor = bpy.context.active_object
floor.name = 'floor'

# ---------- процедурный рельеф для карты нормалей ----------
def relief_group():
    """Высота рельефа Laptop_Base в осях объекта Blender: вогнутые клавиши и отверстия динамиков."""
    g = bpy.data.node_groups.new('relief', 'ShaderNodeTree')
    g.interface.new_socket('Height', in_out='OUTPUT', socket_type='NodeSocketFloat')
    nn, ln = g.nodes, g.links
    out = nn.new('NodeGroupOutput')

    def math(op, a, b2=None):
        m = nn.new('ShaderNodeMath')
        m.operation = op
        for i, v in enumerate((a, b2)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                m.inputs[i].default_value = v
            else:
                ln.new(v, m.inputs[i])
        return m.outputs[0]

    def sep(sock):
        s = nn.new('ShaderNodeSeparateXYZ')
        ln.new(sock, s.inputs[0])
        return s.outputs

    def smooth(v, a, b2, lo, hi):
        """smoothstep: v из [a, b2] в [lo, hi]."""
        m = nn.new('ShaderNodeMapRange')
        m.interpolation_type = 'SMOOTHSTEP'
        m.clamp = True
        ln.new(v, m.inputs['Value'])
        m.inputs['From Min'].default_value, m.inputs['From Max'].default_value = a, b2
        m.inputs['To Min'].default_value, m.inputs['To Max'].default_value = lo, hi
        return m.outputs['Result']

    tc = nn.new('ShaderNodeTexCoord')
    X, Y, Z = sep(tc.outputs['Object'])
    # отверстия динамиков: сетка 5×26 по бокам клавиатуры, как точки в коде страницы
    u = math('DIVIDE', math('SUBTRACT', math('ABSOLUTE', X), 2.08), 0.032)
    v = math('DIVIDE', math('SUBTRACT', 1.0, Y), 0.047)
    inside = math('MULTIPLY', math('MULTIPLY', math('GREATER_THAN', u, -0.5), math('LESS_THAN', u, 4.5)),
                  math('MULTIPLY', math('GREATER_THAN', v, -0.5), math('LESS_THAN', v, 25.5)))
    du = math('MULTIPLY', math('SUBTRACT', math('FRACT', math('ADD', u, 0.5)), 0.5), 0.032)
    dv = math('MULTIPLY', math('SUBTRACT', math('FRACT', math('ADD', v, 0.5)), 0.5), 0.047)
    d = math('SQRT', math('ADD', math('MULTIPLY', du, du), math('MULTIPLY', dv, dv)))
    hole = smooth(d, 0.0068, 0.0098, 1.0, 0.0)
    top = math('GREATER_THAN', Z, TOP - 0.003)
    holes = math('MULTIPLY', math('MULTIPLY', hole, inside), math('MULTIPLY', top, -0.006))
    # вогнутость клавиш: цилиндрическая чаша поперёк ряда, только на верхней грани клавиши
    a1 = nn.new('ShaderNodeAttribute')
    a1.attribute_name = 'kc'
    a2 = nn.new('ShaderNodeAttribute')
    a2.attribute_name = 'ks'
    cx, cy, flag = sep(a1.outputs['Vector'])
    hw, hd, _ = sep(a2.outputs['Vector'])
    dx = math('DIVIDE', math('SUBTRACT', X, cx), math('MAXIMUM', hw, 0.01))
    dy = math('DIVIDE', math('SUBTRACT', Y, cy), math('MAXIMUM', hd, 0.01))
    r2 = math('MINIMUM', math('ADD', math('MULTIPLY', math('MULTIPLY', dx, dx), 0.35), math('MULTIPLY', dy, dy)), 1.0)
    keytop = math('MULTIPLY', flag, math('GREATER_THAN', Z, TOP + 0.0095))
    dish = math('MULTIPLY', math('MULTIPLY', math('SUBTRACT', 1.0, r2), keytop), -0.0035)
    ln.new(math('ADD', holes, dish), out.inputs['Height'])
    return g


RELIEF = {'Laptop_Base'}  # детали, у которых запекается карта нормалей

# ---------- развёртка, запекание нормалей и AO ----------
RES = {'Laptop_Base': 2048, 'Laptop_Lid': 1024, 'Phone_Body': 512, 'Phone_Stand': 512, 'Tablet_Body': 1024, 'Tablet_Leg': 256}
scene.render.bake.margin = 6
scene.render.bake.normal_space = 'TANGENT'
relief = relief_group()
for ob in PARTS:
    for o in bpy.context.selected_objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.006)
    bpy.ops.object.mode_set(mode='OBJECT')
    img = bpy.data.images.new('ao_' + ob.name, RES[ob.name], RES[ob.name])
    img.colorspace_settings.name = 'Non-Color'
    img.file_format = 'JPEG'
    nrm = None
    if ob.name in RELIEF:
        nrm = bpy.data.images.new('n_' + ob.name, RES[ob.name], RES[ob.name])
        nrm.colorspace_settings.name = 'Non-Color'
        nrm.file_format = 'PNG'
    # у каждой детали свои копии материалов: AO-карта своя
    texs = []
    for i, slot in enumerate(ob.material_slots):
        m = slot.material.copy()
        m.name = slot.material.name.split('.')[0] + '.' + ob.name
        ob.material_slots[i].material = m
        nt = m.node_tree
        tex = nt.nodes.new('ShaderNodeTexImage')
        tex.image = img
        bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
        ntex = None
        if nrm:
            grp = nt.nodes.new('ShaderNodeGroup')
            grp.node_tree = relief
            bump = nt.nodes.new('ShaderNodeBump')
            nt.links.new(grp.outputs['Height'], bump.inputs['Height'])
            bump.inputs['Distance'].default_value = 1.0
            nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
            ntex = nt.nodes.new('ShaderNodeTexImage')
            ntex.image = nrm
        texs.append((nt, tex, ntex, bsdf))
    if nrm:
        for nt, tex, ntex, bsdf in texs:
            nt.nodes.active = ntex
        print('bake normal', ob.name, flush=True)
        bpy.ops.object.bake(type='NORMAL')
        nrm.pack()
        # рельеф заменяется запечённой картой: она и уходит в .glb как normalTexture
        for nt, tex, ntex, bsdf in texs:
            for n in [n for n in nt.nodes if n.type in ('GROUP', 'BUMP')]:
                nt.nodes.remove(n)
            nm = nt.nodes.new('ShaderNodeNormalMap')
            nt.links.new(ntex.outputs['Color'], nm.inputs['Color'])
            nt.links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
    for nt, tex, ntex, bsdf in texs:
        nt.nodes.active = tex
    print('bake', ob.name, flush=True)
    bpy.ops.object.bake(type='AO')
    # AO уходит в .glb как JPEG (карта нормалей остаётся PNG): сохраняем в файл и подменяем картинку
    path = os.path.join(TMP, img.name + '.jpg')
    img.filepath_raw = path
    img.file_format = 'JPEG'
    scene.render.image_settings.quality = 88
    img.save(filepath=path, quality=88)
    jpg = bpy.data.images.load(path)
    jpg.colorspace_settings.name = 'Non-Color'
    jpg.pack()
    for nt, tex, ntex, bsdf in texs:
        tex.image = jpg

# ---------- экспорт ----------
bpy.data.objects.remove(floor, do_unlink=True)
for ob in PARTS:
    ob.location = (0, 0, 0)
    ob.rotation_euler = (0, 0, 0)
for o in bpy.context.selected_objects:
    o.select_set(False)
for ob in PARTS:
    ob.select_set(True)
kw = dict(filepath=OUT, export_format='GLB', use_selection=True, export_yup=True, export_apply=False,
          export_materials='EXPORT', export_image_format='AUTO', export_jpeg_quality=88, export_tangents=False)
try:
    bpy.ops.export_scene.gltf(**kw)
except TypeError:
    kw.pop('export_jpeg_quality')
    bpy.ops.export_scene.gltf(**kw)
for ob in PARTS:
    print('part', ob.name, len(ob.data.vertices), 'verts', flush=True)
print('saved', OUT, flush=True)
