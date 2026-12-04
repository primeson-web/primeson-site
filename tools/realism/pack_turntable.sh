#!/bin/zsh
# Сжимает кадры поворотного стола (f_0001.png … f_0216.png из food_turntable.py) в webp с прозрачностью для сайта:
# media/food360/d/NNN.webp (960 px, компьютер) и media/food360/m/NNN.webp (720 px, телефон), NNN = номер кадра - 1.
# Запуск: zsh tools/realism/pack_turntable.sh ПАПКА_С_КАДРАМИ
set -e
SRC=$1; OUT=media/food360
mkdir -p $OUT/d $OUT/m
for f in $SRC/f_*.png; do
  n=$(( 10#${${f:t:r}#f_} - 1 )); k=$(printf %03d $n)
  cwebp -quiet -q 70 -alpha_q 70 -alpha_filter best -m 6 -resize 960 960 $f -o $OUT/d/$k.webp
  cwebp -quiet -q 68 -alpha_q 70 -alpha_filter best -m 6 -resize 720 720 $f -o $OUT/m/$k.webp
done
du -sh $OUT/d $OUT/m
