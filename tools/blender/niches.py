"""Блок «Узнайте свой бизнес»: подиум и 4 набора (спорт, клиника, ресторан, услуги) с физическими материалами,
запечёнными текстурами (мрамор, дерево) и ambient occlusion. Экспорт в 5 файлов .glb.

Запуск (из папки проекта, вывод в папку OUT):
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P tools/blender/niches.py -- OUT

Координаты в скрипте в системе Three.js (Y вверх, Z к зрителю) и в пространстве группы ниши на странице.
Верх подиума Y = TOP. Узлы, которые страница анимирует: sport_racket, sport_ball, food_latte, home_tree0..2;
материал warmlight (окна дома) пульсирует. Происхождение (origin) анимируемых узлов стоит в точке вращения.
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Vector

OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/tmp/niches'
os.makedirs(OUT, exist_ok=True)
random.seed(7)
TOP = -1.55

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 96
scene.cycles.device = 'CPU'
if scene.world is None:
    scene.world = bpy.data.worlds.new('World')
scene.world.light_settings.distance = 0.3
scene.render.bake.margin = 6


# ---------- координаты ----------
def b(x, y, z):
    return Vector((x, -z, y))


def t3(v):
    return (v[0], v[2], -v[1])


def rot_x(a):
    c, s = math.cos(a), math.sin(a)
    return lambda p: (p[0], p[1] * c - p[2] * s, p[1] * s + p[2] * c)


def rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return lambda p: (p[0] * c + p[2] * s, p[1], -p[0] * s + p[2] * c)


def rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return lambda p: (p[0] * c - p[1] * s, p[0] * s + p[1] * c, p[2])


def move(dx, dy, dz):
    return lambda p: (p[0] + dx, p[1] + dy, p[2] + dz)


def scl(sx, sy, sz):
    return lambda p: (p[0] * sx, p[1] * sy, p[2] * sz)


def chain(*fs):
    def f(p):
        for g in fs:
            p = g(p)
        return p
    return f


ID = lambda p: p


# ---------- материалы ----------
MATS = {}


def hexc(h, a=1.0):
    def lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (lin(((h >> 16) & 255) / 255), lin(((h >> 8) & 255) / 255), lin((h & 255) / 255), a)


def setin(bsdf, name, val):
    if name in bsdf.inputs:
        bsdf.inputs[name].default_value = val


def mat(name, color=0xffffff, metal=0.0, rough=0.5, coat=0.0, coat_rough=0.05, trans=0.0, ior=1.45, sheen=0.0,
        sheen_tint=0xffffff, sheen_rough=0.5, emit=None, emit_strength=0.0, vcol=False, aniso=0.0):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Base Color'].default_value = hexc(color)
    bsdf.inputs['Metallic'].default_value = metal
    bsdf.inputs['Roughness'].default_value = rough
    setin(bsdf, 'Coat Weight', coat)
    setin(bsdf, 'Coat Roughness', coat_rough)
    setin(bsdf, 'Transmission Weight', trans)
    setin(bsdf, 'IOR', ior)
    setin(bsdf, 'Sheen Weight', sheen)
    setin(bsdf, 'Sheen Tint', hexc(sheen_tint))
    setin(bsdf, 'Sheen Roughness', sheen_rough)
    setin(bsdf, 'Anisotropic', aniso)
    if emit is not None:
        setin(bsdf, 'Emission Color', hexc(emit))
        setin(bsdf, 'Emission Strength', emit_strength)
    if vcol:
        vc = nt.nodes.new('ShaderNodeVertexColor')
        vc.layer_name = 'Col'
        nt.links.new(vc.outputs['Color'], bsdf.inputs['Base Color'])
    if trans > 0:
        m.use_backface_culling = False
    MATS[name] = m
    return m


def proc_mat(name, kind, **kw):
    """Материал с процедурным цветом, который потом запекается в текстуру (мрамор, дерево)."""
    m = mat(name, **kw)
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    if kind == 'marble':
        # мрамор: тонкие неровные прожилки по линиям уровня мягкого шума, тёплая и холодная сетка
        noise = nt.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = 0.7
        noise.inputs['Detail'].default_value = 4.0
        noise.inputs['Roughness'].default_value = 0.55
        noise.inputs['Distortion'].default_value = 2.5
        nt.links.new(tc.outputs['Object'], noise.inputs['Vector'])
        ramp = nt.nodes.new('ShaderNodeValToRGB')
        el = ramp.color_ramp.elements
        el[0].position, el[0].color = 0.0, hexc(0x090a10)
        el[1].position, el[1].color = 1.0, hexc(0x0d0e15)
        for pos, col in ((0.49, 0x0b0c12), (0.5, 0x6b6150), (0.506, 0x0b0c12), (0.615, 0x0c0d14), (0.62, 0x2c2a26), (0.625, 0x0c0d14)):
            e = el.new(pos)
            e.color = hexc(col)
        nt.links.new(noise.outputs['Fac'], ramp.inputs['Fac'])
        nt.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    else:  # дерево: кольца, растянутые вдоль волокна
        mp = nt.nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (1.0, 7.0, 1.0) if kind == 'walnut' else (1.0, 9.0, 1.0)
        nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
        wave = nt.nodes.new('ShaderNodeTexWave')
        wave.wave_type = 'RINGS'
        wave.inputs['Scale'].default_value = 3.0 if kind == 'walnut' else 4.0
        wave.inputs['Distortion'].default_value = 7.0
        wave.inputs['Detail'].default_value = 6.0
        nt.links.new(mp.outputs['Vector'], wave.inputs['Vector'])
        ramp = nt.nodes.new('ShaderNodeValToRGB')
        el = ramp.color_ramp.elements
        if kind == 'walnut':
            el[0].color, el[1].color = hexc(0x3b2416), hexc(0x6b4428)
        else:
            el[0].color, el[1].color = hexc(0xb88f5f), hexc(0xd9b886)
        nt.links.new(wave.outputs['Fac'], ramp.inputs['Fac'])
        nt.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    m['bake_color'] = True
    return m


# ---------- примитивы ----------
def link(ob):
    bpy.context.collection.objects.link(ob)
    return ob


def from_bm(name, bm, material):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = link(bpy.data.objects.new(name, me))
    ob.data.materials.append(material)
    return ob


def select_only(ob):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob


def apply_mods(ob):
    select_only(ob)
    for md in list(ob.modifiers):
        bpy.ops.object.modifier_apply(modifier=md.name)


def bevel(ob, w, seg=3, angle=40):
    md = ob.modifiers.new('bevel', 'BEVEL')
    md.width = w
    md.segments = seg
    md.limit_method = 'ANGLE'
    md.angle_limit = math.radians(angle)
    apply_mods(ob)
    return ob


def subsurf(ob, lv=1):
    md = ob.modifiers.new('sub', 'SUBSURF')
    md.levels = lv
    md.render_levels = lv
    apply_mods(ob)
    return ob


def lathe(name, prof, material, xf=ID, seg=64):
    """Тело вращения вокруг оси Y; prof = [(r, y), ...] снизу вверх."""
    bm = bmesh.new()
    rings = []
    for r, y in prof:
        if r < 1e-6:
            rings.append([bm.verts.new(b(*xf((0.0, y, 0.0))))])
        else:
            rings.append([bm.verts.new(b(*xf((r * math.cos(2 * math.pi * i / seg), y, -r * math.sin(2 * math.pi * i / seg))))) for i in range(seg)])
    for a, c in zip(rings, rings[1:]):
        if len(a) == 1 and len(c) == 1:
            continue
        if len(a) == 1:
            for i in range(seg):
                bm.faces.new((a[0], c[i], c[(i + 1) % seg]))
        elif len(c) == 1:
            for i in range(seg):
                bm.faces.new((a[i], a[(i + 1) % seg], c[0]))
        else:
            for i in range(seg):
                bm.faces.new((a[i], a[(i + 1) % seg], c[(i + 1) % seg], c[i]))
    return from_bm(name, bm, material)


def rr_loop(w, h, r, seg=8, cx=0.0, cy=0.0):
    r = min(r, w / 2 - 1e-4, h / 2 - 1e-4)
    pts = []
    for (ox, oy, a0) in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            pts.append((cx + ox + r * math.cos(a), cy + oy + r * math.sin(a)))
    return pts


def prism(name, loop, plane, t0, t1, material, xf=ID):
    """plane='xz': лежит (толщина по Y), 'xy': стоит (толщина по Z)."""
    bm = bmesh.new()

    def P(a, c, t):
        return bm.verts.new(b(*xf((a, t, c) if plane == 'xz' else (a, c, t))))
    lo = [P(a, c, t0) for a, c in loop]
    hi = [P(a, c, t1) for a, c in loop]
    bm.faces.new(lo[::-1])
    bm.faces.new(hi)
    n = len(loop)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    return from_bm(name, bm, material)


def box(name, sx, sy, sz, c, material, xf=ID, bev=0.0):
    ob = prism(name, rr_loop(sx, sz, 1e-3, 1), 'xz', c[1] - sy / 2, c[1] + sy / 2, material,
               chain(move(c[0], 0, c[2]), xf))
    if bev:
        bevel(ob, bev, 2)
    return ob


def sphere(name, r, c, material, seg=48, rings=24, sc=(1, 1, 1), xf=ID):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=r)
    for v in bm.verts:
        p = t3(v.co)
        p = (p[0] * sc[0], p[1] * sc[1], p[2] * sc[2])
        v.co = b(*xf((p[0] + c[0], p[1] + c[1], p[2] + c[2])))
    return from_bm(name, bm, material)


def tube(name, pts, r, material, closed=False, res=20, bres=5, xf=ID, depth_scale=None):
    """Гладкая трубка через контрольные точки (NURBS)."""
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    sp = cu.splines.new('NURBS')
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (*b(*p), 1.0)
    sp.order_u = 4 if len(pts) >= 4 else len(pts)
    sp.use_cyclic_u = closed
    sp.use_endpoint_u = not closed
    sp.resolution_u = res
    cu.bevel_depth = r
    cu.bevel_resolution = bres
    cu.use_fill_caps = not closed
    ob = link(bpy.data.objects.new(name, cu))
    select_only(ob)
    bpy.ops.object.convert(target='MESH')
    ob = bpy.context.view_layer.objects.active
    ob.data.materials.clear()
    ob.data.materials.append(material)
    if depth_scale or xf is not ID:
        for v in ob.data.vertices:
            p = t3(v.co)
            if depth_scale:
                p = (p[0], p[1], p[2] * depth_scale)
            v.co = b(*xf(p))
    return ob


def rod(name, p0, p1, r, material, seg=6):
    """Тонкий цилиндр между двумя точками (струны)."""
    d = Vector(p1) - Vector(p0)
    ln = d.length
    ob = lathe(name, [(0, 0), (r, 0), (r, ln), (0, ln)], material, seg=seg)
    up = Vector((0, 1, 0))
    q = up.rotation_difference(d.normalized())
    for v in ob.data.vertices:
        p = q @ Vector(t3(v.co)) + Vector(p0)
        v.co = b(*p)
    return ob


def transform(ob, xf):
    for v in ob.data.vertices:
        v.co = b(*xf(t3(v.co)))
    ob.data.update()
    return ob


def join(name, parts):
    parts = [p for p in parts if p]
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = name
    ob.data.name = name
    return ob


def origin_at(ob, p):
    """Ставит точку вращения узла в p (координаты Three.js), геометрия на месте."""
    o = b(*p)
    for v in ob.data.vertices:
        v.co -= o
    ob.location = o
    return ob


def smooth(ob, angle=35):
    select_only(ob)
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle))
    except Exception:
        bpy.ops.object.shade_smooth()


def vcolor(ob, fn):
    """Цвет вершин по функции от координат Three.js."""
    me = ob.data
    attr = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    for i, v in enumerate(me.vertices):
        attr.data[i].color = fn(t3(v.co))


NICHES = {}


def niche(name, objs, offset):
    emp = link(bpy.data.objects.new(name, None))
    for ob in objs:
        smooth(ob, ob.get('smooth', 35))
        ob.parent = emp
    emp.location = b(*offset)
    NICHES[name] = (emp, objs)
    return emp


# ======================================================================
# ПОДИУМ: полированный чёрный мрамор с латунной инкрустацией на металлическом цоколе
# ======================================================================
marble = proc_mat('marble', 'marble', rough=0.12, coat=0.7, coat_rough=0.04)
brass = mat('brass', 0xc9a45c, metal=1.0, rough=0.22)
satin = mat('satin', 0x1a1c24, metal=0.9, rough=0.38)
shadowgap = mat('gap', 0x050507, rough=0.6)
T = TOP
pod_top = lathe('pod_top', [(0, T - 0.3), (1.99, T - 0.3), (2.04, T - 0.29), (2.065, T - 0.27), (2.07, T - 0.24), (2.07, T - 0.04),
                            (2.065, T - 0.015), (2.045, T - 0.003), (2.0, T), (0, T)], marble, seg=128)
inlay = lathe('inlay', [(1.935, T - 0.004), (1.965, T - 0.004), (1.966, T + 0.0015), (1.934, T + 0.0015)], brass, seg=128)
gap = lathe('gap', [(1.9, T - 0.345), (1.96, T - 0.345), (1.96, T - 0.3), (1.9, T - 0.3)], shadowgap, seg=96)
plinth = lathe('plinth', [(0, T - 0.47), (2.26, T - 0.47), (2.3, T - 0.46), (2.32, T - 0.44), (2.32, T - 0.375), (2.3, T - 0.355),
                          (2.27, T - 0.345), (0, T - 0.345)], satin, seg=128)
podium = join('Podium', [pod_top, inlay, gap, plinth])
podium['smooth'] = 30
niche('Podium', [podium], (-30, 10, 0))

# ======================================================================
# СПОРТ: ракетка, прозрачный тубус с мячами, термобутылка, напульсник
# ======================================================================
carbon = mat('carbon', 0x0c0d12, rough=0.22, coat=1.0, coat_rough=0.03)
lime = mat('lime', 0xc6ef2f, rough=0.3, coat=1.0, coat_rough=0.05)
strings = mat('strings', 0xf2efe2, rough=0.35, coat=0.3)
gripm = mat('grip', 0xf4f4f0, rough=0.75, sheen=0.4, sheen_tint=0xffffff)
felt = mat('felt', 0xc3df1c, rough=1.0, sheen=1.0, sheen_tint=0xf4ffb0, sheen_rough=0.35)
seam = mat('seam', 0xf6f6ee, rough=0.55)
pet = mat('pet', 0xeef4ff, rough=0.04, trans=1.0, ior=1.5)
steel = mat('steel', 0xdcdfe5, metal=1.0, rough=0.25)
rubber = mat('rubber', 0x16171c, rough=0.6, coat=0.2)
graphite = mat('powder', 0x23262f, rough=0.55, coat=0.35, coat_rough=0.3)
bamboo = mat('bamboo', 0xc49a6c, rough=0.55, coat=0.2)
terry = mat('terry', 0xc6ef2f, rough=1.0, sheen=1.0, sheen_tint=0xf0ffc0, sheen_rough=0.6)


def tennis_ball(name, r, c, spin=(0, 0, 0)):
    sp = sphere(name, r, (0, 0, 0), felt, 56, 28)
    al, pts = 0.3, []
    for i in range(140):
        t = i / 140 * math.pi * 2
        x = math.cos(t) * (1 - al) + al * math.cos(3 * t)
        y = math.sin(t) * (1 - al) - al * math.sin(3 * t)
        z = 2 * math.sqrt(al * (1 - al)) * math.sin(2 * t)
        n = math.sqrt(x * x + y * y + z * z)
        pts.append((x / n * r * 1.003, y / n * r * 1.003, z / n * r * 1.003))
    sm = tube(name + '_seam', pts[::4], r * 0.045, seam, closed=True, res=4, bres=2)
    ob = join(name, [sp, sm])
    return transform(ob, chain(rot_x(spin[0]), rot_y(spin[1]), rot_z(spin[2]), move(*c)))


# ракетка в собственных координатах: торец ручки в (0,0,0), голова вверх, плоскость струн XY
A, B, HC = 0.46, 0.6, 1.98
head = [(A * math.cos(2 * math.pi * i / 48), HC + B * math.sin(2 * math.pi * i / 48), 0) for i in range(48)]
rk = [tube('r_head', head, 0.03, carbon, closed=True, res=6, bres=5, depth_scale=1.55)]
for s in (-1, 1):  # горло
    rk.append(tube('r_throat', [(s * 0.21, HC - 0.56, 0), (s * 0.15, HC - 0.8, 0), (s * 0.06, 1.12, 0), (s * 0.045, 0.98, 0)], 0.027, carbon,
                   res=12, bres=5, depth_scale=1.5))
rk.append(tube('r_bridge', [(-0.25, HC - 0.5, 0), (0, HC - 0.56, 0), (0.25, HC - 0.5, 0)], 0.022, carbon, res=10, depth_scale=1.4))
for a0, a1 in ((80, 100), (-12, 12), (168, 192)):  # лаймовые вставки
    seg = [(A * 1.004 * math.cos(math.radians(a)), HC + B * 1.004 * math.sin(math.radians(a)), 0) for a in range(a0, a1 + 1, 4)]
    rk.append(tube('r_acc', seg, 0.0315, lime, res=4, bres=5, depth_scale=1.58))
oct8 = [(0.072 * math.cos(math.pi / 8 + i * math.pi / 4), 0.072 * math.sin(math.pi / 8 + i * math.pi / 4)) for i in range(8)]
handle = prism('r_handle', oct8, 'xz', 0.04, 1.0, carbon)
rk.append(bevel(handle, 0.01, 2))
# обмотка ручки: плотная спираль с нахлёстом
helix = [(0.08 * math.cos(t * 0.514), 0.07 + t * 0.00377, 0.08 * math.sin(t * 0.514)) for t in range(0, 221)]
rk.append(tube('r_grip', helix, 0.021, gripm, res=3, bres=3))
rk.append(lathe('r_cap', [(0, 0), (0.07, 0), (0.088, 0.012), (0.09, 0.045), (0.082, 0.06), (0, 0.06)], lime, seg=32))
for i in range(15):  # продольные струны
    x = -0.33 + i * 0.0471
    hy = B * 0.93 * math.sqrt(max(0, 1 - (x / (A * 0.95)) ** 2))
    zz = 0.004 * (1 if i % 2 else -1)
    rk.append(rod('r_s', (x, HC - hy, zz), (x, HC + hy, zz), 0.0045, strings))
for j in range(18):  # поперечные
    y = HC - 0.5 + j * 0.059
    hx = A * 0.93 * math.sqrt(max(0, 1 - ((y - HC) / (B * 0.95)) ** 2))
    zz = -0.004 * (1 if j % 2 else -1)
    rk.append(rod('r_s', (-hx, y, zz), (hx, y, zz), 0.0045, strings))
racket = join('sport_racket', rk)
BUTT = (0.05, TOP + 0.01, 0.55)
transform(racket, chain(rot_y(0.55), rot_z(0.36), move(*BUTT)))
origin_at(racket, BUTT)
racket['smooth'] = 50

# прозрачный тубус с двумя мячами
TUBE = (-1.0, TOP, -0.35)
tube_parts = [
    lathe('t_shell', [(0.28, 0.07), (0.295, 0.07), (0.295, 1.1), (0.285, 1.11), (0.28, 1.1), (0.28, 0.07)], pet, chain(move(*TUBE))),
    lathe('t_base', [(0, 0), (0.29, 0), (0.305, 0.01), (0.308, 0.08), (0.29, 0.09), (0, 0.09)], steel, move(*TUBE)),
    lathe('t_cap', [(0, 1.08), (0.3, 1.08), (0.312, 1.1), (0.312, 1.19), (0.3, 1.205), (0, 1.205)], rubber, move(*TUBE)),
]
tube_parts.append(tennis_ball('t_ball1', 0.26, (TUBE[0], TOP + 0.36, TUBE[2]), (0.3, 1.2, 0)))
tube_parts.append(tennis_ball('t_ball2', 0.26, (TUBE[0], TOP + 0.885, TUBE[2]), (1.9, 0.4, 0.7)))
# термобутылка с бамбуковой крышкой
BOT = (1.2, TOP, -0.72)
bottle = lathe('b_body', [(0, 0), (0.19, 0), (0.212, 0.02), (0.22, 0.07), (0.22, 0.8), (0.205, 0.88), (0.16, 0.93), (0.14, 0.95), (0, 0.95)], graphite, move(*BOT))
bring = lathe('b_ring', [(0.141, 0.93), (0.147, 0.93), (0.147, 0.955), (0.141, 0.955)], steel, move(*BOT))
bcap = lathe('b_cap', [(0, 0.95), (0.135, 0.95), (0.145, 0.965), (0.145, 1.11), (0.13, 1.14), (0, 1.14)], bamboo, move(*BOT))
bloop = tube('b_loop', [(0, 1.1, -0.07), (0, 1.24, -0.07), (0, 1.27, 0), (0, 1.24, 0.07), (0, 1.1, 0.07)], 0.02, rubber, xf=move(BOT[0], TOP, BOT[2]))
# напульсник и мяч на подиуме
band = lathe('wrist', [(0.13 + 0.06 * (1 - math.cos(2 * math.pi * i / 24)) / 2 * 2, 0.06 * math.sin(2 * math.pi * i / 24) + 0.06) for i in range(25)],
             terry, move(0.4, TOP, 1.0), seg=48)
rest_ball = tennis_ball('ball_rest', 0.26, (0.95, TOP + 0.26, 0.78), (0.4, 2.0, 0.3))
sport_static = join('sport_static', tube_parts + [bottle, bring, bcap, bloop, band, rest_ball])
ball = tennis_ball('sport_ball', 0.26, (0, 0, 0), (0, 0, 0))
niche('Sport', [sport_static, racket, ball], (0, 0, 0))

# ======================================================================
# КЛИНИКА: стетоскоп, янтарный флакон с пипеткой, фарфоровая пиала с капсулами
# ======================================================================
chrome = mat('chrome', 0xe8ebf0, metal=1.0, rough=0.08)
tubing = mat('tubing', 0x124a5c, rough=0.42, coat=0.4, coat_rough=0.2)
blackr = mat('blackrubber', 0x101116, rough=0.55)
amber = mat('amber', 0xa8520f, rough=0.03, trans=1.0, ior=1.52)
label = mat('label', 0xf3efe6, rough=0.8)
gold = mat('gold', 0xd4b06a, metal=1.0, rough=0.25)
porcelain = mat('porcelain', 0xf7f6f2, rough=0.12, coat=0.8, coat_rough=0.05)
capg = mat('cap_green', 0x2fbf86, rough=0.15, coat=1.0)
capw = mat('cap_white', 0xf4f4ef, rough=0.2, coat=1.0)
capc = mat('cap_coral', 0xf0575a, rough=0.15, coat=1.0)
tablet = mat('tablet', 0xf2f1ec, rough=0.7)
Y = TOP
CP = (0.75, Y, 0.85)  # грудная часть стетоскопа
chest = [
    lathe('c_diaph', [(0, 0.002), (0.3, 0.002), (0.34, 0.02), (0.355, 0.06), (0.345, 0.12), (0.3, 0.15), (0.18, 0.165), (0.11, 0.21), (0.09, 0.28), (0, 0.29)],
          chrome, move(*CP)),
    lathe('c_rim', [(0.34, 0.025), (0.375, 0.035), (0.38, 0.07), (0.37, 0.1), (0.34, 0.11)], blackr, move(*CP)),
    tube('c_stem', [(CP[0], Y + 0.2, CP[2]), (CP[0] - 0.22, Y + 0.2, CP[2] - 0.05), (CP[0] - 0.38, Y + 0.17, CP[2] - 0.08)], 0.042, chrome, res=8),
]
path = [(CP[0] - 0.36, Y + 0.16, CP[2] - 0.08), (CP[0] - 0.6, Y + 0.05, CP[2] - 0.05), (0.0, Y + 0.046, 1.15), (-0.75, Y + 0.046, 1.15),
        (-1.35, Y + 0.046, 0.55), (-1.4, Y + 0.046, -0.25), (-1.0, Y + 0.046, -0.8), (-0.35, Y + 0.046, -0.95), (0.1, Y + 0.05, -0.7)]
chest.append(tube('c_tubing', path, 0.046, tubing, res=40, bres=6))
YK = (0.18, Y + 0.06, -0.62)
chest.append(sphere('c_yoke', 0.07, YK, chrome, 24, 12, (1.3, 0.8, 1.0)))
for s, tip in ((1, (0.95, Y + 0.05, -1.05)), (-1, (0.55, Y + 0.05, -1.45))):
    mid = (YK[0] + (tip[0] - YK[0]) * 0.5 + s * 0.12, Y + 0.05, YK[2] + (tip[2] - YK[2]) * 0.5 + 0.1)
    chest.append(tube('c_bin', [YK, mid, tip], 0.022, chrome, res=16, bres=4))
    chest.append(sphere('c_ear', 0.062, (tip[0], tip[1] + 0.012, tip[2]), blackr, 24, 12, (1.0, 0.8, 1.25)))
# флакон с пипеткой
FL = (1.15, Y, -0.35)
flask = [
    lathe('f_glass', [(0, 0), (0.29, 0), (0.315, 0.025), (0.32, 0.07), (0.32, 0.6), (0.3, 0.68), (0.2, 0.75), (0.15, 0.78), (0.15, 0.84), (0, 0.84)], amber, move(*FL)),
    lathe('f_label', [(0.324, 0.16), (0.327, 0.17), (0.327, 0.5), (0.324, 0.51)], label, move(*FL)),
    lathe('f_foil', [(0.328, 0.46), (0.33, 0.465), (0.33, 0.48), (0.328, 0.485)], gold, move(*FL)),
    lathe('f_collar', [(0, 0.82), (0.165, 0.82), (0.175, 0.84), (0.175, 0.98), (0.165, 0.995), (0, 0.995)], blackr, move(*FL)),
    lathe('f_bulb', [(0, 0.99), (0.11, 0.99), (0.125, 1.03), (0.13, 1.12), (0.12, 1.2), (0.09, 1.25), (0.04, 1.275), (0, 1.28)], blackr, move(*FL)),
]
# пиала с капсулами и таблетками
DI = (-0.25, Y, 0.3)
dish = lathe('d_dish', [(0, 0), (0.22, 0), (0.24, 0.01), (0.3, 0.05), (0.45, 0.09), (0.52, 0.12), (0.535, 0.135), (0.52, 0.14), (0.44, 0.105),
                        (0.28, 0.07), (0, 0.065)], porcelain, move(*DI), seg=96)
pills = [dish]


def capsule(name, ca, cb, c, ry, rz=0.0):
    r, ln, prof_a, prof_b = 0.062, 0.1, [], []
    for i in range(11):
        a = -math.pi / 2 + i / 10 * math.pi / 2
        prof_a.append((math.cos(a) * r, math.sin(a) * r - ln))
    prof_a.append((r, 0))
    pa = lathe(name + 'a', prof_a + [(0, 0.0001)], ca, seg=32)
    pb = lathe(name + 'b', [(p[0], -p[1]) for p in prof_a][::-1] + [(0, -0.0001)], cb, seg=32)
    ob = join(name, [pa, pb])
    return transform(ob, chain(rot_z(math.pi / 2), rot_y(ry), rot_z(rz), move(*c)))


for i, (ca, cb, x, z, ry) in enumerate(((capg, capw, -0.1, 0.05, 0.4), (capc, capw, 0.12, -0.08, 1.9), (capg, capw, 0.02, 0.18, 2.8),
                                        (capc, capw, -0.32, 1.05, 1.1), (capg, capw, 0.25, 1.3, 2.2))):
    yy = Y + 0.13 if z < 0.5 else Y + 0.062
    cx, cz = (DI[0] + x, DI[2] + z) if z < 0.5 else (x, z)
    pills.append(capsule('cap%d' % i, ca, cb, (cx, yy, cz), ry, 0.12 if z < 0.5 else 0))
for x, z in ((-0.15, -0.15), (0.2, 0.15), (-0.5, 1.3)):
    yy = Y + 0.115 if abs(x) < 0.3 and z < 0.5 else Y + 0.02
    cx, cz = (DI[0] + x, DI[2] + z) if z < 0.5 else (x, z)
    t = lathe('tab', [(0, 0), (0.06, 0), (0.075, 0.008), (0.078, 0.02), (0.075, 0.032), (0.06, 0.04), (0, 0.04)], tablet, move(cx, yy - 0.02, cz), seg=32)
    pills.append(t)
clinic_static = join('clinic_static', chest + flask + pills)
niche('Clinic', [clinic_static], (10, 0, 0))

# ======================================================================
# РЕСТОРАН: доска из ореха, чашка капучино на блюдце, круассан, ложка, зёрна, молочник
# ======================================================================
walnut = proc_mat('walnut', 'walnut', rough=0.38, coat=0.5, coat_rough=0.2)
glaze = mat('glaze', 0xf4efe4, rough=0.1, coat=0.8, coat_rough=0.04)
clay = mat('clay', 0xb9a68e, rough=0.8)
spoonm = mat('spoon', 0xd9dde4, metal=1.0, rough=0.16)
bean = mat('bean', 0x3d1e0e, rough=0.3, coat=0.8, coat_rough=0.15)
crois = mat('croissant', 0xffffff, rough=0.42, coat=0.5, coat_rough=0.3, vcol=True)
lattem = mat('latte', 0xa26a3c, rough=0.25, coat=1.0)
BOARD_T = TOP + 0.07
board = prism('food_board', rr_loop(2.5, 1.55, 0.28, 10) + [], 'xz', TOP, BOARD_T, walnut, rot_y(0.22))
bevel(board, 0.018, 3)
# ручка доски с отверстием
handle_b = prism('fb_handle', rr_loop(0.5, 0.36, 0.16, 8, 1.42, 0.0), 'xz', TOP, BOARD_T, walnut, rot_y(0.22))
bevel(handle_b, 0.016, 3)
board = join('food_board', [board, handle_b])
C = (0.35, -0.3)
Y0 = BOARD_T
saucer = lathe('saucer', [(0, Y0), (0.5, Y0), (0.52, Y0 + 0.012), (0.55, Y0 + 0.02), (0.78, Y0 + 0.055), (0.95, Y0 + 0.1), (0.98, Y0 + 0.115),
                          (0.96, Y0 + 0.125), (0.8, Y0 + 0.085), (0.6, Y0 + 0.055), (0, Y0 + 0.05)], glaze, move(C[0], 0, C[1]), seg=96)
YC = Y0 + 0.05
cup = lathe('cup', [(0, YC), (0.38, YC), (0.4, YC + 0.02), (0.42, YC + 0.04), (0.58, YC + 0.16), (0.74, YC + 0.42), (0.82, YC + 0.75), (0.85, YC + 1.02),
                    (0.845, YC + 1.04), (0.83, YC + 1.045), (0.815, YC + 1.03), (0.79, YC + 0.75), (0.71, YC + 0.42), (0.52, YC + 0.18), (0, YC + 0.14)],
            glaze, move(C[0], 0, C[1]), seg=96)
foot = lathe('cupfoot', [(0.36, YC - 0.001), (0.41, YC - 0.001), (0.41, YC + 0.012), (0.36, YC + 0.012)], clay, move(C[0], 0, C[1]), seg=64)
hnd = tube('cup_handle', [(C[0] + 0.78, YC + 0.82, C[1]), (C[0] + 1.08, YC + 0.88, C[1]), (C[0] + 1.2, YC + 0.6, C[1]), (C[0] + 1.04, YC + 0.32, C[1]),
                          (C[0] + 0.7, YC + 0.3, C[1])], 0.055, glaze, res=24, bres=6, depth_scale=None)
transform(hnd, chain(move(-C[0], 0, -C[1]), scl(1, 1, 1), move(C[0], 0, C[1])))
spoon = join('spoon', [
    sphere('sp_bowl', 0.12, (0, 0, 0), spoonm, 32, 16, (1.0, 0.18, 1.55)),
    tube('sp_handle', [(0, 0.01, 0.17), (0, 0.03, 0.4), (0, 0.045, 0.65), (0, 0.05, 0.78)], 0.022, spoonm, res=12, depth_scale=None)])
transform(spoon, chain(scl(1, 1, 1), rot_y(-0.9), move(C[0] + 0.62, Y0 + 0.095, C[1] + 0.52)))


def croissant_ob():
    U, V = 140, 40
    bm = bmesh.new()
    rows = []
    for i in range(U + 1):
        u = i / U
        an = (u - 0.5) * 2.5
        R = 0.62
        cx, cz = math.sin(an) * R, -math.cos(an) * R + R
        nx, nz = math.sin(an), -math.cos(an)
        rid = abs(math.sin(u * math.pi * 7)) ** 0.6
        r = 0.27 * (0.28 + 0.72 * math.sin(math.pi * u) ** 0.75) * (0.9 + 0.14 * rid)
        row = []
        for j in range(V):
            v = j / V * math.pi * 2
            px, py = math.cos(v), math.sin(v) * 0.82
            if py < -0.38:
                py = -0.38 + (py + 0.38) * 0.15
            row.append(bm.verts.new(b(cx + nx * px * r, py * r, cz + nz * px * r)))
        rows.append(row)
    for i in range(U):
        for j in range(V):
            a, c = rows[i], rows[i + 1]
            bm.faces.new((a[j], a[(j + 1) % V], c[(j + 1) % V], c[j]))
    for row in (rows[0], rows[-1]):
        bm.faces.new(row)
    ob = from_bm('croissant', bm, crois)

    def col(p):
        u_rid = 0.5 + 0.5 * math.sin(math.atan2(p[0], 0.62 - p[2]) * 7 / 1.25 * math.pi / 1.0)
        top = max(0.0, min(1.0, (p[1] + 0.05) / 0.25))
        g = (0.78, 0.48, 0.16)
        l = (0.94, 0.75, 0.45)
        d = (0.56, 0.29, 0.09)
        k1 = (1 - u_rid) * 0.55
        k2 = top * u_rid * 0.45
        srgb = [(g[i] * (1 - k1) + l[i] * k1) * (1 - k2) + d[i] * k2 for i in range(3)]
        return tuple(c ** 2.2 for c in srgb) + (1.0,)  # цвет вершин хранится в линейном пространстве
    vcolor(ob, col)
    return ob


cr = croissant_ob()
miny = min(t3(v.co)[1] for v in cr.data.vertices)
transform(cr, chain(scl(1.18, 1.18, 1.18), rot_y(2.35), move(-0.75, BOARD_T - miny * 1.18 + 0.002, 0.3)))
cr['smooth'] = 80
beans = []
for i, (x, z, ry, on_board) in enumerate(((-0.15, 0.62, 0.3, 1), (0.05, 0.45, 1.7, 1), (-0.35, 0.72, 2.6, 1), (1.45, 1.05, 0.9, 0),
                                           (-1.55, 0.95, 2.2, 0), (1.6, 0.55, 3.5, 0), (-1.3, 1.25, 1.2, 0))):
    yb = (BOARD_T if on_board else TOP) + 0.058
    bb = sphere('bean%d' % i, 0.1, (0, 0, 0), bean, 28, 16, (1.0, 0.6, 0.74))
    crease = box('crease', 0.17, 0.012, 0.014, (0, 0.058, 0), blackr)
    beans.append(transform(join('bean%d' % i, [bb, crease]), chain(rot_y(ry), move(x, yb, z))))
pitcher = lathe('pitcher', [(0, TOP), (0.22, TOP), (0.24, TOP + 0.02), (0.25, TOP + 0.3), (0.21, TOP + 0.5), (0.2, TOP + 0.62), (0.215, TOP + 0.66),
                            (0.205, TOP + 0.665), (0.19, TOP + 0.62), (0.2, TOP + 0.5), (0.235, TOP + 0.3), (0, TOP + 0.03)], glaze, move(-1.45, 0, -0.55), seg=64)
ph = tube('pitcher_h', [(-1.45 - 0.22, TOP + 0.55, -0.55), (-1.45 - 0.38, TOP + 0.5, -0.55), (-1.45 - 0.38, TOP + 0.25, -0.55), (-1.45 - 0.24, TOP + 0.18, -0.55)],
          0.03, glaze, res=12)
food_static = join('food_static', [saucer, cup, foot, hnd, spoon, cr] + beans + [pitcher, ph])
food_static['smooth'] = 60
latte = lathe('food_latte', [(0, 0), (0.8, 0), (0.81, -0.01), (0, -0.01)], lattem, seg=96)
transform(latte, move(C[0], YC + 0.93, C[1]))
origin_at(latte, (C[0], YC + 0.93, C[1]))
niche('Food', [board, food_static, latte], (20, 0, 0))

# ======================================================================
# УСЛУГИ: архитектурный макет виллы на дубовой подложке, рулон чертежа, рулетка, карандаш
# ======================================================================
oak = proc_mat('oak', 'oak', rough=0.5, coat=0.3, coat_rough=0.3)
plaster = mat('plaster', 0xf4f2ec, rough=0.75)
sage = mat('ground', 0xc9d1bf, rough=0.95)
concrete = mat('concrete', 0xbdbbb6, rough=0.85)
glassm = mat('glass', 0xe8f2ff, rough=0.02, trans=1.0, ior=1.5)
warm = mat('warmlight', 0x2a1a10, rough=0.9, emit=0xffb066, emit_strength=2.2)
slat = mat('slat', 0xa8744a, rough=0.6, coat=0.2)
roof = mat('roof', 0x34363d, rough=0.7)
water = mat('water', 0x1e86c8, rough=0.03, coat=1.0, emit=0x0a3c66, emit_strength=0.6)
treem = mat('treecanopy', 0xe9ece4, rough=0.85)
paper = mat('blueprint', 0x2f5d9e, rough=0.85)
paperw = mat('paperend', 0xe8eef8, rough=0.85)
yellow = mat('tape_yellow', 0xf2c230, rough=0.35, coat=0.6)
TB = TOP + 0.1
home_base = prism('home_base', rr_loop(2.75, 2.05, 0.08, 6), 'xz', TOP, TB, oak)
bevel(home_base, 0.015, 3)
G = TB + 0.02
ground = prism('ground', rr_loop(2.62, 1.92, 0.06, 6), 'xz', TB, G, sage)
hp = [ground]
# бассейн с бортиком
PX, PZ = 0.66, 0.55
hp.append(prism('coping', rr_loop(0.92, 0.56, 0.02, 2, PX, PZ), 'xz', G, G + 0.03, concrete))
hp.append(prism('pool', rr_loop(0.78, 0.42, 0.01, 2, PX, PZ), 'xz', G + 0.031, G + 0.032, water))
hp.append(prism('terrace', rr_loop(1.0, 0.45, 0.01, 2, -0.5, 0.72), 'xz', G, G + 0.02, concrete))
HX, HZ = -0.1, -0.3
hp.append(bevel(box('vol_a', 0.62, 0.7, 1.05, (HX - 0.72, G + 0.35, HZ), plaster), 0.006, 2))
hp.append(box('interior', 1.0, 0.6, 0.92, (HX + 0.13, G + 0.31, HZ - 0.02), warm))
hp.append(box('livglass', 1.1, 0.66, 1.02, (HX + 0.13, G + 0.33, HZ), glassm))
for i in range(6):
    hp.append(box('mull', 0.02, 0.66, 0.02, (HX - 0.42 + i * 0.22, G + 0.33, HZ + 0.51), roof))
hp.append(bevel(box('slab1', 2.15, 0.07, 1.25, (HX + 0.1, G + 0.7, HZ), plaster), 0.006, 2))
UPY = G + 0.735 + 0.3
hp.append(box('up_core', 1.82, 0.58, 1.02, (HX + 0.3, UPY, HZ), roof))
x = -0.6
while x <= 1.2:
    if not (0.3 < x < 1.02):
        hp.append(box('slat', 0.04, 0.6, 0.028, (HX + x, UPY, HZ + 0.53), slat))
    hp.append(box('slat', 0.04, 0.6, 0.028, (HX + x, UPY, HZ - 0.53), slat))
    x += 0.065
z = -0.48
while z <= 0.48:
    for xs in (-0.62, 1.22):
        hp.append(box('slat', 0.028, 0.6, 0.04, (HX + xs, UPY, HZ + z), slat))
    z += 0.065
hp.append(box('strip', 0.7, 0.4, 0.02, (HX + 0.66, UPY, HZ + 0.515), warm))
hp.append(box('upglass', 0.72, 0.42, 0.012, (HX + 0.66, UPY, HZ + 0.53), glassm))
hp.append(bevel(box('roof2', 2.0, 0.06, 1.18, (HX + 0.3, UPY + 0.33, HZ), plaster), 0.006, 2))
hp.append(box('rooftop', 0.3, 0.08, 0.3, (HX - 0.25, UPY + 0.4, HZ - 0.25), roof))
house = join('home_static', [home_base] + hp)
trees = []
for i, (x, z, k) in enumerate(((-1.08, 0.55, 1.0), (1.1, -0.62, 1.15), (-1.12, -0.72, 0.85))):
    trunk = lathe('trunk', [(0, 0), (0.022, 0), (0.016, 0.42), (0, 0.42)], brass, seg=12)
    can = sphere('canopy', 0.22, (0, 0.56, 0), treem, 32, 16, (1.0, 1.15, 1.0))
    can2 = sphere('canopy2', 0.15, (0.1, 0.46, 0.06), treem, 24, 12)
    t = join('home_tree%d' % i, [trunk, can, can2])
    transform(t, chain(scl(k, k, k), move(x, G, z)))
    origin_at(t, (x, G, z))
    trees.append(t)
# рулон чертежа, рулетка, карандаш
roll = lathe('roll', [(0, -0.5), (0.085, -0.5), (0.09, -0.49), (0.09, 0.49), (0.085, 0.5), (0, 0.5)], paper, seg=48)
rend = [lathe('rollend', [(0.02, s * 0.5005), (0.084, s * 0.5005), (0.084, s * 0.501), (0.02, s * 0.501)], paperw, seg=48) for s in (-1, 1)]
band_r = lathe('rollband', [(0.091, 0.1), (0.095, 0.105), (0.095, 0.13), (0.091, 0.135)], blackr, seg=48)
rollo = transform(join('roll', [roll] + rend + [band_r]), chain(rot_z(math.pi / 2), rot_y(0.35), move(-0.6, TOP + 0.09, 1.35)))
tape = prism('tape_body', rr_loop(0.36, 0.36, 0.1, 8), 'xy', -0.07, 0.07, yellow, chain(rot_x(-math.pi / 2), move(1.2, TOP + 0.07, 1.05)))
bevel(tape, 0.02, 3)
tape_side = prism('tape_side', rr_loop(0.26, 0.26, 0.08, 8), 'xy', -0.075, 0.075, blackr, chain(rot_x(-math.pi / 2), move(1.2, TOP + 0.07, 1.05)))
blade = box('blade', 0.5, 0.006, 0.07, (1.2 - 0.43, TOP + 0.004, 1.05), yellow)
hookb = box('hook', 0.012, 0.04, 0.07, (1.2 - 0.68, TOP + 0.022, 1.05), steel)
hex6 = [(0.028 * math.cos(i * math.pi / 3), 0.028 * math.sin(i * math.pi / 3)) for i in range(6)]
pencil = prism('pencil', hex6, 'xz', -0.38, 0.32, mat('pencil', 0x23262f, rough=0.4, coat=0.6), )
tip = lathe('ptip', [(0.027, 0.32), (0.006, 0.42), (0, 0.43)], mat('wood_tip', 0xd7b48a, rough=0.7), seg=6)
pen = transform(join('pencil', [pencil, tip]), chain(rot_z(math.pi / 2), rot_y(-0.5), move(0.45, TOP + 0.028, 1.45)))
home_extra = join('home_tools', [rollo, tape, tape_side, blade, hookb, pen])
niche('Home', [house, home_extra] + trees, (30, 0, 0))

# ======================================================================
# развёртка, запекание цвета (мрамор, дерево) и AO, экспорт
# ======================================================================
bpy.ops.mesh.primitive_plane_add(size=80, location=(10, 0, TOP))
floor = bpy.context.active_object
floor.name = 'bake_floor'

ng = bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree')
try:
    ng.interface.new_socket(name='Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
except AttributeError:
    ng.inputs.new('NodeSocketFloat', 'Occlusion')

AO_RES = {'Podium': 1024, 'sport_static': 1024, 'sport_racket': 512, 'sport_ball': 256, 'clinic_static': 1024, 'food_board': 1024,
          'food_static': 1024, 'food_latte': 128, 'home_static': 1024, 'home_tools': 512}
COLOR_RES = {'Podium': 2048, 'food_board': 1024, 'home_static': 1024}


def out_node(nt):
    return next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')


def finalize(ob):
    select_only(ob)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.005)
    bpy.ops.object.mode_set(mode='OBJECT')
    for i, slot in enumerate(ob.material_slots):
        m = slot.material.copy()
        m.name = slot.material.name.split('.')[0] + '.' + ob.name
        ob.material_slots[i].material = m
    mats = [s.material for s in ob.material_slots]
    if ob.name in COLOR_RES and any(m.get('bake_color') for m in mats):
        img = bpy.data.images.new('col_' + ob.name, COLOR_RES[ob.name], COLOR_RES[ob.name])
        tmp = []
        for m in mats:
            nt = m.node_tree
            bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
            em = nt.nodes.new('ShaderNodeEmission')
            src = bsdf.inputs['Base Color'].links[0].from_socket if bsdf.inputs['Base Color'].links else None
            if src:
                nt.links.new(src, em.inputs['Color'])
            else:
                em.inputs['Color'].default_value = bsdf.inputs['Base Color'].default_value
            nt.links.new(em.outputs['Emission'], out_node(nt).inputs['Surface'])
            tex = nt.nodes.new('ShaderNodeTexImage')
            tex.image = img
            nt.nodes.active = tex
            tmp.append((m, bsdf, em, tex))
        print('bake color', ob.name, flush=True)
        select_only(ob)
        bpy.ops.object.bake(type='EMIT')
        img.pack()
        for m, bsdf, em, tex in tmp:
            nt = m.node_tree
            nt.links.new(bsdf.outputs['BSDF'], out_node(nt).inputs['Surface'])
            nt.nodes.remove(em)
            if m.get('bake_color'):
                nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
            else:
                nt.nodes.remove(tex)
    res = AO_RES.get(ob.name, 512)
    ao = bpy.data.images.new('ao_' + ob.name, res, res)
    ao.colorspace_settings.name = 'Non-Color'
    aonodes = []
    for m in mats:
        nt = m.node_tree
        tex = nt.nodes.new('ShaderNodeTexImage')
        tex.image = ao
        nt.nodes.active = tex
        aonodes.append((m, tex))
    print('bake ao', ob.name, flush=True)
    select_only(ob)
    bpy.ops.object.bake(type='AO')
    ao.pack()
    for m, tex in aonodes:
        nt = m.node_tree
        sep = nt.nodes.new('ShaderNodeSeparateColor')
        nt.links.new(tex.outputs['Color'], sep.inputs['Color'])
        gn = nt.nodes.new('ShaderNodeGroup')
        gn.node_tree = ng
        nt.links.new(sep.outputs[0], gn.inputs[0])


for name, (emp, objs) in NICHES.items():
    for ob in objs:
        finalize(ob)

bpy.data.objects.remove(floor, do_unlink=True)
FILES = {'Podium': 'niche-podium.glb', 'Sport': 'niche-sport.glb', 'Clinic': 'niche-clinic.glb', 'Food': 'niche-food.glb', 'Home': 'niche-home.glb'}
for name, (emp, objs) in NICHES.items():
    emp.location = (0, 0, 0)
    for o in bpy.context.selected_objects:
        o.select_set(False)
    emp.select_set(True)
    for ob in objs:
        ob.select_set(True)
    path = os.path.join(OUT, FILES[name])
    kw = dict(filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_apply=False,
              export_materials='EXPORT', export_image_format='JPEG', export_jpeg_quality=85, export_tangents=False)
    try:
        bpy.ops.export_scene.gltf(**kw)
    except TypeError:
        kw.pop('export_jpeg_quality')
        bpy.ops.export_scene.gltf(**kw)
    print('saved', path, sum(len(o.data.vertices) for o in objs), 'verts', flush=True)
