"""Ресторан для блока ниш: поворотный стол 360° в Blender Cycles (кадры для просмотрщика на странице).
Набор вращается на подиуме (свет стоит, блики бегут по серебру и стеклу), 144 угла по 2,5° для закрытого и открытого клоша
и 72 угла (через один) для промежуточного положения = 360 кадров. Фон прозрачный, тень подиума ловит shadow catcher.
Материалы и этикетка те же, что в food_cycles.py (пилот сравнения).
Честные материалы (стекло и вино с поглощением света, воск с подповерхностным рассеянием, полированное серебро),
студийные софтбоксы, свеча как источник света, глубина резкости, AgX.

Запуск из папки проекта:
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P tools/realism/food_turntable.py -- OUT still 960  # проба
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P tools/realism/food_turntable.py -- OUT turn 960 [all|rest]
  all — все 360 кадров; rest — без закрытых кадров с чётным углом (они уже есть). Кадр f_NNNN описан в OUT/jobs.txt
  строкой «NNNN положение угол»; tools/realism/pack_turntable.sh раскладывает их в media/food360/{d,m}/П_УУУ.webp
"""
import math
import os
import sys

import bpy
from mathutils import Vector

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = args[0] if args else '/tmp/real'
MODE = args[1] if len(args) > 1 else 'still'
RES = int(args[2]) if len(args) > 2 else 1080
os.makedirs(OUT, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
TOP = -1.55
A = 144  # углов поворотного стола (шаг 2,5°)
S = 3    # положений клоша


def b(x, y, z):  # координаты Three.js -> Blender
    return Vector((x, -z, y))


bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, 'media', 'niche-food.glb'))


# ---------- материалы ----------
def new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    return m, nt, bs


def setp(bs, **kw):
    names = {'color': 'Base Color', 'metal': 'Metallic', 'rough': 'Roughness', 'trans': 'Transmission Weight', 'ior': 'IOR',
             'coat': 'Coat Weight', 'coat_rough': 'Coat Roughness', 'sss': 'Subsurface Weight', 'sss_scale': 'Subsurface Scale',
             'alpha': 'Alpha', 'spec': 'Specular IOR Level'}
    for k, v in kw.items():
        if k == 'color' and isinstance(v, int):
            v = hexc(v)
        bs.inputs[names[k]].default_value = v


def hexc(h):
    def lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (lin(((h >> 16) & 255) / 255), lin(((h >> 8) & 255) / 255), lin((h & 255) / 255), 1.0)


def bump(nt, bs, scale, strength, dist=0.002):
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = scale
    nz.inputs['Detail'].default_value = 8
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    bp = nt.nodes.new('ShaderNodeBump')
    bp.inputs['Strength'].default_value = strength
    bp.inputs['Distance'].default_value = dist
    nt.links.new(nz.outputs['Fac'], bp.inputs['Height'])
    nt.links.new(bp.outputs['Normal'], bs.inputs['Normal'])


def absorb(m, nt, color, density):
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    va = nt.nodes.new('ShaderNodeVolumeAbsorption')
    va.inputs['Color'].default_value = color
    va.inputs['Density'].default_value = density
    nt.links.new(va.outputs['Volume'], out.inputs['Volume'])


def img(nt, file, non_color=False):
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = bpy.data.images.load(os.path.join(HERE, 'tex', file))
    if non_color:
        t.image.colorspace_settings.name = 'Non-Color'
    return t


def mix_rgb(nt, fac, a, bcol):
    mx = nt.nodes.new('ShaderNodeMix')
    mx.data_type = 'RGBA'
    nt.links.new(fac, mx.inputs[0])
    if isinstance(a, tuple):
        mx.inputs[6].default_value = a
    else:
        nt.links.new(a, mx.inputs[6])
    mx.inputs[7].default_value = bcol
    return mx.outputs[2]


