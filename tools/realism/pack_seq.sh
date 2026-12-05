#!/bin/zsh
# Сжимает кадры пререндера (f_NNNN.png) и маски (k_NNNN.png) для блока сравнения:
# ЦЕЛЬ/d/NN.webp (720 px, компьютер), ЦЕЛЬ/m/NN.webp (520 px, телефон), NN — кадр 00…24;
# маски kNN.webp: белые, прозрачность = перекрашиваемая деталь (чёрное в рендере маски).
# Запуск: zsh tools/realism/pack_seq.sh ПАПКА_РЕНДЕРА media/car360
set -e
OUT=$2
mkdir -p $OUT/d $OUT/m
for f in $1/f_[0-9]*.png; do
  n=$(printf "%02d" $(( 10#${${f:t:r}#f_} - 1 )))
  cwebp -quiet -q 74 -alpha_q 80 -alpha_filter best -m 6 -resize 720 720 $f -o $OUT/d/$n.webp
  cwebp -quiet -q 72 -alpha_q 80 -alpha_filter best -m 6 -resize 520 520 $f -o $OUT/m/$n.webp
done
T=$(mktemp -d)
for f in $1/k_[0-9]*.png; do
  n=$(printf "%02d" $(( 10#${${f:t:r}#k_} - 1 )))
  S=$(ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=s=x:p=0 $f)
  ffmpeg -loglevel error -y -i $f -f lavfi -i color=white:s=$S -filter_complex "[0]format=gray,negate[a];[1][a]alphamerge" -frames:v 1 $T/k.png
  cwebp -quiet -q 40 -alpha_q 85 -m 6 -resize 720 720 $T/k.png -o $OUT/d/k$n.webp
  cwebp -quiet -q 40 -alpha_q 85 -m 6 -resize 520 520 $T/k.png -o $OUT/m/k$n.webp
done
rm -rf $T
du -sh $OUT/d $OUT/m
