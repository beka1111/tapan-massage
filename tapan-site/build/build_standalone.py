#!/usr/bin/env python3
"""
Пересборка сайта TAPAN в один автономный HTML-файл.

Что делает:
  1. Подставляет собранный Tailwind-CSS вместо CDN-ссылки.
  2. Убирает внешние шрифты Google (системные вместо них).
  3. Вшивает все фотографии из img/ как data:image/jpeg;base64.
  4. Проверяет, что в файле не осталось внешних ресурсов.

Результат: один .html, который открывается с телефона и ПК без интернета.

Запуск:
    python3 build_standalone.py
    python3 build_standalone.py --src ../index.html --img ../img --css ./output.css --out ../dist/TAPAN-лендинг.html
"""

import argparse
import base64
import io
import os
import re
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    raise SystemExit("Нужен Pillow: pip install pillow")

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

ALLOWED_EXTERNAL = ("wa.me", "2gis.kg", "maps.app.goo.gl")

def build(src, img_dir, css_file, out_file, max_width, quality, keep_redirect=False):
    html = Path(src).read_text(encoding="utf-8")
    css = Path(css_file).read_text(encoding="utf-8")
    nl = chr(10)

    old = '<script src="https://cdn.tailwindcss.com"></script>'
    if old in html:
        html = html.replace(old, "<style>" + nl + css + nl + "</style>")

    for frag in [
        '<link rel="preconnect" href="https://fonts.googleapis.com">' + nl,
        '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>' + nl,
        '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap" rel="stylesheet">' + nl,
    ]:
        html = html.replace(frag, "")

    old_font = "body { font-family: 'Inter', sans-serif; scroll-behavior: smooth; }"
    new_font = ("body { font-family: system-ui, -apple-system, 'Segoe UI', Roboto, "
                "'Helvetica Neue', Arial, sans-serif; scroll-behavior: smooth; "
                "-webkit-text-size-adjust: 100%; }")
    html = html.replace(old_font, new_font)

    used = sorted(set(re.findall(r'src="img/([^"]+)"', html)))
    total = 0
    for name in used:
        p = Path(img_dir) / name
        if not p.exists():
            raise SystemExit("Нет файла: " + str(p))
        im = Image.open(p).convert("RGB")
        if im.width > max_width:
            h = round(im.height * max_width / im.width)
            im = im.resize((max_width, h), Image.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=quality, optimize=True, progressive=True)
        data = buf.getvalue()
        total += len(data)
        uri = "data:image/jpeg;base64," + base64.b64encode(data).decode()
        html = html.replace('src="img/%s"' % name, 'src="%s"' % uri)
        print("  вшито:", name, len(data) // 1024, "KB")

    ext = re.findall(r'(?:src|href)="(https?://[^"]+)"', html)
    bad = [u for u in ext if not any(k in u for k in ALLOWED_EXTERNAL)]
    if bad:
        raise SystemExit("Остались внешние ресурсы: " + ", ".join(bad[:5]))

    # Редирект на thanks.html работает только на опубликованном сайте.
    # В автономном одиночном файле страницы рядом нет — отключаем.
    if not keep_redirect:
        html = html.replace(
            "setTimeout(() => { window.location.href = 'thanks.html'; }, 1500); // TAPAN_REDIRECT_THANKS",
            "// редирект на thanks.html отключён в автономной версии")

    marker = "<!-- TAPAN: автономный лендинг в одном файле, работает без интернета -->"
    if marker not in html:
        html = html.replace("<title>", marker + nl + "<title>")

    Path(out_file).parent.mkdir(parents=True, exist_ok=True)
    Path(out_file).write_text(html, encoding="utf-8")
    print("OK:", out_file, os.path.getsize(out_file) // 1024, "KB; картинок:", total // 1024, "KB")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=str(ROOT / "index.html"))
    ap.add_argument("--img", default=str(ROOT / "img"))
    ap.add_argument("--css", default=str(HERE / "output.css"))
    ap.add_argument("--out", default=str(ROOT / "dist" / "TAPAN-лендинг.html"))
    ap.add_argument("--max-width", type=int, default=1200)
    ap.add_argument("--quality", type=int, default=80)
    ap.add_argument("--keep-redirect", action="store_true",
                    help="оставить редирект на thanks.html (для публикации на сервере)")
    a = ap.parse_args()
    build(a.src, a.img, a.css, a.out, a.max_width, a.quality, a.keep_redirect)
