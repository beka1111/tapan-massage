#!/usr/bin/env python3
"""
Сторож сайта TAPAN: проверяет, что сайт жив, WhatsApp-ссылка работает,
цены на месте и запрещённые формулировки не вернулись.

Запуск:
    python3 check_site_prices.py
    python3 check_site_prices.py --url https://твой-домен.kg
    python3 check_site_prices.py --local tapan-site/dist/TAPAN-лендинг.html

Код возврата 0 — всё в порядке, 1 — есть проблемы (можно повесить на cron/CI).
"""

import argparse
import re
import sys
import time
import urllib.error
import urllib.request

DEFAULT_URL = "https://beka1111.github.io/tapan-massage/"

REQUIRED = [
    "wa.me/996708084545",
    "Чуй-32",
    "45А",
    "7:00",
    "выходные",
    "Вакуумный массаж",
    "Массаж спины",
    "Массаж ног",
    "Детский массаж",
    "Китайский массаж стоп",
]

PRICES = ["800 сом", "1000 сом", "1500 сом", "30 мин", "40 мин", "60 мин"]

FORBIDDEN = [
    "8+ лет",
    "1500+",
    "снимаем боль",
    "Снимаем боль",
    "оздоровление всего тела",
    "внутренних органов",
    "медицинской подготовкой",
    "Остеохондроз",
    "Стоун",
    "стоун",
    "мягкий и безопасный",
    "вылечит",
    "избавит от боли",
    "до/после",
]

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) TAPAN-site-check"}


def fetch(url, timeout=30):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read().decode("utf-8", "replace")


def check_html(html, label):
    ok = True
    print("\n== Текст: %s ==" % label)
    for s in REQUIRED:
        found = s in html
        print(("  [ok] " if found else "  [!!] ") + s)
        ok = ok and found
    for s in PRICES:
        found = s in html
        print(("  [ok] " if found else "  [!!] ") + "цена: " + s)
        ok = ok and found
    for s in FORBIDDEN:
        found = s in html
        print(("  [!!] запрещённая фраза: " if found else "  [ok] нет: ") + s)
        ok = ok and not found
    ext = re.findall(r'(?:src|href)="(https?://[^"]+)"', html)
    bad = [u for u in ext if not any(k in u for k in ("wa.me", "2gis.kg", "maps.app.goo.gl"))]
    print(("  [!!] внешние ресурсы: " if bad else "  [ok] внешних ресурсов нет")
          + (", ".join(bad[:3]) if bad else ""))
    ok = ok and not bad
    imgs = len(re.findall(r'src="data:image/jpeg', html))
    print(("  [ok] " if imgs >= 7 else "  [!!] ") + "картинок вшито: %d" % imgs)
    ok = ok and imgs >= 7
    return ok


def check_links():
    ok = True
    print("\n== Ссылки ==")
    for url in ["https://wa.me/996708084545",
                "https://2gis.kg/bishkek/geo/70000001110678020/74.595755,42.925787"]:
        good = False
        last = ""
        for attempt in range(3):
            try:
                status, _ = fetch(url, timeout=30)
                last = "HTTP %s" % status
                if status < 400:
                    good = True
                    break
                if status in (301, 302, 303, 307, 308, 401, 403):
                    good = True
                    break
                break
            except Exception as e:
                last = str(e)
                time.sleep(3)
        # 2ГИС и другие внешние площадки часто режут ботов и недоступны из сетей
        # дата-центров — их недоступность не считаем поломкой сайта, но показываем.
        hard = "wa.me" in url
        if good:
            print("  [ok] " + url + " -> " + last)
        else:
            print(("  [!!] " if hard else "  [~~] ") + url + " -> " + last
                  + ("" if hard else "  (внешняя площадка, проверь вручную)"))
            ok = ok and (good or not hard)
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default=DEFAULT_URL)
    ap.add_argument("--local", default="", help="проверять локальный файл вместо сайта")
    args = ap.parse_args()

    ok = True
    if args.local:
        html = open(args.local, encoding="utf-8").read()
        ok = check_html(html, args.local) and ok
    else:
        print("== Сайт: %s ==" % args.url)
        try:
            status, html = fetch(args.url)
            print("  [ok] HTTP %s, %d КБ" % (status, len(html) // 1024))
            ok = check_html(html, args.url) and ok
        except Exception as e:
            print("  [!!] сайт не отвечает: %s" % e)
            ok = False

    ok = check_links() and ok

    print("\n" + ("ИТОГ: всё в порядке" if ok else "ИТОГ: есть проблемы — см. строки [!!]"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
