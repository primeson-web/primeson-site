# Авто для сравнения: media/g63.glb

Источник: https://sketchfab.com/3d-models/mersedes-benz-g63-amg-e5e2a1d2238048a1a494b3df983c16bb
(BlackSnow02, CC BY 4.0), скачан вручную как .glb 2k.

```
B=/Applications/Blender.app/Contents/MacOS/Blender
$B -b --factory-startup --python keep.py -- src.glb keep.glb   # салон и шильдики остаются; убрать двигатель и дубли
npx @gltf-transform/cli dedup / prune / weld / join, затем
  resize --width 1024 --height 1024, webp --quality 80, meshopt --level medium  → media/g63.glb
```
simplify не использовать: портит нормали кузова (пятна на дверях).
