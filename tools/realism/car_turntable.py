"""Блок сравнения, ниша «Продажа авто»: фотореалистичное купе на глянцевом подиуме в Blender Cycles (кадры для страницы).
Кузов — гладкий лофт по сечениям (суперэллипс с завалом боковин к крыше, поджатый низ, скруглённые нос и корма),
арки колёс вырезаны, панорамное тонированное остекление, линии дверей, LED-фары и световая полоса через корму, зеркала,
пороги, воздухозаборник, многоспицевые диски с тормозными дисками и суппортами, шины с профилем.
Подиум глянцевый: машина в нём отражается, по кромке тонкое световое кольцо. Свет — студия: длинный софтбокс над машиной
(классическая линия блика по кузову), боковые софтбоксы, контровой.

Кузов рендерится серебристым: страница перекрашивает его в цвет сайта по маске (режим «цвет»: тени и белые блики остаются).
Машина покачивается вокруг вида три четверти спереди: ±30°, 25 кадров по 2,5°.

Запуск из папки проекта:
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P tools/realism/car_turntable.py -- OUT still 720 [кадры]
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P tools/realism/car_turntable.py -- OUT turn 1024
  zsh tools/realism/pack_seq.sh OUT media/car360
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = args[0] if args else '/tmp/car'
MODE = args[1] if len(args) > 1 else 'still'
RES = int(args[2]) if len(args) > 2 else 720
os.makedirs(OUT, exist_ok=True)
ANG = [-30 + 2.5 * i for i in range(25)]

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
col = sc.collection


def hexc(h):
    def lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (lin(((h >> 16) & 255) / 255), lin(((h >> 8) & 255) / 255), lin((h & 255) / 255), 1.0)


# ---------- материалы ----------
class Mat:
    def __init__(self, name, **kw):
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.nt = self.m.node_tree
        self.bs = next(n for n in self.nt.nodes if n.type == 'BSDF_PRINCIPLED')
        self.tc = self.nt.nodes.new('ShaderNodeTexCoord')
        names = {'color': 'Base Color', 'metal': 'Metallic', 'rough': 'Roughness', 'coat': 'Coat Weight', 'coat_rough': 'Coat Roughness',
                 'spec': 'Specular IOR Level', 'emit': 'Emission Color', 'emit_k': 'Emission Strength'}
        for k, v in kw.items():
            self.bs.inputs[names[k]].default_value = hexc(v) if k in ('color', 'emit') else v

    def node(self, kind, **inp):
        n = self.nt.nodes.new(kind)
        for k, v in inp.items():
            if isinstance(v, bpy.types.NodeSocket):
                self.nt.links.new(v, n.inputs[k])
            else:
                n.inputs[k].default_value = v
        return n

    def math(self, op, a, b=0.0):
        n = self.nt.nodes.new('ShaderNodeMath')
        n.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, bpy.types.NodeSocket):
                self.nt.links.new(v, n.inputs[i])
            else:
                n.inputs[i].default_value = v
        return n.outputs[0]


# кузов: серебристый металлик под толстым лаком; хлопья металлика — мелкий шум в нормали базового слоя (лак гладкий);
# линии дверей и капота — тонкие тёмные канавки по координатам объекта
paint = Mat('paint', color=0x9ea2a8, metal=0.55, rough=0.32, coat=1.0, coat_rough=0.015, spec=0.5)
flake = paint.node('ShaderNodeTexNoise', Vector=paint.tc.outputs['Object'], Scale=1800.0, Detail=1.0).outputs['Fac']
fb = paint.node('ShaderNodeBump', Height=flake, Strength=0.06, Distance=0.0004)
sep = paint.node('ShaderNodeSeparateXYZ', Vector=paint.tc.outputs['Object'])
px, py, pz = sep.outputs['X'], sep.outputs['Y'], sep.outputs['Z']
side = paint.math('GREATER_THAN', paint.math('ABSOLUTE', py), 0.55)


def groove(c, w=0.004):
    return paint.math('LESS_THAN', paint.math('ABSOLUTE', paint.math('SUBTRACT', px, c)), w)


gaps = paint.math('MULTIPLY', paint.math('MAXIMUM', groove(0.98), groove(-0.62)), side)
gaps = paint.math('MULTIPLY', gaps, paint.math('LESS_THAN', pz, 0.86))
gaps = paint.math('MULTIPLY', gaps, paint.math('GREATER_THAN', pz, 0.2))
hoodl = paint.math('MULTIPLY', paint.math('LESS_THAN', paint.math('ABSOLUTE', paint.math('SUBTRACT', paint.math('ABSOLUTE', py), 0.62)), 0.004),
                   paint.math('GREATER_THAN', px, 1.25))
gaps = paint.math('MAXIMUM', gaps, hoodl)
gb = paint.node('ShaderNodeBump', Height=gaps, Strength=0.6, Distance=0.002, Normal=fb.outputs['Normal'])
paint.nt.links.new(gb.outputs['Normal'], paint.bs.inputs['Normal'])
mixc = paint.node('ShaderNodeMix', Factor=gaps)
mixc.data_type = 'RGBA'
mixc.inputs[6].default_value = hexc(0x9ea2a8)
mixc.inputs[7].default_value = (0.01, 0.01, 0.01, 1)
paint.nt.links.new(mixc.outputs[2], paint.bs.inputs['Base Color'])

glass = Mat('glass', color=0x0c0f14, rough=0.02, spec=0.9, coat=1.0, coat_rough=0.0)
trim = Mat('trim', color=0x0a0a0c, rough=0.18, coat=0.6, coat_rough=0.05)
satin = Mat('satin', color=0x08080a, rough=0.6, spec=0.3)
well = Mat('well', color=0x050505, rough=0.9)
tire = Mat('tire', color=0x0e0e10, rough=0.82, spec=0.3)
tn = tire.node('ShaderNodeTexNoise', Vector=tire.tc.outputs['Object'], Scale=400.0)
tb = tire.node('ShaderNodeBump', Height=tn.outputs['Fac'], Strength=0.15, Distance=0.001)
tire.nt.links.new(tb.outputs['Normal'], tire.bs.inputs['Normal'])
rim = Mat('rim', color=0x2a2c30, metal=1.0, rough=0.22, coat=0.5, coat_rough=0.08)
rimlip = Mat('rimlip', color=0xd6d9de, metal=1.0, rough=0.12)
disc = Mat('disc', color=0x77797e, metal=1.0, rough=0.38)
caliper = Mat('caliper', color=0x1c1d20, rough=0.3, coat=0.8)
head = Mat('head', color=0xffffff, emit=0xf2f6ff, emit_k=9.0)
lampglass = Mat('lampglass', color=0x0b0c10, rough=0.05, spec=0.8, coat=1.0)
tail = Mat('tail', color=0x400000, emit=0xff1a1a, emit_k=7.0)
pod = Mat('podium', color=0x030304, rough=0.6, spec=0.25, coat=0.12, coat_rough=0.35)
ringm = Mat('ring', color=0xffffff, emit=0xffffff, emit_k=1.2)


def obj(name, me, m, smooth=True):
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    me.materials.append(m.m)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    return o


def bevel(o, w, seg=3, angle=35):
    b = o.modifiers.new('bevel', 'BEVEL')
    b.width, b.segments, b.limit_method, b.angle_limit = w, seg, 'ANGLE', math.radians(angle)
    b.harden_normals = True


def apply_all(o):
    for x in bpy.context.selected_objects:
        x.select_set(False)
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    for md in list(o.modifiers):
        bpy.ops.object.modifier_apply(modifier=md.name)


def cr(pts, x):
    """Сплайн Катмулла–Рома по точкам [(x, y), …] с возрастающим x."""
    for i in range(len(pts) - 1):
        if pts[i][0] <= x <= pts[i + 1][0]:
            break
    p0 = pts[max(0, i - 1)][1]
    p1, p2 = pts[i][1], pts[i + 1][1]
    p3 = pts[min(len(pts) - 1, i + 2)][1]
    t = (x - pts[i][0]) / (pts[i + 1][0] - pts[i][0])
    return 0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)


def loft(name, secs, m):
    """Поверхность по сечениям одинаковой длины, торцы закрыты веером."""
    bm = bmesh.new()
    rings = [[bm.verts.new(p) for p in s] for s in secs]
    M = len(secs[0])
    for a, b in zip(rings, rings[1:]):
        for i in range(M):
            j = (i + 1) % M
            bm.faces.new((a[i], a[j], b[j], b[i]))
    for ring in (rings[0], rings[-1]):
        c = bm.verts.new(sum((v.co for v in ring), Vector()) / M)
        for i in range(M):
            bm.faces.new((ring[i], ring[(i + 1) % M], c))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return obj(name, me, m)


def lathe(name, prof, m, seg=96, axis='Y'):
    """Тело вращения: prof = [(радиус, смещение по оси), …]; ось Y (колёса) или Z."""
    bm = bmesh.new()
    rings = []
    for r, h in prof:
        if r < 1e-6:
            rings.append(bm.verts.new((0, h, 0) if axis == 'Y' else (0, 0, h)))
            continue
        ring = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            ring.append(bm.verts.new((r * math.cos(a), h, r * math.sin(a)) if axis == 'Y' else (r * math.cos(a), r * math.sin(a), h)))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            if isinstance(a, list) and isinstance(b, list):
                bm.faces.new((a[i], a[j], b[j], b[i]))
            elif isinstance(a, list):
                bm.faces.new((a[i], a[j], b))
            else:
                bm.faces.new((a, b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return obj(name, me, m)


def box(name, size, loc, m, rot=(0, 0, 0), bev=0.01):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = obj(name, me, m, smooth=False)
    o.location = loc
    o.rotation_euler = rot
    if bev:
        bevel(o, bev, 3, 30)
    return o


# ---------- кузов ----------
L = 2.32
Z1 = [(-L, 0.70), (-2.15, 0.82), (-1.75, 0.875), (-1.2, 0.885), (0.0, 0.875), (1.1, 0.87), (1.6, 0.815), (2.05, 0.68), (L, 0.555)]
Z0 = [(-L, 0.40), (-2.2, 0.27), (-1.95, 0.19), (-1.5, 0.165), (1.6, 0.165), (2.0, 0.19), (2.22, 0.26), (L, 0.36)]
W = [(-L, 0.70), (-2.15, 0.88), (-1.8, 0.965), (-1.35, 0.985), (-0.3, 0.965), (0.9, 0.955), (1.5, 0.965), (1.95, 0.93), (2.2, 0.84), (L, 0.68)]
NS, MS = 90, 72
secs = []
for k in range(NS + 1):
    x = L * math.sin(math.pi * (k / NS - 0.5))
    z0, z1, w = cr(Z0, x), cr(Z1, x), cr(W, x)
    e = max(0.0, (abs(x) - 2.12) / (L - 2.12))
    ep = max(0.0, (abs(x) - 1.9) / (L - 1.9))  # нос и корма скруглены в плане
    w *= (1 - ep * ep) ** 0.32 if ep > 0 else 1
    h = (z1 - z0) / 2 * ((1 - e ** 2) ** 0.45 if e > 0 else 1)
    zc = (z0 + z1) / 2 + ((z1 - z0) / 2 - h) * (0.25 if x > 0 else 0.1)
    s = []
    for i in range(MS):
        t = 2 * math.pi * i / MS
        c, sn = math.cos(t), math.sin(t)
        y = w * math.copysign(abs(c) ** (2 / 5.5), c)
        z = h * math.copysign(abs(sn) ** (2 / 4.0), sn)
        y *= 1 - 0.10 * max(0.0, sn) ** 2 - 0.07 * max(0.0, -sn) ** 3  # завал боковин к верху, поджатый низ
        s.append(Vector((x, y, zc + z)))
    secs.append(s)
body = loft('body', secs, paint)
sub = body.modifiers.new('sub', 'SUBSURF')
sub.levels = sub.render_levels = 1
apply_all(body)
# арки колёс: вырез цилиндром, стенки ниши тёмные
WX, WZ, WR = (1.43, -1.39), 0.372, 0.372
for i, (xw, sd) in enumerate((x, sd) for x in WX for sd in (-1, 1)):
    # только боковины (|y| > 0.5): капот и багажник между арками не прорезаются
    y0, y1 = (0.5, 1.3) if sd > 0 else (-1.3, -0.5)
    cut = lathe(f'arch{i}', [(0, y0), (WR + 0.055, y0), (WR + 0.055, y1), (0, y1)], well, 96)
    cut.location = (xw, 0, WZ)
    bo = body.modifiers.new(f'arch{i}', 'BOOLEAN')
    bo.operation, bo.object, bo.solver = 'DIFFERENCE', cut, 'EXACT'
    bo.material_mode = 'TRANSFER'
    apply_all(body)
    bpy.data.objects.remove(cut, do_unlink=True)
for p in body.data.polygons:
    p.use_smooth = True

# ---------- остекление: фастбэк, панорамная крыша ----------
ROOF = [(-1.62, 0.0), (-1.25, 0.15), (-0.7, 0.31), (-0.2, 0.36), (0.3, 0.335), (0.75, 0.18), (1.08, 0.0)]
gsecs = []
NG, MG = 60, 56
for k in range(NG + 1):
    x = -1.62 + (1.08 + 1.62) * k / NG
    zb = cr(Z1, x) - 0.07
    hg = max(0.004, cr(ROOF, x))
    wg = cr(W, x) * 0.68
    s = []
    for i in range(MG):
        t = 2 * math.pi * i / MG
        c, sn = math.cos(t), math.sin(t)
        y = wg * math.copysign(abs(c) ** (2 / 3.6), c) * (1 - 0.48 * max(0.0, sn) ** 1.3)
        z = zb + hg * (math.copysign(abs(sn) ** (2 / 2.6), sn) + 1) / 2
        s.append(Vector((x, y, z)))
    gsecs.append(s)
gh = loft('glass', gsecs, glass)
sub = gh.modifiers.new('sub', 'SUBSURF')
sub.levels = sub.render_levels = 1

# ---------- пороги, зеркала ----------
for sd in (-1, 1):
    box(f'skirt{sd}', (2.0, 0.05, 0.06), (0.02, sd * 0.905, 0.19), trim, bev=0.022)
    box(f'mirror{sd}', (0.17, 0.1, 0.08), (0.86, sd * 0.84, 0.93), trim, rot=(0, 0, sd * 0.22), bev=0.035)
    box(f'mirarm{sd}', (0.05, 0.12, 0.022), (0.9, sd * 0.75, 0.9), trim, bev=0.008)


# ---------- фары, решётка, задняя полоса: ленты, натянутые на кузов (повторяют его изгиб) ----------
def ribbon(name, w, h, loc, m, slant=0.0, nx=1, off=0.003, nu=24, nv=4):
    """Лента w×h в плоскости YZ перед кузовом, спроецированная на кузов вдоль X (nx — сторона: 1 нос, -1 корма)."""
    bm = bmesh.new()
    vs = [[bm.verts.new((0, (u / nu - 0.5) * w, (v / nv - 0.5) * h + slant * (u / nu - 0.5) * w)) for u in range(nu + 1)] for v in range(nv + 1)]
    for v in range(nv):
        for u in range(nu):
            bm.faces.new((vs[v][u], vs[v][u + 1], vs[v + 1][u + 1], vs[v + 1][u]))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = obj(name, me, m)
    o.location = (loc[0] + nx * 0.6, loc[1], loc[2])
    sw = o.modifiers.new('wrap', 'SHRINKWRAP')
    sw.target, sw.wrap_method, sw.offset = body, 'PROJECT', off
    sw.use_project_x, sw.use_negative_direction, sw.use_positive_direction = True, True, True
    apply_all(o)
    return o


for sd in (-1, 1):
    ribbon(f'lamp{sd}', 0.42, 0.075, (2.3, sd * 0.6, 0.6), lampglass, slant=sd * 0.12, off=0.002)
    ribbon(f'led{sd}', 0.38, 0.018, (2.3, sd * 0.6, 0.625), head, slant=sd * 0.12, off=0.004)
    ribbon(f'duct{sd}', 0.2, 0.15, (2.3, sd * 0.7, 0.33), satin, off=0.002, nu=10)
ribbon('grille', 0.9, 0.12, (2.3, 0, 0.31), satin, off=0.002, nu=30)
ribbon('tailglass', 1.62, 0.07, (-2.3, 0, 0.76), lampglass, nx=-1, off=0.002, nu=48)
ribbon('tailbar', 1.56, 0.022, (-2.3, 0, 0.765), tail, nx=-1, off=0.004, nu=48)
ribbon('diffuser', 1.1, 0.12, (-2.3, 0, 0.3), satin, nx=-1, off=0.002, nu=30)

# ---------- колёса ----------
TR, TW = 0.372, 0.28
wheels = []
for xw in WX:
    for sd in (-1, 1):
        g = bpy.data.objects.new(f'wheel{xw}{sd}', None)
        col.objects.link(g)
        g.location = (xw, sd * 0.8, WZ)
        parts = []
        prof = [(0.275, -TW / 2), (0.315, -TW / 2 - 0.004), (0.352, -TW / 2 + 0.01), (TR, -TW / 2 + 0.05), (TR + 0.002, 0), (TR, TW / 2 - 0.05),
                (0.352, TW / 2 - 0.01), (0.315, TW / 2 + 0.004), (0.275, TW / 2)]
        parts.append(lathe('tire', prof, tire, 96))
        parts.append(lathe('barrel', [(0.27, -TW / 2 + 0.01), (0.28, -TW / 2 + 0.01), (0.28, TW / 2 - 0.005), (0.27, TW / 2 - 0.005)], rim, 96))
        parts.append(lathe('lip', [(0.268, TW / 2 - 0.006), (0.286, TW / 2 - 0.004), (0.286, TW / 2 + 0.006), (0.268, TW / 2 + 0.008)], rimlip, 96))
        parts.append(lathe('disc', [(0, 0.0), (0.22, 0.0), (0.22, 0.03), (0, 0.03)], disc, 64))
        cal = box('caliper', (0.09, 0.06, 0.12), (0.15, 0.045, 0.1), caliper, rot=(0, -0.6, 0), bev=0.015)
        parts.append(cal)
        parts.append(lathe('hub', [(0, TW / 2 + 0.01), (0.07, TW / 2 + 0.0), (0.075, TW / 2 - 0.03), (0, TW / 2 - 0.03)], rim, 48))
        for k in range(10):  # десять спиц парами, сужаются к ободу
            a = k * math.pi / 5 + (0.09 if k % 2 else -0.09)
            sp = box('spoke', (0.205, 0.035, 0.034), (0, 0, 0), rim, bev=0.008)
            for v in sp.data.vertices:
                t = (v.co.x + 0.1025) / 0.205
                v.co.z *= 1.25 - 0.55 * t
                v.co.y += (0.02 * (1 - t))
            r0 = 0.175
            sp.location = (r0 * math.cos(a), TW / 2 - 0.02, r0 * math.sin(a))
            sp.rotation_euler = (0, -a, 0)
            parts.append(sp)
        for k in range(5):
            a = k * 2 * math.pi / 5
            parts.append(lathe('lug', [(0, TW / 2 + 0.012), (0.012, TW / 2 + 0.012), (0.012, TW / 2 - 0.01), (0, TW / 2 - 0.01)], rimlip, 6))
            parts[-1].location = (0.045 * math.cos(a), 0, 0.045 * math.sin(a))
        for p in parts:
            p.parent = g
        if sd < 0:
            g.scale = (1, -1, 1)
        wheels.append(g)

# ---------- подиум и световое кольцо ----------
PR = 2.6
podium = lathe('podium', [(0, -0.12), (PR - 0.04, -0.12), (PR, -0.1), (PR, -0.02), (PR - 0.02, 0), (0, 0)], pod, 160, axis='Z')
ring = lathe('ring', [(PR + 0.003, -0.066), (PR + 0.007, -0.063), (PR + 0.007, -0.057), (PR + 0.003, -0.054)], ringm, 160, axis='Z')
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, -0.12))
flo = bpy.context.active_object
flo.is_shadow_catcher = True

# ---------- свет ----------
sc.world = bpy.data.worlds.new('w')
sc.world.use_nodes = True
sc.world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.004, 0.004, 0.005, 1)
TARGET = Vector((0, 0, 0.45))


def area(name, size, pos, power, color, sy=None, look=TARGET):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.shape = 'RECTANGLE'
    ld.size, ld.size_y = size, sy or size
    ld.energy, ld.color = power, color
    ob = bpy.data.objects.new(name, ld)
    col.objects.link(ob)
    ob.location = Vector(pos)
    ob.rotation_euler = (look - ob.location).to_track_quat('-Z', 'Y').to_euler()
    return ob


area('top', 1.2, (0, 0, 6.0), 2600, (1.0, 0.99, 0.97), sy=6.5)
area('sideL', 3.0, (0.5, 6.0, 2.2), 900, (0.95, 0.97, 1.0), sy=2.0)
area('sideR', 3.0, (0.5, -6.0, 2.2), 700, (1.0, 0.97, 0.94), sy=2.0)
area('rim', 2.0, (-6.5, 1.0, 2.8), 1400, (0.9, 0.95, 1.0), sy=4.0)
area('front', 4.0, (7.0, -2.5, 1.6), 350, (1.0, 0.98, 0.95))

# ---------- поворот: машина и подиум вместе ----------
turn = bpy.data.objects.new('turn', None)
col.objects.link(turn)
for o in list(sc.objects):
    if o is turn or o is flo or o.type in ('LIGHT', 'CAMERA') or o.parent is not None:
        continue
    o.parent = turn

# ---------- камера: три четверти спереди, чуть сверху ----------
cd = bpy.data.cameras.new('cam')
cd.lens = 50
cd.dof.use_dof = True
cd.dof.aperture_fstop = 8.0
cam = bpy.data.objects.new('cam', cd)
col.objects.link(cam)
sc.camera = cam
az, el, d = math.radians(-48), math.radians(13), 8.2
cam.location = TARGET + Vector((d * math.cos(el) * math.cos(az), d * math.cos(el) * math.sin(az), d * math.sin(el)))
cam.rotation_euler = (TARGET - cam.location).to_track_quat('-Z', 'Y').to_euler()
cd.dof.focus_distance = (TARGET - cam.location).length

with open(os.path.join(OUT, 'jobs.txt'), 'w') as fh:
    fh.write(''.join('%04d %.1f\n' % (n + 1, a) for n, a in enumerate(ANG)))


def pose(f):
    turn.rotation_euler = (0, 0, math.radians(ANG[max(0, min(len(ANG), f) - 1)]))


bpy.app.handlers.frame_change_pre.append(lambda scn, *_: pose(scn.frame_current))

# ---------- рендер ----------
sc.render.engine = 'CYCLES'
pr = bpy.context.preferences.addons['cycles'].preferences
try:
    pr.compute_device_type = 'METAL'
    pr.get_devices()
    for dv in pr.devices:
        dv.use = True
    sc.cycles.device = 'GPU'
except Exception as ex:
    print('GPU недоступен, CPU:', ex)
sc.cycles.samples = 256
sc.cycles.adaptive_threshold = 0.015
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 12
sc.cycles.glossy_bounces = 8
sc.cycles.caustics_reflective = False
sc.cycles.caustics_refractive = False
sc.render.use_persistent_data = True
sc.render.resolution_x = sc.render.resolution_y = RES
sc.render.film_transparent = True
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Medium High Contrast'
sc.view_settings.exposure = -1.6
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGBA'
sc.frame_start, sc.frame_end = 1, len(ANG)

frames = [int(f) for f in args[3].split(',')] if len(args) > 3 else [(len(ANG) + 1) // 2]
if MODE == 'still':
    for f in frames:
        sc.frame_set(f)
        pose(f)
        sc.render.filepath = os.path.join(OUT, 'still_%04d.png' % f)
        bpy.ops.render.render(write_still=True)
else:
    sc.render.filepath = os.path.join(OUT, 'f_')
    bpy.ops.render.render(animation=True)

# ---------- маски кузова (Workbench): кузов чёрный, остальное и фон белые ----------
sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading
sh.light, sh.color_type, sh.background_type = 'FLAT', 'OBJECT', 'WORLD'
sc.display.render_aa = '32'
sc.render.film_transparent = False
sc.world.color = (1, 1, 1)
sc.view_settings.view_transform = 'Standard'
sc.view_settings.look = 'None'
sc.view_settings.exposure = 0
sc.render.image_settings.color_mode = 'BW'
flo.hide_render = True
for o in sc.objects:
    if o.type == 'MESH':
        o.color = (0, 0, 0, 1) if o.name == 'body' else (1, 1, 1, 1)
if MODE == 'still':
    for f in frames:
        sc.frame_set(f)
        pose(f)
        sc.render.filepath = os.path.join(OUT, 'mask_%04d.png' % f)
        bpy.ops.render.render(write_still=True)
else:
    sc.render.filepath = os.path.join(OUT, 'k_')
    bpy.ops.render.render(animation=True)
print('done', flush=True)