M = {}
m, nt, bs = new_mat('silver'); setp(bs, color=0xdfe2e7, metal=1, rough=0.09); bump(nt, bs, 900, 0.04, 0.0005); M['silver'] = m
m, nt, bs = new_mat('gold'); setp(bs, color=0xd8b06a, metal=1, rough=0.22); M['gold'] = m
M['brass'] = M['gold']
m, nt, bs = new_mat('lacquer'); setp(bs, color=0x040405, rough=0.3, coat=1, coat_rough=0.02); M['lacquer'] = m
m, nt, bs = new_mat('porcelain'); setp(bs, color=0xf1efe9, rough=0.2, coat=0.8, coat_rough=0.03, sss=0.15, sss_scale=0.02); M['porcelain'] = m
m, nt, bs = new_mat('crystal'); setp(bs, color=0xffffff, rough=0.0, trans=1, ior=1.52)
if 'Dispersion' in bs.inputs:
    bs.inputs['Dispersion'].default_value = 0.035  # радужные искры на кромках хрусталя
M['crystal'] = m
m, nt, bs = new_mat('wine'); setp(bs, color=0xffffff, rough=0.0, trans=1, ior=1.34); absorb(m, nt, (0.68, 0.02, 0.05, 1), 12.0); M['wine'] = m
m, nt, bs = new_mat('bottleglass'); setp(bs, color=0xffffff, rough=0.02, trans=1, ior=1.5); absorb(m, nt, (0.08, 0.3, 0.06, 1), 14.0); M['bottleglass'] = m
m, nt, bs = new_mat('wax'); setp(bs, color=0xf3ecdf, rough=0.45, sss=1.0, sss_scale=0.06); M['wax'] = m
m, nt, bs = new_mat('blackrubber'); setp(bs, color=0x101010, rough=0.7); M['blackrubber'] = m
# этикетка: бумага + золотое тиснение по маске
m, nt, bs = new_mat('label')
col, gm = img(nt, 'label_col.png'), img(nt, 'label_gold.png', True)
nt.links.new(mix_rgb(nt, gm.outputs['Color'], col.outputs['Color'], hexc(0xd4ad62)), bs.inputs['Base Color'])
nt.links.new(gm.outputs['Color'], bs.inputs['Metallic'])
rmap = nt.nodes.new('ShaderNodeMapRange'); rmap.inputs['To Min'].default_value = 0.62; rmap.inputs['To Max'].default_value = 0.22
nt.links.new(gm.outputs['Color'], rmap.inputs['Value']); nt.links.new(rmap.outputs['Result'], bs.inputs['Roughness'])
nt.links.new(col.outputs['Alpha'], bs.inputs['Alpha'])
bump(nt, bs, 300, 0.15, 0.0008)
M['label'] = m


def assign(ob):
    for slot in ob.material_slots:
        k = slot.material.name.split('.')[0] if slot.material else ''
        if k in M:
            slot.material = M[k]


objs = {o.name.split('.')[0]: o for o in sc.objects if o.type == 'MESH'}
for o in objs.values():
    assign(o)
    for p in o.data.polygons:
        p.use_smooth = True

# развёртка этикетки: цилиндр вокруг оси бутылки, центр этикетки смотрит вперёд (как на странице)
bot = objs['food_bottle']
uvl = bot.data.uv_layers.active or bot.data.uv_layers.new()
lab_idx = [i for i, s in enumerate(bot.material_slots) if s.material == M['label']]
for p in bot.data.polygons:
    if p.material_index not in lab_idx:
        continue
    us = []
    for li in p.loop_indices:
        w = bot.matrix_world @ bot.data.vertices[bot.data.loops[li].vertex_index].co
        x, y, z = w.x, w.z, -w.y
        us.append((math.atan2(x - 0.95, z + 0.8) / (2 * math.pi) + 0.5, (y - (TOP + 0.3)) / 0.5))
    if max(u for u, _ in us) - min(u for u, _ in us) > 0.5:  # шов развёртки сзади
        us = [(u + 1 if u < 0.5 else u, v) for u, v in us]
    for li, uv in zip(p.loop_indices, us):
        uvl.data[li].uv = uv


# ---------- карточка брони под клошем ----------
def plane3(name, corners, mat, uv=((0, 0), (1, 0), (1, 1), (0, 1))):
    me = bpy.data.meshes.new(name)
    me.from_pydata([b(*c) for c in corners], [], [(0, 1, 2, 3)])
    me.uv_layers.new().data.foreach_set('uv', [c for p in uv for c in p])
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    ob.data.materials.append(mat)
    return ob


