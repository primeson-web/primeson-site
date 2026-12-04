"""Блок «Узнайте свой бизнес»: подиум и 4 набора (спорт, клиника, ресторан, услуги) с физическими материалами,
запечёнными текстурами (мрамор, дерево) и ambient occlusion. Экспорт в 5 файлов .glb.

Запуск (из папки проекта, вывод в папку OUT):
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P tools/blender/niches.py -- OUT

Координаты в скрипте в системе Three.js (Y вверх, Z к зрителю) и в пространстве группы ниши на странице.
Верх подиума Y = TOP. Узлы, которые страница анимирует: sport_racket, sport_ball, food_cloche, home_tree0..2;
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
tubing_ob = tube('clinic_tubing', path, 0.046, tubing, res=40, bres=6)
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
                                        (capc, capw, -0.45, 1.5, 1.1), (capg, capw, 0.3, 1.55, 2.2))):
    yy = Y + 0.13 if z < 0.5 else Y + 0.062
    cx, cz = (DI[0] + x, DI[2] + z) if z < 0.5 else (x, z)
    pills.append(capsule('cap%d' % i, ca, cb, (cx, yy, cz), ry, 0.12 if z < 0.5 else 0))
for x, z in ((-0.15, -0.15), (0.2, 0.15), (-0.95, 1.45)):  # таблетки вне петли трубки, чтобы не лежали на ней
    yy = Y + 0.115 if abs(x) < 0.3 and z < 0.5 else Y + 0.02
    cx, cz = (DI[0] + x, DI[2] + z) if z < 0.5 else (x, z)
    t = lathe('tab', [(0, 0), (0.06, 0), (0.075, 0.008), (0.078, 0.02), (0.075, 0.032), (0.06, 0.04), (0, 0.04)], tablet, move(cx, yy - 0.02, cz), seg=32)
    pills.append(t)
# вау-детализация: отдельные узлы, чтобы страница навесила свой шейдер на хром, резину, стекло, фарфор
clinic_chest = join('clinic_chest', chest)
clinic_flask = join('clinic_flask', flask)
clinic_dish = join('clinic_dish', pills)
niche('Clinic', [clinic_chest, tubing_ob, clinic_flask, clinic_dish], (10, 0, 0))

# ======================================================================
# РЕСТОРАН (fine dining): чёрная лаковая подстановочная тарелка с золотым кантом, фарфоровая тарелка под серебряным клошем,
# приборы, бутылка вина с золотой фольгой, два хрустальных бокала (в одном вино), латунный подсвечник со свечой.
# Клош отдельным узлом food_cloche (origin в центре его кромки): страница приподнимает его и показывает карточку брони.
# ======================================================================
lacquer = mat('lacquer', 0x0c0c0f, rough=0.14, coat=1.0, coat_rough=0.03)
silver = mat('silver', 0xe9ebef, metal=1.0, rough=0.07)
crystal = mat('crystal', 0xffffff, rough=0.02, trans=1.0, ior=1.5)
wine = mat('wine', 0x4a0712, rough=0.06, coat=1.0, coat_rough=0.02)
bottleg = mat('bottleglass', 0x0b1510, rough=0.05, coat=1.0, coat_rough=0.02)
wax = mat('wax', 0xf2ece0, rough=0.5, sheen=0.4)
CH = (-0.3, 0.3)
Y = TOP
charger = lathe('charger', [(0, 0), (0.92, 0), (0.95, 0.01), (0.965, 0.03), (0.96, 0.045), (0.93, 0.05), (0.86, 0.045), (0, 0.045)],
                lacquer, move(CH[0], Y, CH[1]), seg=128)
crim = lathe('charger_rim', [(0.875, 0.0462), (0.885, 0.0505), (0.905, 0.0522), (0.915, 0.0508), (0.925, 0.048)], gold, move(CH[0], Y, CH[1]), seg=128)
PB = Y + 0.045
plate = lathe('plate', [(0, 0), (0.4, 0), (0.42, 0.01), (0.45, 0.03), (0.66, 0.07), (0.7, 0.085), (0.695, 0.095), (0.62, 0.08), (0.44, 0.045), (0, 0.04)],
              porcelain, move(CH[0], PB, CH[1]), seg=128)
# приборы лежат по сторонам: нож справа, вилка слева
# приборы: объёмные, собраны по сечениям (суперэллипс) вдоль длины; нож справа, вилка слева
def loft(name, secs, material, n=28, xf=ID):
    """secs = [(x, y, z, полуширина, полутолщина, показатель формы), ...] вдоль предмета; концы закрыты."""
    bm = bmesh.new()
    rings = []
    for (x, y, z, hw, hh, ex) in secs:
        ring = []
        for k in range(n):
            a = 2 * math.pi * k / n
            c, s_ = math.cos(a), math.sin(a)
            px = hw * math.copysign(abs(c) ** (2 / ex), c)
            py = hh * math.copysign(abs(s_) ** (2 / ex), s_)
            ring.append(bm.verts.new(b(*xf((x + px, y + py, z)))))
        rings.append(ring)
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(n):
            bm.faces.new((r0[k], r0[(k + 1) % n], r1[(k + 1) % n], r1[k]))
    for ring, rev in ((rings[0], True), (rings[-1], False)):
        c = sum((v.co for v in ring), Vector()) / n
        cv = bm.verts.new(c)
        for k in range(n):
            f = (ring[k], ring[(k + 1) % n], cv)
            bm.faces.new(f[::-1] if rev else f)
    return from_bm(name, bm, material)


def handle_secs(z0, ln, sgn):
    """Ручка: скруглённый торец, полнее к концу, сужается к шейке; лежит на столе (низ на Y)."""
    out = []
    for i in range(15):
        u = i / 14
        hw = 0.039 * (0.55 + 0.45 * math.sin(min(1, u * 6) * math.pi / 2)) * (1 - 0.38 * u ** 1.6)
        hh = 0.017 * (0.6 + 0.4 * math.sin(min(1, u * 6) * math.pi / 2)) * (1 - 0.25 * u)
        out.append((0, Y + 0.017 + 0.004 * math.sin(u * math.pi), z0 - sgn * u * ln, hw, hh, 2.6))
    return out


# нож: ручка 0.46, шейка-больстер, лезвие 0.52 со скосом к кромке и прямым обухом
KX, KZ = 0.78, 0.9
ksecs = handle_secs(0, 0.46, 1)
ksecs += [(0, Y + 0.016, -0.48, 0.017, 0.013, 2.2), (0, Y + 0.012, -0.5, 0.02, 0.009, 2.4)]
for i in range(1, 17):
    u = i / 16
    w = 0.046 * (1 - u ** 2.4) + 0.003 if u < 1 else 0.003
    w = 0.03 + (0.046 - 0.03) * min(1, u * 4) if u < 0.25 else w
    out_x = -0.018 + w  # обух прямой по одной стороне, кромка закругляется к острию
    ksecs.append((out_x - 0.018, Y + 0.006, -0.5 - u * 0.52, w, 0.0055 * (1 - 0.5 * u) + 0.001, 1.4))
knife = loft('knife', ksecs, silver, xf=move(KX, 0, KZ))
# вилка: ручка, узкая шейка, голова приподнята, четыре зубца со скруглёнными концами
FX, FZ = -1.45, 0.92
fsecs = handle_secs(0, 0.48, 1)
neck = [(-0.5, 0.015, 0.011, Y + 0.018), (-0.56, 0.012, 0.009, Y + 0.02), (-0.62, 0.02, 0.008, Y + 0.026), (-0.68, 0.042, 0.007, Y + 0.034),
        (-0.72, 0.054, 0.007, Y + 0.038), (-0.75, 0.056, 0.007, Y + 0.04)]
fsecs += [(0, y, z, hw, hh, 2.4) for (z, hw, hh, y) in neck]
fork = loft('fork', fsecs, silver, xf=move(FX, 0, FZ))
tines = []
for k in range(4):
    tx = -0.0435 + k * 0.029
    ts = []
    for i in range(9):
        u = i / 8
        hw = 0.0085 * (1 - 0.35 * u) if u < 0.9 else 0.0085 * 0.65 * (1 - (u - 0.9) / 0.1 * 0.7)
        ts.append((tx, Y + 0.04 - 0.012 * u ** 2, -0.745 - u * 0.2, hw, 0.0065 * (1 - 0.3 * u), 2.4))
    tines.append(loft('tine%d' % k, ts, silver, n=16, xf=move(FX, 0, FZ)))
fork = join('fork', [fork] + tines)
food_table = join('food_table', [charger, crim, plate, knife, fork])
food_table['smooth'] = 40
# клош: тонкая полированная полусфера с бортиком и золотой ручкой
YC = PB + 0.073
cl = lathe('cloche', [(0.58, 0), (0.59, 0.012), (0.586, 0.03), (0.56, 0.12), (0.52, 0.24), (0.45, 0.35), (0.35, 0.44), (0.22, 0.5), (0.1, 0.525), (0, 0.53),
                      (0, 0.518), (0.1, 0.512), (0.215, 0.488), (0.34, 0.43), (0.44, 0.34), (0.508, 0.235), (0.548, 0.118), (0.57, 0.012), (0.58, 0)],
           silver, move(CH[0], YC, CH[1]), seg=128)
knob = lathe('knob', [(0, 0.52), (0.035, 0.52), (0.03, 0.56), (0.06, 0.59), (0.07, 0.62), (0.06, 0.65), (0.035, 0.665), (0, 0.67)], gold, move(CH[0], YC, CH[1]), seg=48)
food_cloche = join('food_cloche', [cl, knob])
food_cloche['smooth'] = 60
origin_at(food_cloche, (CH[0], YC, CH[1]))
# бутылка вина: тёмное стекло, этикетка (текст рисует страница), золотая фольга
BT = (0.95, -0.8)
bottle = lathe('bottle', [(0, 0.07), (0.08, 0.05), (0.2, 0.012), (0.238, 0), (0.262, 0.012), (0.27, 0.05), (0.27, 1.06), (0.264, 1.14), (0.242, 1.22),
                          (0.2, 1.3), (0.152, 1.38), (0.122, 1.46), (0.11, 1.54), (0.106, 1.62), (0.105, 1.8), (0.116, 1.815), (0.119, 1.86), (0.113, 1.9),
                          (0.1, 1.91), (0, 1.91)], bottleg, move(BT[0], Y, BT[1]), seg=128)
# этикетка (рисунок и золото рисует страница), лента на горлышке, фольга с ободком и плоским верхом
blabel = lathe('b_label', [(0.271, 0.3), (0.2735, 0.305), (0.2735, 0.795), (0.271, 0.8)], label, move(BT[0], Y, BT[1]), seg=128)
collar = lathe('b_collar', [(0.12, 1.47), (0.1245, 1.475), (0.1155, 1.535), (0.1115, 1.54)], gold, move(BT[0], Y, BT[1]), seg=96)
foil = lathe('b_foil', [(0.108, 1.6), (0.1095, 1.605), (0.1095, 1.79), (0.1105, 1.8), (0.119, 1.812), (0.1225, 1.86), (0.117, 1.912), (0.1035, 1.922),
                        (0.06, 1.924), (0, 1.925)], gold, move(BT[0], Y, BT[1]), seg=96)
ring_f = lathe('b_foilring', [(0.1225, 1.83), (0.1245, 1.833), (0.1245, 1.842), (0.1225, 1.845)], gold, move(BT[0], Y, BT[1]), seg=96)
food_bottle = join('food_bottle', [bottle, blabel, collar, foil, ring_f])
food_bottle['smooth'] = 50
# бокалы для бордо: тонкая стенка и кромка, тонкая ножка, выпуклая подставка; в первом вино
GP = [(1.15, 0.45), (1.52, -0.18)]
glass_prof = [(0, 0), (0.215, 0), (0.228, 0.003), (0.231, 0.008), (0.222, 0.013), (0.12, 0.024), (0.045, 0.04), (0.022, 0.07), (0.0155, 0.12),
              (0.0155, 0.47), (0.019, 0.515), (0.04, 0.548), (0.1, 0.578), (0.2, 0.64), (0.27, 0.73), (0.3, 0.83), (0.298, 0.93), (0.28, 1.03),
              (0.256, 1.12), (0.2535, 1.1235), (0.2505, 1.12), (0.274, 1.03), (0.292, 0.93), (0.294, 0.83), (0.264, 0.735), (0.196, 0.648),
              (0.1, 0.592), (0.03, 0.573), (0, 0.571)]
glasses = [lathe('glass%d' % i, glass_prof, crystal, move(x, Y, z), seg=128) for i, (x, z) in enumerate(GP)]
food_glass = join('food_glass', glasses)
food_glass['smooth'] = 60
food_wine = lathe('food_wine', [(0, 0.576), (0.03, 0.578), (0.1, 0.597), (0.193, 0.652), (0.259, 0.738), (0.277, 0.776), (0.2795, 0.781),
                                (0.274, 0.782), (0, 0.782)], wine, move(GP[0][0], Y, GP[0][1]), seg=128)
food_wine['smooth'] = 60
# латунный подсвечник со свечой (пламя и его свет рисует страница)
CD = (-1.3, -0.75)
holder = lathe('holder', [(0, 0), (0.2, 0), (0.21, 0.015), (0.2, 0.03), (0.1, 0.06), (0.05, 0.1), (0.04, 0.26), (0.06, 0.3), (0.085, 0.32), (0.085, 0.38),
                          (0.075, 0.38), (0.075, 0.33), (0, 0.33)], brass, move(CD[0], Y, CD[1]), seg=64)
candle = lathe('candle', [(0, 0.33), (0.06, 0.33), (0.06, 0.8), (0.052, 0.815), (0, 0.81)], wax, move(CD[0], Y, CD[1]), seg=48)
wick = lathe('wick', [(0, 0.81), (0.007, 0.81), (0.006, 0.86), (0, 0.862)], blackr, move(CD[0], Y, CD[1]), seg=8)
food_candle = join('food_candle', [holder, candle, wick])
food_candle['smooth'] = 50
niche('Food', [food_table, food_cloche, food_bottle, food_glass, food_wine, food_candle], (20, 0, 0))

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

AO_RES = {'Podium': 1024, 'sport_static': 1024, 'sport_racket': 512, 'sport_ball': 256, 'clinic_chest': 1024, 'clinic_tubing': 512, 'clinic_flask': 512, 'clinic_dish': 1024, 'food_table': 1024,
          'food_cloche': 512, 'food_bottle': 512, 'food_glass': 256, 'food_wine': 128, 'food_candle': 256, 'home_static': 1024, 'home_tools': 512}
COLOR_RES = {'Podium': 2048, 'home_static': 1024}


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


cloche_ob = bpy.data.objects.get('food_cloche')
for name, (emp, objs) in NICHES.items():
    for ob in objs:
        # клош не затеняет тарелку при запекании AO: он поднимается, и под ним должна быть чистая тарелка
        cloche_ob.hide_render = ob is not cloche_ob
        finalize(ob)
cloche_ob.hide_render = False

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
