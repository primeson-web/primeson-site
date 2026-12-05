#!/bin/zsh
# Сжимает кадры фитнес-набора (tools/realism/fitness_turntable.py ... turn) для блока сравнения:
# media/fit360/d/NN.webp (720 px, компьютер), media/fit360/m/NN.webp (520 px, телефон), NN — кадр 00…24 (угол −24…+24° шаг 2°);
# маски блина kNN.webp (белые, прозрачность = блин; страница умножает блин на цвет сайта).
# Запуск: zsh tools/realism/pack_fitness.sh ПАПКА_РЕНДЕРА
set -e
OUT=media/fit360
mkdir -p $OUT/d $OUT/m
for f in $1/f_[0-9]*.png; do
  n=$(printf "%02d" $(( 10#${${f:t:r}#f_} - 1 )))
  cwebp -quiet -q 74 -alpha_q 80 -alpha_filter best -m 6 -resize 720 720 $f -o $OUT/d/$n.webp
  cwebp -quiet -q 72 -alpha_q 80 -alpha_filter best -m 6 -resize 520 520 $f -o $OUT/m/$n.webp
done
# маска: белая картинка, прозрачность = блин (чёрное в рендере маски)
T=$(mktemp -d)
for f in $1/k_[0-9]*.png; do
  n=$(printf "%02d" $(( 10#${${f:t:r}#k_} - 1 )))
  ffmpeg -loglevel error -y -i $f -f lavfi -i color=white:s=1024x1024 -filter_complex "[0]format=gray,negate[a];[1][a]alphamerge" -frames:v 1 $T/k.png
  cwebp -quiet -q 40 -alpha_q 85 -m 6 -resize 720 720 $T/k.png -o $OUT/d/k$n.webp
  cwebp -quiet -q 40 -alpha_q 85 -m 6 -resize 520 520 $T/k.png -o $OUT/m/k$n.webp
done
rm -rf $T
du -sh $OUT/d $OUT/m
