#!/usr/bin/env python3
"""
Публикация контента TAPAN в Instagram через официальный Instagram Graph API.

Нужно:
  - Instagram-профессиональный аккаунт (Business/Creator), привязанный к странице Facebook
  - Приложение Meta с разрешениями instagram_basic + instagram_content_publish
  - Пользовательский токен Graph API (роль в приложении)

Переменные окружения:
  IG_USER_ID    — числовой ID профессионального аккаунта Instagram
  PAGE_ID       — ID страницы Facebook (нужен для Stories)
  ACCESS_TOKEN  — пользовательский токен
  GRAPH_VERSION — версия Graph API (по умолчанию v21.0)
  PUBLIC_BASE   — публичный URL, где лежат медиа (нужен для Reels: video_url)

Безопасность:
  - По умолчанию DRY-RUN: скрипт только показывает, что отправит. Реальная отправка — с флагом --publish.
  - Токен читается из переменной окружения, в код не попадает.

Примеры:
    python3 publish_instagram.py check
    python3 publish_instagram.py photo --url https://site/media/price.jpg --caption "Прайс"
    python3 publish_instagram.py carousel --urls https://a.jpg,https://b.jpg --caption "Карусель"
    python3 publish_instagram.py reel --url https://site/media/reel.mp4 --cover https://site/media/cover.jpg --caption "Ролик"
    python3 publish_instagram.py story --url https://site/media/story.jpg --caption "Сторис"
    python3 publish_instagram.py photo --url ... --caption "..." --publish
"""

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

GRAPH_VERSION = os.environ.get("GRAPH_VERSION", "v21.0")
API = "https://graph.facebook.com/" + GRAPH_VERSION


def env(name, required=True):
    v = os.environ.get(name)
    if not v and required:
        raise SystemExit("Не задана переменная окружения " + name)
    return v or ""


def request(method, path, params=None, body=None, timeout=90):
    url = API + "/" + path.lstrip("/")
    data = dict(params or {})
    if body:
        data.update(body)
    if method == "GET":
        full = url + "?" + urllib.parse.urlencode(data, doseq=True)
        req = urllib.request.Request(full, method="GET")
    else:
        req = urllib.request.Request(url, data=urllib.parse.urlencode(data, doseq=True).encode(),
                                     method="POST")
    token = os.environ.get("ACCESS_TOKEN")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body_txt = e.read().decode("utf-8", "replace")
        raise SystemExit("Graph API вернул ошибку HTTP %s:\n%s" % (e.code, body_txt))
    except urllib.error.URLError as e:
        raise SystemExit("Сеть недоступна: " + str(e.reason))


def check_accounts():
    token = env("ACCESS_TOKEN")
    res = request("GET", "me/accounts", {"fields": "name,id,instagram_business_account{id,username}"})
    print("Страницы и Instagram-аккаунты, доступные токену:")
    for page in res.get("data", []):
        ig = page.get("instagram_business_account") or {}
        print("  - страница: %s (id %s)" % (page.get("name"), page.get("id")))
        if ig:
            print("      Instagram: @%s (id %s)" % (ig.get("username"), ig.get("id")))
        else:
            print("      Instagram-аккаунт не привязан. Привязать: Настройки Instagram -> "
                  "Публикация -> Связать со страницей Facebook")
    return res


def check_profile():
    ig = env("IG_USER_ID")
    res = request("GET", ig, {"fields": "id,username,followers_count,media_count,name"})
    print("Профиль:", json.dumps(res, ensure_ascii=False, indent=2))


def wait_for_container(container_id, tries=30, delay=10):
    for _ in range(tries):
        res = request("GET", container_id, {"fields": "status_code,status"})
        code = res.get("status_code")
        print("  статус контейнера:", code, res.get("status") or "")
        if code in ("FINISHED", "PUBLISHED"):
            return True
        if code == "ERROR" or code == "EXPIRED":
            raise SystemExit("Контейнер не обработан: " + json.dumps(res, ensure_ascii=False))
        time.sleep(delay)
    raise SystemExit("Не дождался обработки контейнера — увеличь таймаут")


