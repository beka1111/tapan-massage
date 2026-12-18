#!/usr/bin/env python3
"""
Сторож с оповещением в Telegram: проверяет сайт и, если что-то сломалось,
пишет сообщение в твой чат.

Переменные окружения:
  TELEGRAM_BOT_TOKEN — токен от @BotFather
  TELEGRAM_CHAT_ID  — id чата (узнать: написать боту /start, он ответит id)
  SITE_URL          — адрес сайта (по умолчанию текущий)

Запуск (каждый день, например, в 9:00):
    python3 tapan_monitor.py
    python3 tapan_monitor.py --url https://твой-домен.kg
"""

import argparse
import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_site_prices as cs


def send_telegram(text):
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat = os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat:
        print("Telegram не настроен (нет токена или chat id) — просто печатаю отчёт")
        return False
    url = "https://api.telegram.org/bot%s/sendMessage" % token
    data = urllib.parse.urlencode({"chat_id": chat, "text": text}).encode()
    try:
        with urllib.request.urlopen(url, data=data, timeout=30) as r:
            print("Telegram: отправлено, HTTP", r.status)
            return True
    except Exception as e:
        print("Telegram: не отправилось:", e)
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default=os.environ.get("SITE_URL", cs.DEFAULT_URL))
    ap.add_argument("--local", default="")
    args = ap.parse_args()

    problems = []
    if args.local:
        html = open(args.local, encoding="utf-8").read()
        for s in cs.FORBIDDEN:
            if s in html:
                problems.append("запрещённая фраза: " + s)
        for s in cs.REQUIRED:
            if s not in html:
                problems.append("пропало: " + s)
    else:
        try:
            status, html = cs.fetch(args.url)
            if status >= 400:
                problems.append("сайт вернул HTTP %s" % status)
            for s in cs.FORBIDDEN:
                if s in html:
                    problems.append("запрещённая фраза: " + s)
            for s in cs.REQUIRED:
                if s not in html:
                    problems.append("пропало со страницы: " + s)
        except Exception as e:
            problems.append("сайт не отвечает: %s" % e)

    if problems:
        msg = "TAPAN: с сайтом что-то не так\n" + chr(10).join("- " + p for p in problems)
        print(msg)
        send_telegram(msg)
        return 1

    print("Всё в порядке, уведомление не отправляю")
    return 0


if __name__ == "__main__":
    import urllib.parse
    sys.exit(main())
