# TAPAN — массажный центр, Бишкек

Сайт: https://https://bwjaq5wivhvzg.space.mcode.io (текущий хостинг)
Постоянный адрес после переезда на GitHub Pages: https://<твой-логин>.github.io/tapan-massage/

## Что внутри
- `tapan-site/index.html` — исходник сайта. Правь тексты, цены, адрес, телефон здесь.
- `tapan-site/img/` — фотографии.
- `tapan-site/build/` — сборка единого HTML + сторож check_site_prices.py.
- `tapan-site/dist/` — готовый файл (картинки вшиты, внешних запросов 0).
- `media/` — ролик и картинки для Instagram по публичным URL (Graph API требует публичный адрес файла).
- `scripts/` — публикация в Instagram, сторож, Telegram-оповещения.
- `.github/workflows/deploy-site.yml` — автодеплой на GitHub Pages.
- `content-plan.md`, `ЗАДАЧА-ДЛЯ-CODEX.md`.

## Пересобрать сайт
    cd tapan-site/build
    npm install
    pip install pillow
    npm run build

## Проверить
    python3 scripts/check_site_prices.py --local tapan-site/dist/TAPAN-лендинг.html

## Опубликовать в Instagram
    export ACCESS_TOKEN=... IG_USER_ID=... PAGE_ID=...
    python3 scripts/publish_instagram.py check
    python3 scripts/publish_instagram.py photo --url https://<домен>/media/TAPAN-Stories-2-prices.jpg --caption 'Прайс'

## Первоначальная настройка GitHub (один раз)
    export GITHUB_TOKEN=ghp_xxx
    python3 bootstrap_github.py