m, nt, bs = new_mat('card')
cc, cg = img(nt, 'card.png'), img(nt, 'card_gold.png', True)
nt.links.new(mix_rgb(nt, cg.outputs['Color'], cc.outputs['Color'], hexc(0xd4ad62)), bs.inputs['Base Color'])
nt.links.new(cg.outputs['Color'], bs.inputs['Metallic'])
setp(bs, rough=0.8, spec=0.3)
cardM = m
m, nt, bs = new_mat('cardback'); setp(bs, color=0x0d0d10, rough=0.5); backM = m
cx, cy, cz, W2, H, a = -0.3, TOP + 0.088, 0.3, 0.31, 0.39, 0.28
fz, bz_ = cz + H * math.sin(a) + 0.004, cz - H * math.sin(a) - 0.004  # верхи сходятся над центром
top_f = (cy + H * math.cos(a), fz - H * math.sin(a))
top_b = (cy + H * math.cos(a), bz_ + H * math.sin(a))
plane3('card_front', [(cx - W2, cy, fz), (cx + W2, cy, fz), (cx + W2, top_f[0], top_f[1]), (cx - W2, top_f[0], top_f[1])], cardM)
plane3('card_back', [(cx + W2, cy, bz_), (cx - W2, cy, bz_), (cx - W2, top_b[0], top_b[1]), (cx + W2, top_b[0], top_b[1])], backM)

# ---------- подиум: тёмный полированный камень с едва заметными прожилками ----------
bpy.ops.mesh.primitive_cylinder_add(vertices=256, radius=2.0, depth=0.272, location=b(0, TOP - 0.136, 0))
pod = bpy.context.active_object
bv = pod.modifiers.new('bv', 'BEVEL'); bv.width = 0.045; bv.segments = 10
bpy.ops.object.shade_smooth()
m, nt, bs = new_mat('stone'); setp(bs, rough=0.2, coat=0.6, coat_rough=0.06)
tc = nt.nodes.new('ShaderNodeTexCoord')
nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.55; nz.inputs['Detail'].default_value = 4; nz.inputs['Distortion'].default_value = 2.2
nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
rp = nt.nodes.new('ShaderNodeValToRGB'); el = rp.color_ramp.elements
el[0].position, el[0].color = 0.0, hexc(0x141518)
el[1].position, el[1].color = 1.0, hexc(0x17181b)
for pos, c in ((0.497, 0x151619), (0.5, 0x2f2d29), (0.503, 0x151619)):
    e = rp.color_ramp.elements.new(pos); e.color = hexc(c)
nt.links.new(nz.outputs['Fac'], rp.inputs['Fac']); nt.links.new(rp.outputs['Color'], bs.inputs['Base Color'])
pod.data.materials.append(m)
# пол-невидимка: только ловит тень (фон кадра прозрачный, страница кладёт набор на свой фон)
bpy.ops.mesh.primitive_plane_add(size=60, location=b(0, TOP - 0.272, 0))
fl = bpy.context.active_object
fl.is_shadow_catcher = True
m, nt, bs = new_mat('floor'); setp(bs, color=0x050506, rough=0.85); fl.data.materials.append(m)  # в отражениях и отскоке света пол тёмный

# ---------- свет ----------
sc.world = bpy.data.worlds.new('w')
sc.world.use_nodes = True
sc.world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.004, 0.004, 0.005, 1)


def area(name, size, pos, power, color, look=(0, TOP + 0.4, 0), sy=None):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.shape = 'RECTANGLE'
    ld.size = size
    ld.size_y = sy or size
    ld.energy = power
    ld.color = color
    ob = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(ob)
    ob.location = b(*pos)
    d = b(*look) - ob.location
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return ob


area('top', 4.0, (0.3, 6.5, 1.0), 900, (1.0, 0.97, 0.93), sy=2.5)
area('key', 2.2, (4.0, 3.5, 3.5), 600, (1.0, 0.9, 0.78))
area('rim', 1.6, (-4.5, 2.8, -4.0), 700, (0.85, 0.9, 1.0), sy=4.0)
area('fill', 5.0, (-5.0, 1.6, 5.0), 90, (0.95, 0.97, 1.0))
# узкие вертикальные стрипы: чистые полосы бликов на бутылке, бокалах и клоше
area('stripL', 0.25, (-3.2, 1.2, 2.6), 260, (1.0, 0.98, 0.95), look=(0, TOP + 0.9, 0), sy=3.2)
area('stripR', 0.25, (3.4, 1.4, -1.0), 220, (1.0, 0.95, 0.88), look=(0, TOP + 0.9, 0), sy=3.2)

