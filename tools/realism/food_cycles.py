"""Пилот «реализм»: ресторан из media/niche-food.glb в Blender Cycles (пререндер) для сравнения с живой 3D на сайте.
Честные материалы (стекло и вино с поглощением света, воск с подповерхностным рассеянием, полированное серебро),
студийные софтбоксы, свеча как источник света, глубина резкости, AgX.

Запуск из папки проекта:
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P tools/realism/food_cycles.py -- OUT still   # один кадр
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P tools/realism/food_cycles.py -- OUT anim    # 144 кадра
Потом: ffmpeg -framerate 24 -i OUT/f_%04d.png -c:v libx264 -crf 24 -pix_fmt yuv420p -movflags +faststart media/real-food.mp4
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
N = 144  # 6 с при 24 к/с, бесшовный цикл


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
m, nt, bs = new_mat('crystal'); setp(bs, color=0xffffff, rough=0.0, trans=1, ior=1.52); M['crystal'] = m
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
setp(bs, rough=0.35)
cardM = m
m, nt, bs = new_mat('cardback'); setp(bs, color=0x0d0d10, rough=0.5); backM = m
cx, cy, cz, W2, H, a = -0.3, TOP + 0.088, 0.3, 0.31, 0.39, 0.28
fz, bz_ = cz + 0.06, cz - 0.06
top_f = (cy + H * math.cos(a), fz - H * math.sin(a))
top_b = (cy + H * math.cos(a), bz_ + H * math.sin(a))
plane3('card_front', [(cx - W2, cy, fz), (cx + W2, cy, fz), (cx + W2, top_f[0], top_f[1]), (cx - W2, top_f[0], top_f[1])], cardM)
plane3('card_back', [(cx + W2, cy, bz_), (cx - W2, cy, bz_), (cx - W2, top_b[0], top_b[1]), (cx + W2, top_b[0], top_b[1])], backM)

# ---------- подиум и пол ----------
bpy.ops.mesh.primitive_cylinder_add(vertices=256, radius=2.0, depth=0.272, location=b(0, TOP - 0.136, 0))
pod = bpy.context.active_object
bv = pod.modifiers.new('bv', 'BEVEL'); bv.width = 0.05; bv.segments = 8
bpy.ops.object.shade_smooth()
m, nt, bs = new_mat('podium'); setp(bs, color=0x2c2d31, rough=0.42, coat=0.25, coat_rough=0.2); bump(nt, bs, 60, 0.05, 0.001)
pod.data.materials.append(m)
bpy.ops.mesh.primitive_plane_add(size=60, location=b(0, TOP - 0.272, 0))
fl = bpy.context.active_object
m, nt, bs = new_mat('floor'); setp(bs, color=0x030304, rough=0.85)
fl.data.materials.append(m)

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
area('key', 2.2, (4.0, 3.5, 3.5), 650, (1.0, 0.9, 0.78))
area('rim', 1.6, (-4.5, 2.8, -4.0), 700, (0.85, 0.9, 1.0), sy=4.0)
area('fill', 5.0, (-5.0, 1.6, 5.0), 90, (0.95, 0.97, 1.0))
# свеча: маленький тёплый источник и светящееся пламя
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

# ---------- камера ----------
cam_d = bpy.data.cameras.new('cam'); cam_d.lens = 55
cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = 2.2
cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam); sc.camera = cam
target = Vector((0.15, TOP + 0.55, 0.0))
cloche = objs['food_cloche']
c0_loc, c0_rot = cloche.location.copy(), cloche.rotation_euler.copy()


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def pose(f):
    t = (f - 1) / N
    az = -0.2 + 0.14 * math.sin(2 * math.pi * t)
    el = 0.32 + 0.03 * math.sin(2 * math.pi * t + 1.0)
    d = 7.2
    p = Vector((target.x + d * math.sin(az) * math.cos(el), target.y + d * math.sin(el), target.z + d * math.cos(az) * math.cos(el)))
    cam.location = b(*p)
    cam.rotation_euler = (b(*target) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam_d.dof.focus_distance = (b(-0.1, TOP + 0.4, 0.1) - cam.location).length
    e = smooth((t - 0.12) / 0.25) * (1 - smooth((t - 0.72) / 0.22))
    cloche.location = c0_loc + Vector((0, 0.112 * e, 0.48 * e))
    cloche.rotation_euler = (c0_rot.x - 0.34 * e, c0_rot.y, c0_rot.z)
    cl.energy = 6 * (0.9 + 0.06 * math.sin(2 * math.pi * t * 23) + 0.04 * math.sin(2 * math.pi * t * 41 + 1.3))
    flame.scale = (0.022, 0.022, 0.06 * (0.95 + 0.05 * math.sin(2 * math.pi * t * 23)))


for f in range(1, N + 1):
    sc.frame_set(f)
    pose(f)
    for o, paths in ((cam, ('location', 'rotation_euler')), (cloche, ('location', 'rotation_euler')), (flame, ('scale',))):
        for pth in paths:
            o.keyframe_insert(pth, frame=f)
    cl.keyframe_insert('energy', frame=f)
    cam_d.dof.keyframe_insert('focus_distance', frame=f)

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
sc.cycles.samples = 160 if MODE == 'still' else 96
sc.cycles.adaptive_threshold = 0.015
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 16
sc.cycles.transmission_bounces = 16
sc.cycles.transparent_max_bounces = 16
sc.cycles.glossy_bounces = 8
sc.cycles.caustics_reflective = False
sc.cycles.caustics_refractive = False
sc.render.resolution_x = sc.render.resolution_y = RES
sc.render.film_transparent = False
try:
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception:
    pass
sc.view_settings.exposure = 0.3
sc.render.image_settings.file_format = 'PNG'
sc.frame_start, sc.frame_end = 1, N
if MODE == 'close':  # проверка этикетки: камера у бутылки
    sc.frame_set(int(N * 0.45))
    cam.animation_data_clear(); cam_d.animation_data_clear()
    cam.location = b(-0.2, TOP + 0.75, 0.5)
    cam.rotation_euler = (b(0.95, TOP + 0.6, -0.8) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam_d.dof.use_dof = False
    sc.render.filepath = os.path.join(OUT, 'close.png')
    bpy.ops.render.render(write_still=True)
elif MODE == 'still':
    sc.frame_set(int(N * 0.45))
    sc.render.filepath = os.path.join(OUT, 'still.png')
    bpy.ops.render.render(write_still=True)
else:
    sc.render.filepath = os.path.join(OUT, 'f_')
    bpy.ops.render.render(animation=True)
print('done', flush=True)
