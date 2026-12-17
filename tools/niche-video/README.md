# Видео ниш для телефонов

`media/niche-0.mp4` (спорт) и заглушка `niche-0.webp` сняты из сцены «Узнайте свой бизнес» в полном качестве. Клиника, ресторан и услуги — пререндер 360° (tools/realism), видео им не нужно. На телефоне вместо живой 3D играет видео выбранной ниши, кнопка «Покрутить в 3D» запускает сцену. После правок ниш видео нужно переснять.

1. Временная папка (Python не читает Desktop из-за защиты macOS), сервер кадров берётся из `tools/hero-video`:
   ```bash
   W=$(mktemp -d) && cp tools/hero-video/capserver.py tools/niche-video/*.py tools/niche-video/driver.js "$W" && mkdir -p "$W/www" && python3 "$W/make_capture.py" index.html "$W/www/capture.html" && cp -R media "$W/www/media" && echo "$W"
   ```
2. `python3 "$W/capserver.py" 8123`, открыть `http://localhost:8123/capture.html` в окне шире 700px, вставить в консоль `driver.js`, дождаться `__prog.finished`.
3. Склеить каждую нишу в цикл 14 с без шва (последняя секунда плавно переходит в первую) и снять заглушку:
   ```bash
   for k in 0; do ffmpeg -y -framerate 30 -start_number 30 -i "$W/frames/n${k}_%05d.png" -framerate 30 -start_number 0 -i "$W/frames/n${k}_%05d.png" -filter_complex "[0:v]trim=end_frame=420,setpts=PTS-STARTPTS[a];[1:v]trim=end_frame=30,setpts=PTS-STARTPTS[b];[a][b]xfade=transition=fade:duration=1:offset=13,format=yuv420p" -c:v libx264 -preset slow -crf 26 -profile:v high -level 4.0 -movflags +faststart -an media/niche-$k.mp4; ffmpeg -y -i "$W/frames/n${k}_00030.png" -q:v 4 "$W/n$k.jpg" && cwebp -q 78 -m 6 "$W/n$k.jpg" -o media/niche-$k.webp; done
   ```

## Языки
На мяче надпись «КОРТ 7» (ru, uk) или «COURT 7» (en, de), поэтому у спорта три видео: `niche-0.mp4` (ru и uk), `niche-0-en.mp4`, `niche-0-de.mp4` с заглушками `.webp`. Снимать через `capture.html?lang=en` (de): кадры сохраняются как `n0-en_NNNNN.png`, в команде сборки заменить `n${k}_` на `n${k}-en_` и имя файла на `niche-$k-en`.
