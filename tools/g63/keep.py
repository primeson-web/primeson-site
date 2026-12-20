import bpy,sys,re
src,out=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=src)
# салон и шильдики остаются; убираем только то, что не видно (двигатель под закрытым капотом) и дубли деталей
for o in list(bpy.data.objects):
    if o.type=='MESH' and (re.search(r'engine|engbay|glowtext|screw_017',o.name) or re.match(r'G-class_(fender|signal)_[LR]_(?!AMG)',o.name)):
        bpy.data.objects.remove(o,do_unlink=True)
print('FACES',sum(len(o.data.polygons) for o in bpy.data.objects if o.type=='MESH'))
bpy.ops.export_scene.gltf(filepath=out,export_format='GLB')
