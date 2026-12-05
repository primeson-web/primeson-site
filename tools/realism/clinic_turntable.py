"""Клиника для блока ниш: поворотный стол 360° в Blender Cycles (кадры для просмотрщика на странице, как у ресторана).
Набор (стетоскоп, янтарный флакон с пипеткой, фарфоровая пиала с капсулами) вращается на подиуме, свет стоит, блики бегут
по хрому и стеклу. 144 угла по 2,5°, одно положение. Фон прозрачный, тень подиума ловит shadow catcher.
Камера, подиум и свет те же, что у ресторана (food_turntable.py), поэтому две пререндеренные ниши смотрятся одной съёмкой.
Честные материалы: хром с токарными кольцами на головке, толстое янтарное стекло с поглощением света (флакон полный),
матовая резина, глазурованный фарфор, капсулы под лаком, бумажная этикетка (tex/clinic_label.png, тот же рисунок, что на сайте).

Запуск из папки проекта:
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P tools/realism/clinic_turntable.py -- OUT still 960  # проба
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P tools/realism/clinic_turntable.py -- OUT turn 960
  Кадр f_NNNN описан в OUT/jobs.txt строкой «NNNN 0 угол»; OUT=media/clinic360 zsh tools/realism/pack_turntable.sh OUT
  раскладывает их в media/clinic360/{d,m}/0_УУУ.webp
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = args[0] if args else '/tmp/clinic'
MODE = args[1] if len(args) > 1 else 'still'
RES = int(args[2]) if len(args) > 2 else 1080
os.makedirs(OUT, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
TOP = -1.55
A = 144  # углов поворотного стола (шаг 2,5°)
K = 1.15  # масштаб набора, как на странице


def b(x, y, z):  # координаты Three.js -> Blender
    return Vector((x, -z, y))


bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, 'media', 'niche-clinic.glb'))


# ---------- материалы ----------
def new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    return m, nt, bs


def hexc(h):
    def lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (lin(((h >> 16) & 255) / 255), lin(((h >> 8) & 255) / 255), lin((h & 255) / 255), 1.0)


def setp(bs, **kw):
    names = {'color': 'Base Color', 'metal': 'Metallic', 'rough': 'Roughness', 'trans': 'Transmission Weight', 'ior': 'IOR',
             'coat': 'Coat Weight', 'coat_rough': 'Coat Roughness', 'sss': 'Subsurface Weight', 'sss_scale': 'Subsurface Scale',
             'spec': 'Specular IOR Level', 'aniso': 'Anisotropic', 'sheen': 'Sheen Weight'}
    for k, v in kw.items():
        if k == 'color' and isinstance(v, int):
            v = hexc(v)
        bs.inputs[names[k]].default_value = v


def bump(nt, bs, scale, strength, dist=0.002, detail=8):
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = scale
    nz.inputs['Detail'].default_value = detail
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    bp = nt.nodes.new('ShaderNodeBump')
    bp.inputs['Strength'].default_value = strength
    bp.inputs['Distance'].default_value = dist
    nt.links.new(nz.outputs['Fac'], bp.inputs['Height'])
    nt.links.new(bp.outputs['Normal'], bs.inputs['Normal'])
    return bp


def absorb(nt, color, density):
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    va = nt.nodes.new('ShaderNodeVolumeAbsorption')
    va.inputs['Color'].default_value = color
    va.inputs['Density'].default_value = density
    nt.links.new(va.outputs['Volume'], out.inputs['Volume'])


M = {}
# хром стетоскопа: полировка с едва заметными микроцарапинами; головке добавляем кольца токарной обработки отдельно
m, nt, bs = new_mat('chrome'); setp(bs, color=0xe9ecf1, metal=1, rough=0.1); bump(nt, bs, 700, 0.03, 0.0004); M['chrome'] = m
m, nt, bs = new_mat('chromehead'); setp(bs, color=0xe9ecf1, metal=1, rough=0.16, aniso=0.6)
tc = nt.nodes.new('ShaderNodeTexCoord')
# кольца от центра головки: расстояние в плоскости XY объекта (Blender: Z вверх)
sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs[0])
CPX, CPY = 0.75, -0.85  # центр головки в координатах Blender (Three: x .75, z .85)
dx = nt.nodes.new('ShaderNodeMath'); dx.operation = 'SUBTRACT'; dx.inputs[1].default_value = CPX; nt.links.new(sep.outputs['X'], dx.inputs[0])
dy = nt.nodes.new('ShaderNodeMath'); dy.operation = 'SUBTRACT'; dy.inputs[1].default_value = CPY; nt.links.new(sep.outputs['Y'], dy.inputs[0])
cmb = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(dx.outputs[0], cmb.inputs['X']); nt.links.new(dy.outputs[0], cmb.inputs['Y'])
ln = nt.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; nt.links.new(cmb.outputs[0], ln.inputs[0])
wv = nt.nodes.new('ShaderNodeMath'); wv.operation = 'MULTIPLY'; wv.inputs[1].default_value = 320 * 6.2832; nt.links.new(ln.outputs['Value'], wv.inputs[0])
sn = nt.nodes.new('ShaderNodeMath'); sn.operation = 'SINE'; nt.links.new(wv.outputs[0], sn.inputs[0])
bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.12; bp.inputs['Distance'].default_value = 0.0003
nt.links.new(sn.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], bs.inputs['Normal'])
M['chromehead'] = m
m, nt, bs = new_mat('tubing'); setp(bs, color=0x124a5c, rough=0.42, coat=0.35, coat_rough=0.25); bump(nt, bs, 260, 0.08, 0.001); M['tubing'] = m
m, nt, bs = new_mat('blackrubber'); setp(bs, color=0x101116, rough=0.6); bump(nt, bs, 300, 0.1, 0.0008); M['blackrubber'] = m
# флакон: толстое янтарное стекло, внутри масло; поглощение по всей толще даёт тёплую глубину и тёмные края
m, nt, bs = new_mat('amber'); setp(bs, color=0xffffff, rough=0.015, trans=1, ior=1.52)
if 'Dispersion' in bs.inputs:
    bs.inputs['Dispersion'].default_value = 0.02
absorb(nt, (0.9, 0.47, 0.09, 1), 1.3); M['amber'] = m
m, nt, bs = new_mat('gold'); setp(bs, color=0xd8b06a, metal=1, rough=0.22); M['gold'] = m
m, nt, bs = new_mat('porcelain'); setp(bs, color=0xf4f2ec, rough=0.18, coat=0.8, coat_rough=0.03, sss=0.15, sss_scale=0.02); bump(nt, bs, 4, 0.02, 0.004, 3); M['porcelain'] = m
for k, c in (('cap_green', 0x2fbf86), ('cap_white', 0xf4f4ef), ('cap_coral', 0xf0575a)):
    m, nt, bs = new_mat(k); setp(bs, color=c, rough=0.12, coat=1, coat_rough=0.03); M[k] = m
m, nt, bs = new_mat('tablet'); setp(bs, color=0xf2f1ec, rough=0.7, sss=0.2, sss_scale=0.01); bump(nt, bs, 400, 0.1, 0.0006); M['tablet'] = m
m, nt, bs = new_mat('label')
t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(HERE, 'tex', 'clinic_label.png'))
nt.links.new(t.outputs['Color'], bs.inputs['Base Color']); setp(bs, rough=0.72, sheen=0.3); bump(nt, bs, 300, 0.12, 0.0006); M['label'] = m


objs = {o.name.split('.')[0]: o for o in sc.objects if o.type == 'MESH'}
for o in objs.values():
    for slot in o.material_slots:
        k = slot.material.name.split('.')[0] if slot.material else ''
        if k in M:
            slot.material = M[k]
    for p in o.data.polygons:
        p.use_smooth = True

# головка стетоскопа (центр ближе 0,36 и ниже TOP+0,32) получает хром с кольцами обработки
chest = objs['clinic_chest']
head_i = len(chest.material_slots)
chest.data.materials.append(M['chromehead'])
for p in chest.data.polygons:
    if chest.material_slots[p.material_index].material != M['chrome']:
        continue
    w = chest.matrix_world @ p.center
    if math.hypot(w.x - CPX, w.y - CPY) < 0.36 and w.z < TOP + 0.32:
        p.material_index = head_i

# этикетка флакона: цилиндрическая развёртка вокруг оси флакона, как на странице
fl = objs['clinic_flask']
uvl = fl.data.uv_layers.active or fl.data.uv_layers.new()
lab = [i for i, s in enumerate(fl.material_slots) if s.material == M['label']]
for p in fl.data.polygons:
    if p.material_index not in lab:
        continue
    us = []
    for li in p.loop_indices:
        w = fl.matrix_world @ fl.data.vertices[fl.data.loops[li].vertex_index].co
        x, y, z = w.x, w.z, -w.y
        us.append((math.atan2(x - 1.15, z + 0.35) / (2 * math.pi) + 0.53, (y - (TOP + 0.16)) / 0.35))
    if max(u for u, _ in us) - min(u for u, _ in us) > 0.5:  # шов развёртки сзади
        us = [(u + 1 if u < 0.5 else u, v) for u, v in us]
    for li, uv in zip(p.loop_indices, us):
        uvl.data[li].uv = uv

# набор ×1,15 от верха подиума, как на странице
S = Matrix.Translation(b(0, TOP, 0)) @ Matrix.Scale(K, 4) @ Matrix.Translation(-b(0, TOP, 0))
for o in sc.objects:
    if o.parent is None:
        o.matrix_world = S @ o.matrix_world

# ---------- подиум (как у ресторана): тёмный полированный камень ----------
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
bpy.ops.mesh.primitive_plane_add(size=60, location=b(0, TOP - 0.272, 0))
flo = bpy.context.active_object
flo.is_shadow_catcher = True
m, nt, bs = new_mat('floor'); setp(bs, color=0x050506, rough=0.85); flo.data.materials.append(m)

# ---------- свет (как у ресторана, плюс холодный мятный контровой под клинику) ----------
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


area('top', 4.0, (0.3, 6.5, 1.0), 900, (1.0, 0.98, 0.96), sy=2.5)
area('key', 2.2, (4.0, 3.5, 3.5), 560, (1.0, 0.95, 0.9))
area('rim', 1.6, (-4.5, 2.8, -4.0), 760, (0.8, 1.0, 0.92), sy=4.0)
area('fill', 5.0, (-5.0, 1.6, 5.0), 110, (0.95, 0.98, 1.0))
# узкие вертикальные стрипы: чистые полосы бликов на хроме и стекле флакона
area('stripL', 0.25, (-3.2, 1.2, 2.6), 260, (1.0, 1.0, 0.98), look=(0, TOP + 0.6, 0), sy=3.2)
area('stripR', 0.25, (3.4, 1.4, -1.0), 240, (1.0, 0.97, 0.92), look=(0, TOP + 0.6, 0), sy=3.2)

# ---------- поворотный стол: всё, кроме пола, света и камеры ----------
turn = bpy.data.objects.new('turn', None); sc.collection.objects.link(turn)
for o in list(sc.objects):
    if o is turn or o is flo or o.type in ('LIGHT', 'CAMERA'):
        continue
    if o.parent is None:
        mw = o.matrix_world.copy()
        o.parent = turn
        o.matrix_world = mw

# ---------- камера (та же, что у ресторана: страница проецирует точки по ней) ----------
cam_d = bpy.data.cameras.new('cam'); cam_d.lens = 55
cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = 2.8
cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam); sc.camera = cam
target = Vector((0.05, TOP + 0.6, 0.0))
az, elv, d = 0.0, 0.3, 7.3
p = Vector((target.x + d * math.sin(az) * math.cos(elv), target.y + d * math.sin(elv), target.z + d * math.cos(az) * math.cos(elv)))
cam.location = b(*p)
cam.rotation_euler = (b(*target) - cam.location).to_track_quat('-Z', 'Y').to_euler()
cam_d.dof.focus_distance = (b(0, TOP + 0.3, 0) - cam.location).length

JOBS = [(0, i) for i in range(A)]
with open(os.path.join(OUT, 'jobs.txt'), 'w') as fh:
    fh.write(''.join('%04d %d %d\n' % (n + 1, s, i) for n, (s, i) in enumerate(JOBS)))


def pose(f):
    _, i = JOBS[max(0, min(len(JOBS), f) - 1)]
    turn.rotation_euler = (0, 0, 2 * math.pi * i / A)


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
sc.cycles.samples = 128 if MODE == 'still' else 96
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
    for k, f in enumerate(args[3].split(',') if len(args) > 3 else ['1']):
        f = int(f)
        sc.frame_set(f); pose(f)
        sc.render.filepath = os.path.join(OUT, 'still_%04d.png' % f)
        bpy.ops.render.render(write_still=True)
else:
    sc.render.filepath = os.path.join(OUT, 'f_')
    bpy.ops.render.render(animation=True)
print('done', flush=True)
