#!/usr/bin/env python3
"""
Одноразовая настройка GitHub для сайта TAPAN:
  1. создаёт репозиторий (публичный — иначе Pages на бесплатном тарифе не включить),
  2. кладёт туда исходники, медиа и workflow,
  3. включает GitHub Pages через workflow,
  4. печатает постоянный адрес сайта.

Нужен токен GitHub с правами: repo + workflow.
Запуск:
    export GITHUB_TOKEN=ghp_xxxx
    python3 bootstrap_github.py
    python3 bootstrap_github.py --repo tapan-massage
"""

import argparse
import base64
import json
import os
import subprocess
import urllib.error
import urllib.request

API = "https://api.github.com"
REPO_DIR = os.path.dirname(os.path.abspath(__file__))


def gh(method, path, body=None, token=None):
    url = API + path
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    req.add_header("User-Agent", "tapan-setup")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            txt = r.read().decode("utf-8")
            return json.loads(txt) if txt else {}
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")
        raise SystemExit("GitHub API %s -> HTTP %s\n%s" % (path, e.code, detail[:600]))


def sh(*args):
    print("$", " ".join(args))
    p = subprocess.run(args, cwd=REPO_DIR, capture_output=True, text=True)
    if p.returncode:
        print(p.stdout)
        print(p.stderr)
        raise SystemExit("Команда упала: " + " ".join(args))
    return p.stdout.strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default="tapan-massage")
    ap.add_argument("--desc", default="Сайт массажного центра TAPAN — Бишкек")
    args = ap.parse_args()

    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("Не задана переменная окружения GITHUB_TOKEN")

    user = gh("GET", "/user", token=token)
    login = user["login"]
    print("Аккаунт:", login)

    repo_path = "/repos/%s/%s" % (login, args.repo)
    try:
        gh("GET", repo_path, token=token)
        print("Репозиторий уже есть:", repo_path)
    except SystemExit:
        gh("POST", "/user/repos", body={
            "name": args.repo,
            "description": args.desc,
            "private": False,
            "auto_init": False,
            "has_issues": False,
            "has_wiki": False,
        }, token=token)
        print("Репозиторий создан:", repo_path)

    try:
        gh("POST", "/repos/%s/%s/pages" % (login, args.repo),
           body={"build_type": "workflow"}, token=token)
        print("Pages включены через workflow")
    except SystemExit as e:
        print("Не удалось включить Pages через API:", e)
        print("Сделай руками: Settings -> Pages -> Source -> GitHub Actions -> Save")

    sh("git", "init", "-b", "main")
    sh("git", "config", "user.email", os.environ.get("GIT_EMAIL", "tapan@local"))
    sh("git", "config", "user.name", os.environ.get("GIT_NAME", login))
    sh("git", "add", "-A")
    sh("git", "commit", "-m", "Сайт TAPAN: исходники, медиа, автодеплой")

    subprocess.run(["git", "remote", "remove", "origin"], cwd=REPO_DIR,
                   capture_output=True, text=True)
    sh("git", "remote", "add", "origin", "https://github.com/%s/%s.git" % (login, args.repo))

    basic = base64.b64encode(("x-access-token:" + token).encode()).decode()
    sh("git", "-c", "http.extraheader=Authorization: Basic " + basic,
       "push", "-u", "origin", "main")

    print()
    print("Готово. Адрес сайта (стабильный, меняться не будет):")
    print("  https://%s.github.io/%s/" % (login, args.repo))
    print()
    print("Что дальше:")
    print("  1. Открыть Actions -> deploy-site -> дождаться зелёной галочки (1-2 мин).")
    print("  2. Проверить: https://%s.github.io/%s/" % (login, args.repo))
    print("  3. В репозитории: Settings -> Pages -> убедиться, что Site URL совпадает.")
    print("  4. Заменить этот адрес в QR-коде (Stories 3), в подписи поста и в био Instagram.")


if __name__ == "__main__":
    main()
