#!/bin/zsh
# Сжимает кадры поворотного стола в webp с прозрачностью для сайта:
# media/food360/d/П_УУУ.webp (960 px, компьютер) и media/food360/m/П_УУУ.webp (720 px, телефон), П — положение клоша (0 закрыт,
# 1 наполовину, 2 открыт), УУУ — угол 0…143 (шаг 2,5°).
# Запуск: zsh tools/realism/pack_turntable.sh ПАПКА [ПАПКА…]. В папке либо кадры рендера f_NNNN.png и jobs.txt
# (строки «NNNN положение угол», пишет food_turntable.py), либо уже названные П_УУУ.png.
set -e
OUT=${OUT:-media/food360}  # клиника: OUT=media/clinic360
mkdir -p $OUT/d $OUT/m
pack() {  # $1 — png, $2 — имя без расширения
  cwebp -quiet -q 70 -alpha_q 70 -alpha_filter best -m 6 -resize 960 960 $1 -o $OUT/d/$2.webp
  cwebp -quiet -q 68 -alpha_q 70 -alpha_filter best -m 6 -resize 720 720 $1 -o $OUT/m/$2.webp
}
for DIR in "$@"; do
  if [[ -f $DIR/jobs.txt ]]; then
    while read -r n s i; do [[ -f $DIR/f_$n.png ]] && pack $DIR/f_$n.png $(printf "%d_%03d" $s $i); done < $DIR/jobs.txt
  else
    for f in $DIR/[0-2]_[0-9][0-9][0-9].png; do pack $f ${f:t:r}; done
  fi
done
ls $OUT/d | wc -l
