import bpy,sys,re,math,mathutils
args=sys.argv[sys.argv.index('--')+1:];src,out=args[0],args[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
KILL=re.compile(r'interior|seat|steering|doorpanel|gauges|engine|engbay|needle|shifter|signalstalk|Music|plate|logo|symbols|badges|setlogo|axle|coilover|link|mounts|draglink|sunroof_int|chassis|innerfender|exhaust_v8|_mirror_0|speakers|roof_buttons',re.I)
dead=[o for o in bpy.data.objects if o.type=='MESH' and KILL.search(o.name)]
for o in dead: bpy.data.objects.remove(o,do_unlink=True)
tot=sum(len(o.data.polygons) for o in bpy.data.objects if o.type=='MESH')
print('KILLED',len(dead),'LEFT faces',tot)
for o in sorted([o for o in bpy.data.objects if o.type=='MESH'],key=lambda o:-len(o.data.polygons))[:25]:print('  ',len(o.data.polygons),o.name)
bpy.ops.wm.save_as_mainfile(filepath=out)
