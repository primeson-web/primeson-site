#!/bin/zsh
# Слои из maker_devices.py -> media/maker/ или media/build/: base, glare, маски экранов (компьютер 1600 px и телефон 960 px)
# Запуск: zsh tools/realism/pack_maker.sh ПАПКА_РЕНДЕРА [maker|build]
set -e
SRC=$1; OUT=media/${2:-maker}; TMP=$(mktemp -d); mkdir -p $OUT
for w in 1600 960; do
  s=$([[ $w == 1600 ]] && echo d || echo m); h=$((w*10/16))
  cwebp -quiet -q 82 -alpha_q 80 -alpha_filter best -m 6 -resize $w $h $SRC/base.png -o $OUT/base-$s.webp
  cwebp -quiet -q 80 -alpha_q 80 -m 6 -resize $w $h $SRC/glare.png -o $OUT/glare-$s.webp
  # маска с прозрачностью (альфа = яркость): CSS mask-image по умолчанию берёт альфу
  for k in l p; do [[ -f $SRC/mask_$k.png ]] || continue; ffmpeg -loglevel error -y -i $SRC/mask_$k.png -filter_complex "[0]format=gray,split[a][b];[a][b]alphamerge,format=rgba" $TMP/mask_$k.png
    cwebp -quiet -q 60 -alpha_q 70 -m 6 -resize $w $h $TMP/mask_$k.png -o $OUT/mask-$k-$s.webp; done
done
cp $SRC/screens.json $OUT/screens.json
ls -la $OUT
