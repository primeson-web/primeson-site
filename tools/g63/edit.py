import bpy,bmesh,mathutils,re,sys
out=sys.argv[sys.argv.index('--')+1]
objs={o.name:o for o in bpy.data.objects if o.type=='MESH'}
# дубликаты крыльев без AMG
for n,o in list(objs.items()):
    if re.match(r'G-class_fender_[LR]_(?!AMG)',n): bpy.data.objects.remove(o,do_unlink=True)
# звёзды в колпаках
for n in list(objs):
    if n.startswith('AMG_wheels') and 'AMG_silver' in n and n in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[n],do_unlink=True)
def cut_parts(name,test):
    o=bpy.data.objects[name];me=o.data;bm=bmesh.new();bm.from_mesh(me);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-4);bm.verts.ensure_lookup_table();bm.verts.index_update()
    mw=o.matrix_world;seen=set();kill=[]
    for v in bm.verts:
        if v.index in seen:continue
        stack=[v];part=[]
        while stack:
            x=stack.pop()
            if x.index in seen:continue
            seen.add(x.index);part.append(x)
            for e in x.link_edges:
                y=e.other_vert(x)
                if y.index not in seen:stack.append(y)
        ps=[mw@p.co for p in part];mn=[min(p[i] for p in ps) for i in range(3)];mx=[max(p[i] for p in ps) for i in range(3)]
        if test(mn,mx):kill+=part
    print(name,'kill verts',len(kill))
    bmesh.ops.delete(bm,geom=kill,context='VERTS');bm.to_mesh(me);bm.free()
# звезда и шильдик в решётке: детали целиком внутри круга звезды или области шильдика
star=lambda mn,mx:(mx[0]-mn[0]>.04 and -.17<=mn[0] and mx[0]<=.17 and .76<=mn[2] and mx[2]<=1.04)
badge=lambda mn,mx:(mx[2]-mn[2]<.07 and .2<=mn[0] and mx[0]<=.42 and .78<=mn[2] and mx[2]<=.92)
for n in bpy.data.objects.keys():
    if n.startswith('AMG_grill_'): cut_parts(n,lambda a,b:star(a,b) or badge(a,b))
side=lambda mn,mx:(max(b-a for a,b in zip(mn,mx))<.2 and (mn[0]>.8 or mx[0]<-.8) and .8<=mn[2] and mx[2]<=1.1 and -1.1<=mn[1] and mx[1]<=-.2)
cut_parts('G-class_body_AMG_AMG_silver_0',side)
for n in list(bpy.data.objects.keys()):
    if n.startswith('_wheel_') and ('smallspecmap' in n or 'G-class_black' in n): cut_parts(n,lambda mn,mx:max(b-a for a,b in zip(mn,mx))<.05)
for o in list(bpy.data.objects):
    if o.type=='MESH' and (re.search(r'glowtext|screw_017|sparetire_AMG_silver|_leaf_R_(heavy|offroad)|leafbracket_R_(heavy|offroad)',o.name) or re.match(r'G-class_signal_[LR]_(?!AMG)',o.name)): bpy.data.objects.remove(o,do_unlink=True)
print('FACES',sum(len(o.data.polygons) for o in bpy.data.objects if o.type=='MESH'))
bpy.ops.wm.save_as_mainfile(filepath=out)
bpy.ops.export_scene.gltf(filepath=out.replace('.blend','.glb'),export_format='GLB',export_apply=True)