def publish_container(container_id, caption=None, dry_run=True):
    body = {}
    if caption:
        body["caption"] = caption
    if dry_run:
        print("DRY-RUN: публикация", container_id, "с подписью:", (caption or "")[:80])
        return {"dry_run": True, "container": container_id}
    res = request("POST", container_id + "/publish", body=body)
    print("Опубликовано:", json.dumps(res, ensure_ascii=False))
    return res


def make_container(payload, dry_run=True):
    if dry_run:
        print("DRY-RUN: создание контейнера с параметрами:")
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return "DRY_RUN_CONTAINER"
    ig = env("IG_USER_ID")
    res = request("POST", ig + "/media", body=payload)
    cid = res.get("id")
    print("Контейнер создан:", cid)
    return cid


def cmd_photo(args):
    payload = {"image_url": args.url, "caption": args.caption or ""}
    cid = make_container(payload, args.dry_run)
    if args.dry_run:
        print("Итог: опубликован бы пост-фото с подписью:", (args.caption or "")[:100])
        return
    publish_container(cid, args.caption, args.dry_run)


def cmd_carousel(args):
    urls = [u.strip() for u in args.urls.split(",") if u.strip()]
    children = []
    for u in urls:
        children.append(json.dumps({"media_type": "IMAGE", "image_url": u}, ensure_ascii=False))
    payload = {"children": children, "caption": args.caption or ""}
    cid = make_container(payload, args.dry_run)
    if args.dry_run:
        print("Итог: опубликована бы карусель из", len(urls), "фото")
        return
    publish_container(cid, args.caption, args.dry_run)


def cmd_reel(args):
    payload = {
        "media_type": "REELS",
        "video_url": args.url,
        "caption": args.caption or "",
        "share_to_feed": "true",
    }
    if args.cover:
        payload["cover_url"] = args.cover
    cid = make_container(payload, args.dry_run)
    if args.dry_run:
        print("Итог: опубликован бы Reels:", args.url)
        return
    print("Ждём обработку видео...")
    wait_for_container(cid)
    publish_container(cid, args.caption, args.dry_run)


def cmd_story(args):
    payload = {"media_type": "STORIES", "image_url": args.url, "caption": args.caption or ""}
    cid = make_container(payload, args.dry_run)
    if args.dry_run:
        print("Итог: опубликован бы Stories:", args.url)
        return
    publish_container(cid, args.caption, args.dry_run)


def main():
    ap = argparse.ArgumentParser(description="Публикация в Instagram через Graph API")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("check", help="показать страницы и привязанные Instagram-аккаунты")
    sub.add_parser("profile", help="показать профиль Instagram-аккаунта")

    p = sub.add_parser("photo", help="опубликовать фото")
    p.add_argument("--url", required=True, help="публичный URL изображения")
    p.add_argument("--caption", default="")
    p.add_argument("--publish", action="store_true", help="реально отправить (без флага — dry-run)")
    p.set_defaults(func=cmd_photo, dry_run=True)

    p = sub.add_parser("carousel", help="опубликовать карусель из нескольких фото")
    p.add_argument("--urls", required=True, help="публичные URL через запятую")
    p.add_argument("--caption", default="")
    p.add_argument("--publish", action="store_true")
    p.set_defaults(func=cmd_carousel, dry_run=True)

    p = sub.add_parser("reel", help="опубликовать Reels")
    p.add_argument("--url", required=True, help="публичный URL видео .mp4")
    p.add_argument("--cover", default="", help="публичный URL обложки")
    p.add_argument("--caption", default="")
    p.add_argument("--publish", action="store_true")
    p.set_defaults(func=cmd_reel, dry_run=True)

    p = sub.add_parser("story", help="опубликовать Stories")
    p.add_argument("--url", required=True, help="публичный URL картинки 9:16")
    p.add_argument("--caption", default="")
    p.add_argument("--publish", action="store_true")
    p.set_defaults(func=cmd_story, dry_run=True)

    args = ap.parse_args()
    if getattr(args, "publish", False):
        args.dry_run = False
    args.func(args)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as e:
        print("Ошибка: " + str(e), file=sys.stderr)
        sys.exit(1)
