#!/bin/zsh
# Слои из maker_devices.py -> media/maker/ или media/build/: base, glare, маски экранов (компьютер 1600 px и телефон 960 px)
# Запуск: zsh tools/realism/pack_maker.sh ПАПКА_РЕНДЕРА [maker|build]
set -e
SRC=$1; OUT=media/${2:-maker}; TMP=$(mktemp -d); mkdir -p $OUT
# тень пола: слабая дымка (альфа до ~5%) покрывает треть кадра и упирается в края — на светлой теме видна рамка.
# Срезаем её: альфа = max(0, a-14) * 255/241, настоящая тень под устройствами остаётся.
ffmpeg -loglevel error -y -i $SRC/base.png -vf "format=rgba,geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='max(0,alpha(X,Y)-14)*255/241'" $TMP/base.png
for w in 1600 960; do
  s=$([[ $w == 1600 ]] && echo d || echo m); h=$((w*10/16))
  cwebp -quiet -q 82 -alpha_q 80 -alpha_filter best -m 6 -exact -resize $w $h $TMP/base.png -o $OUT/base-$s.webp
  cwebp -quiet -q 80 -alpha_q 80 -m 6 -resize $w $h $SRC/glare.png -o $OUT/glare-$s.webp
  # маска с прозрачностью (альфа = яркость): CSS mask-image по умолчанию берёт альфу
  for k in l p; do [[ -f $SRC/mask_$k.png ]] || continue; ffmpeg -loglevel error -y -i $SRC/mask_$k.png -filter_complex "[0]format=gray,split[a][b];[a][b]alphamerge,format=rgba" $TMP/mask_$k.png
    cwebp -quiet -q 60 -alpha_q 70 -m 6 -resize $w $h $TMP/mask_$k.png -o $OUT/mask-$k-$s.webp; done
done
cp $SRC/screens.json $OUT/screens.json
ls -la $OUT
