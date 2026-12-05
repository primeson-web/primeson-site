# Видео первого экрана для телефонов

`media/hero-loop.mp4` и `media/hero-poster.webp` сняты из самой 3D-сцены в полном качестве (тени, отражение стола, свечение), без зерна и покачивания камеры. После правок первой сцены видео нужно переснять.

1. Положить копию страницы и папку для кадров рядом со скриптами (Python не читает папку Desktop из-за защиты macOS, поэтому работаем во временной папке):
   ```bash
   W=$(mktemp -d) && cp tools/hero-video/*.py tools/hero-video/driver.js "$W" && mkdir -p "$W/www" && python3 "$W/make_capture.py" index.html "$W/www/capture.html" && echo "$W"
   ```
2. Запустить сервер: `python3 "$W/capserver.py" 8123`.
3. Открыть `http://localhost:8123/capture.html` в окне шире 700px, вставить в консоль `driver.js`, дождаться `__prog.done === 540`.
4. Собрать видео и заглушку:
   ```bash
   ffmpeg -y -framerate 30 -i "$W/frames/f%05d.png" -c:v libx264 -preset slow -crf 25 -pix_fmt yuv420p -profile:v high -level 4.0 -movflags +faststart -an media/hero-loop.mp4
   ffmpeg -y -i "$W/frames/f00000.png" -q:v 4 "$W/poster.jpg" && cwebp -q 78 -m 6 "$W/poster.jpg" -o media/hero-poster.webp
   ```
