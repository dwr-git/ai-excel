#!/usr/bin/env python3
"""Готовит исходный проект (GridCraft) к сборке AI Таблицы. Запускается перед trunk (packaging/web/package.sh).

Исходный код в репозитории лежит БЕЗ наших правок — ровно как в storytold/gridcraft (ревизия в
studio/UPSTREAM). Всё, чем AI Таблицы отличается внутри редактора, — точечные замены ниже; они делаются в
рабочей копии на машине сборки. Обновление на свежий исходный проект: заменить дерево исходников, оставить
studio/, apps/gridcraft-web-boot/ и .github/, запустить сборку. Если исходный проект изменил место,
которое мы правим, сборка остановится здесь и назовёт его.

Мост страницы не нужен: свежий исходный проект сам даёт странице window.gridcraft (команды) и режим
«хозяина» (data-host="page" на холсте: открытие и сохранение файлов событиями) — ими пользуется studio.js.

Повторный запуск ничего не портит: сделанная замена распознаётся и пропускается.
"""
import re
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
NAME = 'AI Таблицы'
UPSTREAM_NAME = 'GridCraft'
# Адрес-метка: по нему страница (studio/web/studio.js) узнаёт «Все приложения» и уходит на homeUrl.
HOME_MARK = 'https://studio.invalid/home'
done = []


def stop(path, what, detail):
    sys.exit(f'prepare.py: {path}: «{what}» — {detail}. Исходный проект изменил это место: поправьте studio/build/prepare.py.')


def edit(path, old, new, what, count=1):
    p = ROOT / path
    s = p.read_text(encoding='utf-8')
    grows = old in new  # замена дописывает к старому тексту: сделана, если новый текст уже есть
    if (new in s) if grows else (old not in s and (not new or new in s)):
        done.append(f'= {what}')
        return
    if s.count(old) != count:
        stop(path, what, f'ожидалось {count} вхождений, найдено {s.count(old)}')
    p.write_text(s.replace(old, new), encoding='utf-8')
    done.append(f'+ {what}')



W = 'apps/gridcraft-web/src/'
U = 'crates/ui-egui/src/'

# 1. Русский интерфейс по умолчанию (сохранённый в настройках выбор языка по-прежнему главнее).
edit(W + 'web.rs', '                        app.ui.language = browser;\n', '                        app.ui.language = gridcraft_ui_egui::i18n::Language::Ru;\n',
     'русский по умолчанию')

# 2. Наружу программа не ссылается.
edit(U + 'dialogs/about.rs', 'ui.hyperlink_to("getartcraft.com/apps/gridcraft", "https://getartcraft.com/apps/gridcraft");',
     f'ui.hyperlink_to("Все приложения", "{HOME_MARK}");', 'ссылка в «О программе»')
edit(U + 'dialogs/about.rs', '            ui.hyperlink_to("Join the ArtCraft Discord", "https://discord.gg/artcraft");\n', '', 'без ссылки на Discord')

# 3. Значок программы — наш.
for f in ('framework.rs', 'lib.rs'):
    edit(U + f, '../../../assets/app-icon/hicolor/128x128/apps/ai.storyteller.gridcraft.png', '../../../studio/web/apple-touch-icon.png', f'значок программы ({f})')

# 4. Название программы в русском переводе (правая часть строк `"English" => "Русский"`).
ru = ROOT / U / 'i18n/ru.rs'
lines = ru.read_text(encoding='utf-8').split('\n')
changed = 0
block = False
for i, line in enumerate(lines):
    if '=>' in line:
        left, right = line.split('=>', 1)
        block = right.strip() == '{'
        if UPSTREAM_NAME in right:
            lines[i] = left + '=>' + right.replace(UPSTREAM_NAME, NAME)
            changed += 1
    elif block and UPSTREAM_NAME in line:
        lines[i] = line.replace(UPSTREAM_NAME, NAME)
        changed += 1
        block = False
ru.write_text('\n'.join(lines), encoding='utf-8')
done.append(f'+ переводы: название в {changed} строках')

print('prepare.py:', NAME)
for d in done:
    print('  ', d)
