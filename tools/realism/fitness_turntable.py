"""Блок сравнения, ниша «Спорт»: фотореалистичный фитнес-набор в Blender Cycles (кадры для просмотрщика на странице).
Геометрию строит tools/blender/fitness.py (гиря 16 KG, гантель-гексагон, олимпийский блин 20 KG), подиум не нужен:
тени ловит shadow catcher, фон прозрачный, набор стоит прямо на фоне сайта.
Честные материалы: порошковая краска гири с фактурой «апельсиновой корки», шлифованная сталь ручки, литые цифры под краской,
пористая резина голов гантели, хром с ромбовидной насечкой рукояти, резина блина, точёная стальная втулка с болтами.
Набор покачивается ±24° (25 кадров по 2°), свет и камера стоят — блики бегут по металлу.

Блин рендерится светло-серым: страница перекрашивает его в цвет сайта по маске (кадры kNN, Workbench: блин чёрный, остальное белое).

Запуск из папки проекта:
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P tools/realism/fitness_turntable.py -- OUT still 720 [кадры]
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P tools/realism/fitness_turntable.py -- OUT turn 1024
  zsh tools/realism/pack_fitness.sh OUT   # -> media/fit360/{d,m}/NN.webp и kNN.webp
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = args[0] if args else '/tmp/fitr'
MODE = args[1] if len(args) > 1 else 'still'
RES = int(args[2]) if len(args) > 2 else 720
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
ANG = list(range(-24, 25, 2))  # углы покачивания, градусы

src = os.path.join(ROOT, 'tools', 'blender', 'fitness.py')
exec(compile(open(src, encoding='utf-8').read(), src, 'exec'), {'__name__': 'fitness', '__file__': src})
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
for n in ('podium', 'podium_glow'):
    bpy.data.objects.remove(bpy.data.objects[n], do_unlink=True)


# ---------- материалы ----------
def hexc(h):
    def lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (lin(((h >> 16) & 255) / 255), lin(((h >> 8) & 255) / 255), lin((h & 255) / 255), 1.0)


class Mat:
    def __init__(self, name, **kw):
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.nt = self.m.node_tree
        self.bs = next(n for n in self.nt.nodes if n.type == 'BSDF_PRINCIPLED')
        self.tc = self.nt.nodes.new('ShaderNodeTexCoord')
        names = {'color': 'Base Color', 'metal': 'Metallic', 'rough': 'Roughness', 'coat': 'Coat Weight', 'coat_rough': 'Coat Roughness',
                 'spec': 'Specular IOR Level', 'sheen': 'Sheen Weight', 'sheen_rough': 'Sheen Roughness'}
        for k, v in kw.items():
            self.bs.inputs[names[k]].default_value = hexc(v) if k == 'color' else v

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

    def noise(self, scale, detail=2.0, vec=None):
        return self.node('ShaderNodeTexNoise', Vector=vec or self.tc.outputs['Object'], Scale=scale, Detail=detail).outputs['Fac']

    def rough(self, fac, lo, hi):
        m = self.node('ShaderNodeMapRange', Value=fac, **{'To Min': lo, 'To Max': hi})
        self.nt.links.new(m.outputs[0], self.bs.inputs['Roughness'])

    def bump(self, height, strength, dist=0.002, normal=None):
        b = self.node('ShaderNodeBump', Height=height, Strength=strength, Distance=dist)
        if normal is not None:
            self.nt.links.new(normal, b.inputs['Normal'])
        self.nt.links.new(b.outputs['Normal'], self.bs.inputs['Normal'])
        self.nt.links.new(b.outputs['Normal'], self.bs.inputs['Coat Normal'])
        return b.outputs['Normal']


# гиря: чёрная порошковая краска, мелкая «апельсиновая корка», шире пятна глянца
iron = Mat('iron', color=0x111214, rough=0.42, coat=0.35, coat_rough=0.28, spec=0.6)
iron.rough(iron.noise(5, 3), 0.34, 0.55)
iron.bump(iron.noise(220, 2), 0.09, 0.0015)
# ручка: шлифованная сталь, продольные риски
steel = Mat('handle', color=0xb9bdc4, metal=1.0, rough=0.2)
sv = steel.node('ShaderNodeMapping', Vector=steel.tc.outputs['Object'], Scale=(1.0, 40.0, 40.0)).outputs[0]
steel.rough(steel.noise(30, 4, sv), 0.14, 0.32)
# литые цифры под белой краской, края чуть стёрты
paint = Mat('paint', color=0xe8e8e6, rough=0.5, coat=0.2, coat_rough=0.4)
paint.bump(paint.noise(160, 2), 0.05, 0.001)
# резина голов гантели: матовая, поры, лёгкий пыльный налёт
rubber = Mat('rubber', color=0x0d0d0f, rough=0.58, spec=0.45, sheen=0.12, sheen_rough=0.4)
rubber.rough(rubber.noise(8, 2), 0.5, 0.68)
pores = rubber.node('ShaderNodeTexVoronoi', Vector=rubber.tc.outputs['Object'], Scale=320.0).outputs['Distance']
rubber.bump(pores, 0.12, 0.0012)
# хром торцов и шайб: почти зеркало, лёгкие отпечатки
chrome = Mat('chrome', color=0xf1f2f4, metal=1.0, rough=0.05)
chrome.rough(chrome.noise(3, 2), 0.03, 0.11)
# рукоять: хром с ромбовидной насечкой в средней зоне
knurl = Mat('knurl', color=0xe4e6ea, metal=1.0, rough=0.12)
sep = knurl.node('ShaderNodeSeparateXYZ', Vector=knurl.tc.outputs['Object'])
x, y, z = sep.outputs['X'], sep.outputs['Y'], sep.outputs['Z']
ang = knurl.math('ARCTAN2', z, y)
u, v = knurl.math('MULTIPLY', ang, 30.0), knurl.math('MULTIPLY', x, 190.0)
s1, s2 = knurl.math('SINE', knurl.math('ADD', u, v)), knurl.math('SINE', knurl.math('SUBTRACT', u, v))
dia = knurl.math('MINIMUM', s1, s2)
zone = knurl.math('LESS_THAN', knurl.math('ABSOLUTE', x), 0.215)
knurl.bump(knurl.math('MULTIPLY', dia, zone), 0.55, 0.0025)
knurl.rough(zone, 0.08, 0.24)
# блин: светло-серая резина (страница умножает на цвет сайта по маске), поры и лёгкая неровность литья
plate = Mat('plate', color=0xb4b4b6, rough=0.68, spec=0.35, sheen=0.25, sheen_rough=0.5)
plate.rough(plate.noise(6, 2), 0.6, 0.78)
ppores = plate.node('ShaderNodeTexVoronoi', Vector=plate.tc.outputs['Object'], Scale=260.0).outputs['Distance']
plate.bump(ppores, 0.08, 0.001)
# втулка и болты: точёная сталь с кольцевыми рисками
hubm = Mat('hub', color=0xc9ccd2, metal=1.0, rough=0.24)
rings = hubm.node('ShaderNodeTexWave', Vector=hubm.tc.outputs['Object'], Scale=60.0)
rings.wave_type = 'RINGS'
rings.rings_direction = 'Y'
hubm.bump(rings.outputs['Fac'], 0.06, 0.001)
# надпись на блине: матовая белая печать
printm = Mat('print', color=0xf2f2f0, rough=0.6)

ASSIGN = (('kb_body', iron), ('kb_handle', steel), ('kb_num', paint), ('kb_kg', paint), ('db_head', rubber), ('db_cap', chrome),
          ('db_collar', chrome), ('db_grip', knurl), ('plate_rubber', plate), ('plate_hub', hubm), ('plate_bolt', hubm), ('plate_txt', printm))
for o in sc.objects:
    if o.type != 'MESH':
        continue
    m = next((mm for pre, mm in ASSIGN if o.name.startswith(pre)), None)
    if m:
        o.data.materials.clear()
        o.data.materials.append(m.m)

# ---------- пол: ловит только тени ----------
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0))
flo = bpy.context.active_object
flo.is_shadow_catcher = True

# ---------- свет: тёмная студия, верхний софтбокс, ключ, две контровые полосы обрисовывают чёрную гирю ----------
sc.world = bpy.data.worlds.new('w')
sc.world.use_nodes = True
sc.world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.006, 0.006, 0.008, 1)
TARGET = Vector((0.12, 0.0, 0.5))


def area(name, size, pos, power, color, sy=None, look=TARGET):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.shape = 'RECTANGLE'
    ld.size, ld.size_y = size, sy or size
    ld.energy, ld.color = power, color
    ob = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(ob)
    ob.location = Vector(pos)
    ob.rotation_euler = (look - ob.location).to_track_quat('-Z', 'Y').to_euler()
    return ob


area('top', 3.0, (0.2, -0.4, 4.2), 300, (1.0, 0.98, 0.95), sy=2.0)
area('key', 0.9, (-2.6, -2.4, 2.6), 420, (1.0, 0.95, 0.9))
area('rimL', 0.35, (-2.6, 2.3, 1.3), 1200, (0.9, 0.95, 1.0), sy=3.0)
area('rimR', 0.35, (2.9, 1.9, 1.5), 1100, (1.0, 0.96, 0.9), sy=3.0)
area('fill', 4.0, (0.6, -5.0, 0.9), 70, (0.95, 0.97, 1.0))
# узкая полоса спереди-сверху: чистый длинный блик на хроме и на ручке гири
area('strip', 0.18, (1.4, -2.6, 2.2), 280, (1.0, 1.0, 1.0), sy=2.4)

# ---------- покачивание: всё, кроме пола, света и камеры, вокруг центра набора ----------
turn = bpy.data.objects.new('turn', None)
sc.collection.objects.link(turn)
turn.location = (0.12, -0.05, 0)
for o in list(sc.objects):
    if o is turn or o is flo or o.type in ('LIGHT', 'CAMERA') or o.parent is not None:
        continue
    mw = o.matrix_world.copy()
    o.parent = turn
    o.matrix_parent_inverse = turn.matrix_world.inverted()
    o.matrix_world = mw

# ---------- камера: предметная съёмка чуть сверху ----------
cd = bpy.data.cameras.new('cam')
cd.lens = 60
cd.dof.use_dof = True
cd.dof.aperture_fstop = 5.6
cam = bpy.data.objects.new('cam', cd)
sc.collection.objects.link(cam)
sc.camera = cam
el, d = math.radians(17), 4.75
cam.location = TARGET + Vector((0, -d * math.cos(el), d * math.sin(el)))
cam.rotation_euler = (TARGET - cam.location).to_track_quat('-Z', 'Y').to_euler()
cd.dof.focus_distance = (Vector((-0.2, 0.0, 0.5)) - cam.location).length

with open(os.path.join(OUT, 'jobs.txt'), 'w') as fh:
    fh.write(''.join('%04d %d\n' % (n + 1, a) for n, a in enumerate(ANG)))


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
try:
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception:
    pass
sc.view_settings.exposure = -2.0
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

# ---------- маски блина (Workbench): блин чёрный, всё остальное и фон белые ----------
sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading
sh.light = 'FLAT'
sh.color_type = 'OBJECT'
sc.display.render_aa = '32'
sc.render.film_transparent = False
sc.world.color = (1, 1, 1)
sh.background_type = 'WORLD'
sc.view_settings.view_transform = 'Standard'
sc.view_settings.look = 'None'
sc.view_settings.exposure = 0
sc.render.image_settings.color_mode = 'BW'
flo.hide_render = True
for o in sc.objects:
    if o.type == 'MESH':
        o.color = (0, 0, 0, 1) if o.name.startswith('plate_rubber') else (1, 1, 1, 1)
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
