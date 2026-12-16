"""Услуги для блока ниш: поворотный стол 360° в Blender Cycles (кадры для просмотрщика на странице, как у клиники и ресторана).
Архитектурный макет виллы на дубовой подложке (геометрия из media/niche-home.glb, исходник tools/blender/niches.py),
рулон чертежа, рулетка и карандаш. Набор вращается на подиуме, свет стоит. 144 угла по 2,5°, одно положение.
Фон прозрачный, тень подиума ловит shadow catcher. Камера, подиум и свет те же, что у ресторана и клиники,
плюс низкое тёплое «закатное» солнце: длинные тени от дома и деревьев по газону, в окнах горит свет.
Честные материалы макета: дуб (запечённый рисунок из .glb) под матовым лаком, пенокартон, флок газона, бетон с порами,
стекло, вода бассейна с рябью, бальзовые ламели, белые деревья из губки, синька чертежа с сеткой.

Запуск из папки проекта:
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P tools/realism/home_turntable.py -- OUT still 960  # проба
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P tools/realism/home_turntable.py -- OUT turn 960
  Кадр f_NNNN описан в OUT/jobs.txt строкой «NNNN 0 угол»; OUT=media/home360 zsh tools/realism/pack_turntable.sh OUT
  раскладывает их в media/home360/{d,m}/0_УУУ.webp
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = args[0] if args else '/tmp/home'
MODE = args[1] if len(args) > 1 else 'still'
RES = int(args[2]) if len(args) > 2 else 1080
os.makedirs(OUT, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
TOP = -1.55
A = 144  # углов поворотного стола (шаг 2,5°)
K = 0.98  # масштаб набора: дом выше клиники, поэтому чуть меньше, чтобы ниши были одного размера в кадре


def b(x, y, z):  # координаты Three.js -> Blender
    return Vector((x, -z, y))


bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, 'media', 'niche-home.glb'))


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




def node(nt, kind, **kw):
    n = nt.nodes.new(kind)
    for k, v in kw.items():
        if k == 'op':
            n.operation = v
        else:
            n.inputs[k].default_value = v
    return n


def grid(nt, freq, width):
    """Сетка линий по координатам объекта: 1 на линии, 0 между ними (как fract-сетка на странице)."""
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mul = node(nt, 'ShaderNodeVectorMath', op='SCALE'); mul.inputs['Scale'].default_value = freq; nt.links.new(tc.outputs['Object'], mul.inputs[0])
    fr = node(nt, 'ShaderNodeVectorMath', op='FRACTION'); nt.links.new(mul.outputs[0], fr.inputs[0])
    sb = node(nt, 'ShaderNodeVectorMath', op='SUBTRACT'); sb.inputs[1].default_value = (0.5, 0.5, 0.5); nt.links.new(fr.outputs[0], sb.inputs[0])
    ab = node(nt, 'ShaderNodeVectorMath', op='ABSOLUTE'); nt.links.new(sb.outputs[0], ab.inputs[0])
    sp = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(ab.outputs[0], sp.inputs[0])
    m1 = node(nt, 'ShaderNodeMath', op='MINIMUM'); nt.links.new(sp.outputs['X'], m1.inputs[0]); nt.links.new(sp.outputs['Y'], m1.inputs[1])
    m2 = node(nt, 'ShaderNodeMath', op='MINIMUM'); nt.links.new(m1.outputs[0], m2.inputs[0]); nt.links.new(sp.outputs['Z'], m2.inputs[1])
    ss = node(nt, 'ShaderNodeMath', op='LESS_THAN'); ss.inputs[1].default_value = width; nt.links.new(m2.outputs[0], ss.inputs[0])
    return ss.outputs[0]


M = {}
# дуб подложки: запечённый рисунок волокон из .glb, сверху матовый лак и поры
m, nt, bs = new_mat('oak'); setp(bs, rough=0.42, coat=0.35, coat_rough=0.22)
OAK_IMG = bpy.data.images.get('col_home_static')
if OAK_IMG:
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = OAK_IMG; nt.links.new(t.outputs['Color'], bs.inputs['Base Color'])
else:
    setp(bs, color=0xb08a5e)
bump(nt, bs, 160, 0.06, 0.0008); M['oak'] = m
# пенокартон стен: тёплый белый, совсем матовый, мелкое зерно
m, nt, bs = new_mat('plaster'); setp(bs, color=0xe4e0d6, rough=0.82, sss=0.08, sss_scale=0.01); bump(nt, bs, 320, 0.05, 0.0004); M['plaster'] = m
# флок газона: бархатистый, с ворсом (sheen)
m, nt, bs = new_mat('ground'); setp(bs, color=0x93a77f, rough=0.95, sheen=0.6); bump(nt, bs, 420, 0.25, 0.0007); M['ground'] = m
m, nt, bs = new_mat('concrete'); setp(bs, color=0xb9b6b0, rough=0.86); bump(nt, bs, 90, 0.18, 0.0005); M['concrete'] = m
# стекло макета тонкое (оргстекло): прозрачность + отражение по Френелю, без преломления — комната за ним видна чисто, без шума
m, nt, bs = new_mat('glass'); out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); nt.nodes.remove(bs)
tr = nt.nodes.new('ShaderNodeBsdfTransparent'); tr.inputs['Color'].default_value = hexc(0xdde6ee)
gl = nt.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.02
fr = nt.nodes.new('ShaderNodeFresnel'); fr.inputs['IOR'].default_value = 1.5
mx = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(fr.outputs[0], mx.inputs[0])
nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface']); M['glass'] = m
# свет в комнатах: тёплое свечение изнутри (вечер)
m, nt, bs = new_mat('warmlight'); setp(bs, color=0x2a1a10, rough=0.9)
bs.inputs['Emission Color'].default_value = hexc(0xff9a48)
# не ровная панель, а комната: светлее под потолком (светильники), к полу темнее
tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sp.inputs[0])
hz = node(nt, 'ShaderNodeMapRange', **{'From Min': TOP + 0.15, 'From Max': TOP + 1.2, 'To Min': 0.55, 'To Max': 1.5}); nt.links.new(sp.outputs['Z'], hz.inputs['Value'])
nt.links.new(hz.outputs[0], bs.inputs['Emission Strength']); M['warmlight'] = m
# бальзовые ламели: тёплое дерево с вытянутым волокном
m, nt, bs = new_mat('slat'); setp(bs, color=0xa8744a, rough=0.55, coat=0.15, coat_rough=0.3)
tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (120, 120, 6)
nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
nz = node(nt, 'ShaderNodeTexNoise', Scale=1.0, Detail=6.0); nt.links.new(mp.outputs[0], nz.inputs['Vector'])
rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].color = hexc(0x8a5a36); rp.color_ramp.elements[1].color = hexc(0xc08a5c)
nt.links.new(nz.outputs['Fac'], rp.inputs['Fac']); nt.links.new(rp.outputs['Color'], bs.inputs['Base Color']); M['slat'] = m
m, nt, bs = new_mat('roof'); setp(bs, color=0x2e3037, rough=0.6); bump(nt, bs, 250, 0.08, 0.0004); M['roof'] = m
# вода бассейна: глубокий бирюзовый, гладкий лак, рябь
m, nt, bs = new_mat('water'); setp(bs, color=0x1c7fbd, rough=0.02, coat=1, coat_rough=0.0)
bs.inputs['Emission Color'].default_value = hexc(0x0a4a7a); bs.inputs['Emission Strength'].default_value = 0.35
bump(nt, bs, 22, 0.35, 0.002, 4); M['water'] = m
# деревья макета из белой губки: пористая, с подповерхностным рассеянием
m, nt, bs = new_mat('treecanopy'); setp(bs, color=0xdfe3d8, rough=0.9, sss=0.35, sss_scale=0.03); bump(nt, bs, 55, 0.6, 0.012, 10); M['treecanopy'] = m
m, nt, bs = new_mat('brass'); setp(bs, color=0xc9a46a, metal=1, rough=0.3); M['brass'] = m
# синька чертежа: бумага с мелкой сеткой и линиями плана
m, nt, bs = new_mat('blueprint'); setp(bs, rough=0.85, sheen=0.2)
g1 = grid(nt, 22, 0.025); g2 = grid(nt, 4.4, 0.012)
f1 = node(nt, 'ShaderNodeMath', op='MULTIPLY'); f1.inputs[1].default_value = 0.35; nt.links.new(g1, f1.inputs[0])
f2 = node(nt, 'ShaderNodeMath', op='MULTIPLY_ADD'); f2.inputs[1].default_value = 0.6; nt.links.new(g2, f2.inputs[0]); nt.links.new(f1.outputs[0], f2.inputs[2])
mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
mx.inputs['A'].default_value = hexc(0x2f5d9e); mx.inputs['B'].default_value = hexc(0xd8e4ff)
nt.links.new(f2.outputs[0], mx.inputs['Factor']); nt.links.new(mx.outputs['Result'], bs.inputs['Base Color'])
bump(nt, bs, 300, 0.08, 0.0005); M['blueprint'] = m
m, nt, bs = new_mat('paperend'); setp(bs, color=0xe8eef8, rough=0.85); M['paperend'] = m
m, nt, bs = new_mat('blackrubber'); setp(bs, color=0x111216, rough=0.55); bump(nt, bs, 300, 0.1, 0.0006); M['blackrubber'] = m
m, nt, bs = new_mat('tape_yellow'); setp(bs, color=0xf2c230, rough=0.3, coat=0.7, coat_rough=0.05); M['tape_yellow'] = m
m, nt, bs = new_mat('steel'); setp(bs, color=0xd4d7dc, metal=1, rough=0.2); M['steel'] = m
m, nt, bs = new_mat('pencil'); setp(bs, color=0x23262f, rough=0.35, coat=0.7, coat_rough=0.05); M['pencil'] = m
m, nt, bs = new_mat('wood_tip'); setp(bs, color=0xd7b48a, rough=0.75); bump(nt, bs, 200, 0.1, 0.0004); M['wood_tip'] = m


objs = {o.name.split('.')[0]: o for o in sc.objects if o.type == 'MESH'}
for o in objs.values():
    for slot in o.material_slots:
        k = slot.material.name.split('.')[0] if slot.material else ''
        if k in M:
            slot.material = M[k]
    if o.name.startswith('home_tree') or o.name == 'home_tools':
        for p in o.data.polygons:
            p.use_smooth = True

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

# ---------- свет (как у ресторана, плюс низкое тёплое солнце: длинные тени по макету) ----------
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
area('rim', 1.6, (-4.5, 2.8, -4.0), 640, (0.85, 0.92, 1.0), sy=4.0)
area('fill', 5.0, (-5.0, 1.6, 5.0), 110, (0.95, 0.98, 1.0))
# узкие вертикальные стрипы: чистые полосы бликов на хроме и стекле флакона
area('stripL', 0.25, (-3.2, 1.2, 2.6), 260, (1.0, 1.0, 0.98), look=(0, TOP + 0.6, 0), sy=3.2)
area('stripR', 0.25, (3.4, 1.4, -1.0), 240, (1.0, 0.97, 0.92), look=(0, TOP + 0.6, 0), sy=3.2)

# закатное солнце сбоку-сзади: тени от дома, деревьев и ламелей ложатся по газону к зрителю
sun_d = bpy.data.lights.new('sun', 'SUN'); sun_d.energy = 4.0; sun_d.angle = math.radians(1.5); sun_d.color = (1.0, 0.78, 0.55)
sun = bpy.data.objects.new('sun', sun_d); sc.collection.objects.link(sun)
sun.rotation_euler = (b(0, 0, 0) - b(-4.0, 2.4, 1.2)).to_track_quat('-Z', 'Y').to_euler()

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
sc.view_settings.exposure = 0.05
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