# ---------- поворотный стол: всё, что на подиуме, и сам подиум ----------
turn = bpy.data.objects.new('turn', None); sc.collection.objects.link(turn)
wick = (-1.3, TOP + 0.862, -0.75)
cl = bpy.data.lights.new('candle', 'POINT'); cl.energy = 6; cl.color = (1.0, 0.55, 0.22); cl.shadow_soft_size = 0.03
clo = bpy.data.objects.new('candle', cl); sc.collection.objects.link(clo); clo.location = b(wick[0], wick[1] + 0.09, wick[2])
bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=32, ring_count=16, location=b(wick[0], wick[1] + 0.07, wick[2]))
flame = bpy.context.active_object; flame.scale = (0.022, 0.022, 0.06)
m = bpy.data.materials.new('flame'); m.use_nodes = True; nt = m.node_tree
for n in list(nt.nodes):
    if n.type != 'OUTPUT_MATERIAL':
        nt.nodes.remove(n)
em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (1.0, 0.62, 0.25, 1); em.inputs['Strength'].default_value = 40
nt.links.new(em.outputs['Emission'], next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL').inputs['Surface'])
flame.data.materials.append(m)
flame.visible_shadow = False
for o in list(sc.objects):
    if o is turn or o is fl or o.type in ('LIGHT', 'CAMERA') and o is not clo:
        continue
    if o.parent is None:
        o.parent = turn

# ---------- камера ----------
cam_d = bpy.data.cameras.new('cam'); cam_d.lens = 55
cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = 2.8
cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam); sc.camera = cam
target = Vector((0.05, TOP + 0.6, 0.0))
az, elv, d = 0.0, 0.3, 7.3
p = Vector((target.x + d * math.sin(az) * math.cos(elv), target.y + d * math.sin(elv), target.z + d * math.cos(az) * math.cos(elv)))
cam.location = b(*p)
cam.rotation_euler = (b(*target) - cam.location).to_track_quat('-Z', 'Y').to_euler()
cam_d.dof.focus_distance = (b(0, TOP + 0.4, 0) - cam.location).length
cloche = objs['food_cloche']
c0_loc, c0_rot = cloche.location.copy(), cloche.rotation_euler.copy()
STATES = (0.0, 0.5, 1.0)


WHICH = args[3] if len(args) > 3 and args[3] in ('all', 'rest') else 'all'
JOBS = ([(0, i) for i in range(A)] if WHICH == 'all' else [(0, i) for i in range(1, A, 2)]) + [(2, i) for i in range(A)] + [(1, i) for i in range(0, A, 2)]
with open(os.path.join(OUT, 'jobs.txt'), 'w') as fh:
    fh.write(''.join('%04d %d %d\n' % (n + 1, s, i) for n, (s, i) in enumerate(JOBS)))


def pose(f):
    s, i = JOBS[max(0, min(len(JOBS), f) - 1)]
    e = STATES[s]
    turn.rotation_euler = (0, 0, 2 * math.pi * i / A)
    cloche.location = c0_loc + Vector((0, 0.112 * e, 0.48 * e))
    cloche.rotation_euler = (c0_rot.x - 0.34 * e, c0_rot.y, c0_rot.z)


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
sc.cycles.samples = 128 if MODE == 'still' else 80
sc.cycles.adaptive_threshold = 0.02
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 16
sc.cycles.transmission_bounces = 16
sc.cycles.transparent_max_bounces = 16
sc.cycles.glossy_bounces = 8
sc.cycles.caustics_reflective = False
sc.cycles.caustics_refractive = False
sc.render.use_persistent_data = True
sc.render.resolution_x = sc.render.resolution_y = RES
sc.render.film_transparent = True
sc.cycles.film_transparent_glass = True
try:
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception:
    pass
sc.view_settings.exposure = 0.3
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGBA'
sc.frame_start, sc.frame_end = 1, len(JOBS)
if MODE == 'still':
    for f in (1 + [n for n, j in enumerate(JOBS) if j == (2, 16)][0],):
        sc.frame_set(f); pose(f)
        sc.render.filepath = os.path.join(OUT, 'still.png')
        bpy.ops.render.render(write_still=True)
else:
    sc.render.filepath = os.path.join(OUT, 'f_')
    bpy.ops.render.render(animation=True)
print('done', flush=True)
