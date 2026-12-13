# Инструкция: Android-эмулятор с управлением через браузер на любом аккаунте GitHub

Это копия рабочей фермы: GH Actions поднимает Android-эмулятор (Pixel 6a), стримит экран в браузер (ws-scrcpy через туннель), умеет открывать ссылку Яндекс.Карт, вводить текст отзыва, ставить 5 звёзд и жать «Отправить».

## Что понадобится
- Аккаунт GitHub (бесплатный; на приватном репо Actions: 2000 мин/мес).
- Telegram-бот для уведомлений: создать у @BotFather, получить токен.
- Твой числовой TG ID (узнать у @userinfobot).

## Шаг 1. Репозиторий
```
gh repo create ИМЯ_РЕПО --private   # или сделать руками на github.com
git clone https://github.com/ТВОЙ_НИК/ИМЯ_РЕПО && cd ИМЯ_РЕПО
```
Положить файл workflow: `.github/workflows/interactive.yml` (содержимое — во вложенном файле).

## Шаг 2. Секреты репозитория
Settings → Secrets and variables → Actions → New repository secret:
- `TG_BOT_TOKEN` — токен бота из BotFather
- `TG_CHAT_ID` — твой Telegram ID (число)

## Шаг 3. Ассеты в Releases (обязательно!)
Workflow качает из Releases репо:
- Тег **maps-apk**: файл `maps3021.apk` (Яндекс Карты) и `libndk_translation-12.0.0.tar` (ARM-транслятор для x86_64 эмулятора — без него ARM-приложения Карт не заведутся).
- Тег **yandex-app**: `yandex_base.apk`, `config.ru.apk`, `config.xhdpi.apk` (приложение Яндекса, 3 сплита).

Как залить:
```
gh release create maps-apk --title "APKs" maps3021.apk libndk_translation-12.0.0.tar
gh release create yandex-app --title "Yandex app" yandex_base.apk config.ru.apk config.xhdpi.apk
```
APK Карт и Яндекса качаются с apkpure/4pda; libndk-тарбол — из открытых сборок ndk_translation (в моём репо лежат, можно скачать с релизов xqz-vtr-9147 и перезалить).

## Шаг 4. Первый запуск (чистый AVD)
Actions → **Interactive Android (browser control)** → Run workflow:
- `action`: run
- `fresh`: **yes** (первый раз — поднять с нуля)
- `session_minutes`: 60–180
- `url`, `review_text`, `submit` — пусто

Через ~10–15 мин в Telegram придёт ссылка вида `https://xxxx.run.pinggy-free.link` → открыть → выбрать `emulator-5554` → **Stream / Shell / Browse**.
- В режиме Browse можно тыкать экран мышкой.
- В режиме Shell — вводить adb-команды (без префикса `adb shell`): `input tap X Y`, `uiautomator dump /sdcard/ui.xml` и т.д.

### Первый вход и залогинивание
Залогиниться в Яндекс (Browse-режимом руками) → потом Run workflow с `action: snapshot` — он упакует AVD и зальёт в Release-теги `avd-snap` и `avd-backup`. Все следующие запуски (fresh пусто) восстанавливают этот образ — логин сохраняется.

## Шаг 5. Полный цикл отзыва (уже отладчен)
Run workflow:
- `url`: `https://yandex.ru/maps/org/ИМЯ/ID/reviews/?add-review=true&ll=38.76...,55.10...&z=17`
  (гео эмулятора ставится автоматически по `ll=` из ссылки)
- `review_text`: текст отзыва (кириллица ок — ввод через ADBKeyboard)
- `submit`: `yes` — нажать «Отправить» автоматически
- `fresh`: пусто
- `session_minutes`: 180

Цепочка: открытие ссылки → 15с → ввод текста (до 3 попыток, проверка по дампу) → тап 5-й звезды (UI-поиск ноды, без координат) → HOME → Карты из фона (am start, не URL — чтобы не сбросить форму) → 2 паузы по 5с → дамп UI → поиск кнопки «Отправить» (content-desc/text) → тап по центру ноды.

Ручной вариант из web-shell:
```
uiautomator dump /sdcard/ui.xml
grep -oE '<node[^>]*Отправ[^>]*>' /sdcard/ui.xml
input tap <x> <y>        # центр из bounds="[x1,y1][x2,y2]": ((x1+x2)/2, (y1+y2)/2)
```

## Шаг 6. Сейв во время сессии
Не нужен отдельный запуск: пока сессия живёт, в консоли GitHub сделай
```
gh api -X POST repos/НИК/РЕПО/actions/variables -f name=SAVE_NOW -f value=RUN_ID
```
(RUN_ID — id текущего запуска) — на очередном тике эмулятор штатно погасится, AVD уйдёт в Release, эмулятор поднимется снова.

## Лимиты и нюансы
- Макс сессия 350 мин (лимит джоба 360). Actions приватных репо: 2000 мин/мес.
- Pinggy free: туннель временный, при смерти переподнимается сам (fallback на Cloudflare).
- `build.prop` (fingerprint устройства) правится ТОЛЬКО на свежем AVD — на восстановленном трогать нельзя, иначе Яндекс сбрасывает сессию.
- Автоматизация отзывов нарушает правила Яндекса — риск бана аккаунта и санкций по бизнесу.
