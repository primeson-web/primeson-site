"""Конструктор (блок «Соберите свой сайт»): фотореальные ноутбук и телефон в Blender Cycles, экраны живые на странице.
Модели из media/devices.glb (те же, что на первом экране), материалы как на первом экране, студийный свет.

Выход (папка OUT):
  base.png   — устройства на прозрачном фоне с тенью, экраны тёмное стекло (в них отражения студии)
  mask_l.png, mask_p.png — маски видимой части экрана ноутбука и телефона (белое — экран)
  glare.png  — только отражения на стёклах экранов (base в пределах масок), кладётся поверх живого экрана
  screens.json — углы экранов в долях кадра (x вправо, y вниз): ЛВ, ПВ, ПН, ЛН
Запуск из папки проекта:
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P tools/realism/maker_devices.py -- OUT [ширина] [maker|build]
  maker — ноутбук и телефон для конструктора; build — крупный план одного ноутбука для «Сборки сайта по скроллу»
Потом сжатие: zsh tools/realism/pack_maker.sh OUT [maker|build]
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Euler, Matrix, Vector

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = args[0] if args else '/tmp/maker'
RW = int(args[1]) if len(args) > 1 else 1600
RH = RW * 10 // 16
SCENE = args[2] if len(args) > 2 else 'maker'
os.makedirs(OUT, exist_ok=True)
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def b(x, y, z):  # координаты Three.js -> Blender
    return Vector((x, -z, y))


def hexc(h):
    def lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (lin(((h >> 16) & 255) / 255), lin(((h >> 8) & 255) / 255), lin((h & 255) / 255), 1.0)


bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, 'media', 'devices.glb'))
objs = {o.name.split('.')[0]: o for o in sc.objects if o.type == 'MESH'}
for n in ('Tablet_Body', 'Tablet_Leg') + (('Phone_Body', 'Phone_Stand') if SCENE == 'build' else ()):
    if n in objs:
        bpy.data.objects.remove(objs.pop(n), do_unlink=True)


# ---------- материалы как на первом экране ----------
def mat(name, color, metal=0.0, rough=0.5, coat=0.0, coat_rough=0.1, aniso=0.0, emit=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bs = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bs.inputs['Base Color'].default_value = hexc(color)
    bs.inputs['Metallic'].default_value = metal
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Coat Weight'].default_value = coat
    bs.inputs['Coat Roughness'].default_value = coat_rough
    if 'Anisotropic' in bs.inputs:
        bs.inputs['Anisotropic'].default_value = aniso
    if emit is not None:
        bs.inputs['Emission Color'].default_value = emit
        bs.inputs['Emission Strength'].default_value = 1.0
    return m


M = {'alu': mat('alu', 0x9a9ca5, 1, .26, .12, .45, .5), 'chamfer': mat('chamfer', 0xd4d7df, 1, .07), 'titan': mat('titan', 0x8d8f98, 1, .22, .35, .12),
     'black': mat('black', 0x050507, .1, .28), 'keys': mat('keys', 0x0c0d11, .2, .55), 'darkalu': mat('darkalu', 0x2b2d33, .9, .42),
     'band': mat('band', 0x3a3c44, .2, .5), 'pad': mat('pad', 0x9aa0ae, 1, .2), 'hinge': mat('hinge', 0x2a2c33, .9, .35)}
for o in objs.values():
    for s in o.material_slots:
        k = s.material.name.split('.')[0] if s.material else ''
        s.material = M.get(k, M['alu'])
    for p in o.data.polygons:
        p.use_smooth = True

# ---------- раскладка: ноутбук открыт, телефон на подставке справа впереди, развёрнут к зрителю ----------
OPEN = -0.16
PH, PH_RY = (3.35, 0.0, 1.1), -0.62


def place(o, parent):
    o.parent = parent
    o.location = (0, 0, 0)
    o.rotation_euler = (0, 0, 0)


def empty(name, pos, rx=0.0, ry=0.0, parent=None):
    e = bpy.data.objects.new(name, None)
    sc.collection.objects.link(e)
    e.parent = parent
    e.location = b(*pos)
    e.rotation_euler = Euler((rx, 0, ry), 'XYZ')
    return e


lapG = empty('lapG', (0, 0, 0))
lidG = empty('lidG', (0, .2, -1.4), OPEN, 0, lapG)
phG = empty('phG', PH, 0, PH_RY)
pbG = empty('pbG', (0, .09, .05), -.12, 0, phG)
place(objs['Laptop_Base'], lapG)
place(objs['Laptop_Lid'], lidG)
if SCENE == 'maker':
    place(objs['Phone_Stand'], phG)
    place(objs['Phone_Body'], pbG)


# экраны: плоскости в пространстве крышки и корпуса телефона (размеры как у экранов на первом экране)
def screen(name, parent, w, h, cy, z):
    me = bpy.data.meshes.new(name)
    vs = [b(-w / 2, cy - h / 2, z), b(w / 2, cy - h / 2, z), b(w / 2, cy + h / 2, z), b(-w / 2, cy + h / 2, z)]
    me.from_pydata(vs, [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    ob.parent = parent
    return ob


scrL = screen('scr_l', lidG, 3.9, 2.73, 1.51, .009)
scrP = screen('scr_p', pbG, 1.31, 2.515, 1.41, .008) if SCENE == 'maker' else None
SCREENS = [('laptop', 'l', scrL)] + ([('phone', 'p', scrP)] if scrP else [])
glassM = mat('screenglass', 0x020203, 0, .03, 1.0, .02)
for _, _, s in SCREENS:
    s.data.materials.append(glassM)

# пол: ловит тень, в отражениях тёмный
bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, 0))
fl = bpy.context.active_object
fl.is_shadow_catcher = True
fl.data.materials.append(mat('floor', 0x060607, 0, .8))

# ---------- свет: студия как у ресторана ----------
sc.world = bpy.data.worlds.new('w')
sc.world.use_nodes = True
sc.world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.004, 0.004, 0.005, 1)


def area(name, size, pos, power, color, look=(1.0, 1.2, 0), sy=None):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.shape = 'RECTANGLE'
    ld.size = size
    ld.size_y = sy or size
    ld.energy = power
    ld.color = color
    ob = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(ob)
    ob.location = b(*pos)
    ob.rotation_euler = (b(*look) - ob.location).to_track_quat('-Z', 'Y').to_euler()
    return ob


area('top', 7.0, (0.5, 10, 2.5), 2200, (1.0, 0.97, 0.93), sy=4)
area('key', 3.5, (7, 6, 7), 1500, (1.0, 0.92, 0.82))
area('rim', 2.5, (-7, 5, -6), 1600, (0.85, 0.9, 1.0), sy=6)
area('fill', 8.0, (-8, 3, 8), 200, (0.95, 0.97, 1.0)).visible_glossy = False  # даёт свет, но не огромный блик на экране
area('stripL', 0.4, (-5.5, 2.5, 4.5), 500, (1.0, 0.98, 0.95), sy=5)
area('stripR', 0.4, (6.5, 2.5, -1.0), 400, (1.0, 0.95, 0.88), sy=5)

# ---------- камера ----------
cam_d = bpy.data.cameras.new('cam')
cam_d.lens = 50
cam_d.dof.use_dof = True
cam_d.dof.aperture_fstop = 5.6
cam = bpy.data.objects.new('cam', cam_d)
sc.collection.objects.link(cam)
sc.camera = cam
target = Vector((0.85, 1.2, 0.2))
az, el, d = -0.32, 0.26, 11.0
if SCENE == 'build':  # крупный план ноутбука, ракурс слева-снизу, отличается от первого экрана
    target = Vector((0.15, 1.15, -0.35))
    az, el, d = 0.4, 0.2, 10.6
p = Vector((target.x + d * math.sin(az) * math.cos(el), target.y + d * math.sin(el), target.z + d * math.cos(az) * math.cos(el)))
cam.location = b(*p)
cam.rotation_euler = (b(*target) - cam.location).to_track_quat('-Z', 'Y').to_euler()
cam_d.dof.focus_distance = (b(0.6, 1.3, 0) - cam.location).length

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
    print('GPU недоступен:', ex)
sc.cycles.samples = 256
sc.cycles.adaptive_threshold = 0.01
sc.cycles.use_denoising = True
sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False
sc.render.resolution_x, sc.render.resolution_y = RW, RH
sc.render.film_transparent = True
sc.view_settings.view_transform = 'AgX'
try:
    sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception:
    pass
sc.view_settings.exposure = 0.2
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGBA'
bpy.context.view_layer.update()

# углы экранов в кадре
deps = bpy.context.evaluated_depsgraph_get()
corners = {}
for key, _, ob in SCREENS:
    mw = ob.matrix_world
    vs = [mw @ v.co for v in ob.data.vertices]
    order = [vs[3], vs[2], vs[1], vs[0]]  # ЛВ, ПВ, ПН, ЛН
    corners[key] = [[round(c.x, 5), round(1 - c.y, 5)] for c in (world_to_camera_view(sc, cam, v) for v in order)]
with open(os.path.join(OUT, 'screens.json'), 'w') as fh:
    json.dump({'w': RW, 'h': RH, **corners}, fh)

sc.render.filepath = os.path.join(OUT, 'base.png')
bpy.ops.render.render(write_still=True)

# маски: экраны белым свечением, всё остальное чёрное без света; отдельно для ноутбука и телефона
black_e = bpy.data.materials.new('k')
black_e.use_nodes = True
white_e = bpy.data.materials.new('wt')
white_e.use_nodes = True
for m_, col in ((black_e, (0, 0, 0, 1)), (white_e, (1, 1, 1, 1))):
    nt = m_.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_MATERIAL':
            nt.nodes.remove(n)
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = col
    nt.links.new(em.outputs['Emission'], next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL').inputs['Surface'])
for o in sc.objects:
    if o.type == 'MESH' and o is not fl:
        for s in o.material_slots:
            s.material = black_e
fl.hide_render = True
sc.render.film_transparent = False
sc.world.node_tree.nodes['Background'].inputs['Color'].default_value = (0, 0, 0, 1)
sc.view_settings.view_transform = 'Standard'
sc.view_settings.look = 'None'
sc.view_settings.exposure = 0
sc.cycles.samples = 16
sc.cycles.use_denoising = False
cam_d.dof.use_dof = False
for _, key, ob in SCREENS:
    for _, _, s in SCREENS:
        s.material_slots[0].material = white_e if s is ob else black_e
    sc.render.filepath = os.path.join(OUT, 'mask_%s.png' % key)
    bpy.ops.render.render(write_still=True)

# слой бликов: base в пределах масок экранов, альфа = маска
base = bpy.data.images.load(os.path.join(OUT, 'base.png'))
ml = bpy.data.images.load(os.path.join(OUT, 'mask_l.png'))
B = np.array(base.pixels[:]).reshape(-1, 4)
mk = np.array(ml.pixels[:]).reshape(-1, 4)[:, 0]
if scrP:
    mp = bpy.data.images.load(os.path.join(OUT, 'mask_p.png'))
    mk = np.maximum(mk, np.array(mp.pixels[:]).reshape(-1, 4)[:, 0])
G = np.zeros_like(B)
G[:, :3] = B[:, :3]
G[:, 3] = mk
g = bpy.data.images.new('glare', RW, RH, alpha=True)
g.pixels[:] = G.ravel()
g.filepath_raw = os.path.join(OUT, 'glare.png')
g.file_format = 'PNG'
g.save()
print('done', json.dumps(corners), flush=True)
