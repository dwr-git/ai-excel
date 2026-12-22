#!/usr/bin/env python3
"""Готовит исходный проект (GridCraft) к сборке AI Таблицы. Запускается перед trunk (packaging/web/package.sh).

Исходный код в репозитории лежит БЕЗ наших правок — ровно как в storytold/gridcraft (ревизия в
studio/UPSTREAM). Всё, чем AI Таблицы отличается внутри редактора, — точечные замены ниже; они делаются в
рабочей копии на машине сборки. Обновление на свежий исходный проект: заменить дерево исходников, оставить
studio/, apps/gridcraft-web-boot/ и .github/, запустить сборку. Если исходный проект изменил место,
которое мы правим, сборка остановится здесь и назовёт его.

Исходный проект сам даёт странице window.gridcraft (команды) и режим «хозяина» (data-host="page" на холсте: открытие
и сохранение файлов событиями); чего в нём нет — шрифты со страницы — добавляет studio/bridge/studio_bridge.rs.

Повторный запуск ничего не портит: сделанная замена распознаётся и пропускается.
"""
import re
import pathlib
import shutil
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

def rust(path, pattern, repl, what, least=1):
    """Замена по образцу во всех подходящих местах файла (или файлов); меньше least — исходный проект изменился."""
    files = sorted((ROOT / path).rglob('*.rs')) if (ROOT / path).is_dir() else [ROOT / path]
    n = 0
    for p in files:
        s = p.read_text(encoding='utf-8')
        s2, k = re.subn(pattern, repl, s)
        if k:
            p.write_text(s2, encoding='utf-8')
            n += k
    if n < least:
        stop(path, what, f'замен {n}, ожидалось не меньше {least}')
    done.append(f'+ {what}: {n}')


# 4. Русский Excel: функции СУММ, ЕСЛИ, ВПР…, «;» между аргументами, запятая в дробях, ошибки #ДЕЛ/0!, даты дд.мм.гггг,
# рубль. Региональные настройки в исходном проекте есть — включаем их; таблица функций — studio/bridge/ru_functions.rs.
F = 'crates/formula/src/input.rs'
shutil.copyfile(ROOT / 'studio/bridge/ru_functions.rs', ROOT / 'crates/formula/src/input/ru.rs')
edit(F, '    Es,\n    Pl,\n}\n', '    Es,\n    Pl,\n    Ru,\n}\n', 'формулы: русский язык')
edit(F, '\nmod pl;\n', '\nmod pl;\nmod ru;\n', 'формулы: таблица функций')
edit(F, '            Self::Pl => pl::FUNCTIONS,\n', '            Self::Pl => pl::FUNCTIONS,\n            Self::Ru => ru::FUNCTIONS,\n', 'формулы: имена функций')
edit(F, 'if self == Self::Pl { pl::ERRORS } else { &[] }', 'match self {\n            Self::Pl => pl::ERRORS,\n            Self::Ru => ru::ERRORS,\n            _ => &[],\n        }', 'формулы: имена ошибок')
edit(F, 'if self == Self::Pl { pl::TABLE_ITEMS } else { &[] }', 'match self {\n            Self::Pl => pl::TABLE_ITEMS,\n            Self::Ru => ru::TABLE_ITEMS,\n            _ => &[],\n        }', 'формулы: части таблиц')
edit(F, '            Self::Pl => ("PRAWDA", "FAŁSZ"),\n', '            Self::Pl => ("PRAWDA", "FAŁSZ"),\n            Self::Ru => ("ИСТИНА", "ЛОЖЬ"),\n', 'формулы: ИСТИНА и ЛОЖЬ')
edit(F, '''        self.aliases().iter().find(|(_, local)| crate::same_name(local, localized)).map(|(en, _)| *en).unwrap_or(localized)
''', '''        if let Some((en, _)) = self.aliases().iter().find(|(_, local)| crate::same_name(local, localized)) {
            return en;
        }
        // СЧЕТ is СЧЁТ: many people type no Ё.
        if self == Self::Ru && !localized.is_ascii() {
            let plain = |s: &str| crate::fold_name(s).replace('ё', "е");
            let wanted = plain(localized);
            if let Some((en, _)) = self.aliases().iter().find(|(_, local)| plain(local) == wanted) {
                return en;
            }
        }
        localized
''', 'формулы: СЧЕТ и СЧЁТ')
edit(U + 'i18n.rs', '            Self::Pl => gridcraft_engine::formula::FormulaLocale::Pl,\n', '            Self::Pl => gridcraft_engine::formula::FormulaLocale::Pl,\n            Self::Ru => gridcraft_engine::formula::FormulaLocale::Ru,\n', 'формулы: русский интерфейс — русские функции')
# Число, набранное с запятой, движок в русском регионе прочитает сам («1.5» там — дата 1 мая, как в Excel).
edit(U + 'formula_locale.rs', '    if is_number {\n        return Ok(normalized);\n    }\n', '    if is_number && wb.region.decimal != locale.decimal_separator() {\n        return Ok(normalized);\n    }\n', 'числа с запятой')
# Формула в английской записи (из интернета или от помощника) тоже принимается: =SUM(A1,B1).
edit(U + 'formula_locale.rs', '''        let expr = formula::parse_closing_parens(body, |text| formula::parse_input(text, locale, known));
''', '''        let expr = formula::parse_closing_parens(body, |text| formula::parse_input(text, locale, known))
            .or_else(|error| formula::parse_closing_parens(body, formula::parse).map_err(|_| error));
''', 'формулы: английская запись')
edit('crates/core/src/region.rs', "pub fn default_region() -> &'static Region {\n    &EN_US\n}", "pub fn default_region() -> &'static Region {\n    &RU_RU\n}", 'регион по умолчанию — Россия')
# Листы — «Лист1», «Лист2», как в русском Excel.
edit('crates/model/src/workbook.rs', 'sheets: vec![Arc::new(Sheet::new("Sheet1"))],', 'sheets: vec![Arc::new(Sheet::new("Лист1"))],', 'первый лист — «Лист1»')
edit('crates/model/src/workbook.rs', '(1..).map(|n| format!("Sheet{n}")).find(|n| self.sheet_index(n).is_none()).unwrap_or_else(|| "Sheet".into())',
     '(1..).map(|n| format!("Лист{n}")).find(|n| self.sheet_index(n).is_none()).unwrap_or_else(|| "Лист".into())', 'новые листы — «ЛистN»')

# Замечания при открытии файла (.xls, .ods) — по-русски.
N = U + 'app/files.rs'
edit(N, "                msgs[0].to_string()\n", "                self.ui.language.tr(msgs[0]).to_string()\n", 'замечания при открытии')
edit(N, 'format!("{} items in this file were handled differently. First: {}", msgs.len(), msgs[0])', 'format!("Замечаний при открытии файла: {}. Первое: {}", msgs.len(), self.ui.language.tr(msgs[0]))', 'замечания при открытии: несколько')
edit(N, 'let mut text = text.to_owned();\n', 'let mut text = self.ui.language.tr(text).to_owned();\n', 'замечание о макросах')
edit(N, 'Some(("What this means".into(), "macros".into()))', 'Some((self.ui.language.tr("What this means").to_string(), "macros".into()))', 'замечание о макросах: кнопка')
# ТЕКСТ() в русских файлах: коды «ДД.ММ.ГГГГ», «0,00», «# ##0» и запятая в ответе.
X = 'crates/numfmt/src/lib.rs'
edit(X, '    let fmt = NumberFormat::parse_cached(code);\n    if fmt.inner.invalid {\n        return Err(CellError::Value);\n    }\n    let n = match v.scalar() {',
     '    let code = &russian_code(code);\n    let fmt = NumberFormat::parse_cached(code);\n    if fmt.inner.invalid {\n        return Err(CellError::Value);\n    }\n    let n = match v.scalar() {', 'ТЕКСТ(): русские коды')
edit(X, 'fmt.format_number(n, sys, &EN_US, false);\n    if overflow { Err(CellError::Value)', 'fmt.format_number(n, sys, gridcraft_core::region::default_region(), false);\n    if overflow { Err(CellError::Value)', 'ТЕКСТ(): запятая в дробях')
edit(X, 'pub fn text_function(', (ROOT / 'studio/bridge/text_code.rs').read_text(encoding='utf-8').split('// ---\n', 1)[1] + '\npub fn text_function(', 'ТЕКСТ(): разбор кодов')

# 5. Шрифты. У браузера нет системных шрифтов, и все ячейки рисовались одним запасным шрифтом. Страница передаёт файлы
# (двойники Calibri, Arial, Times New Roman; шрифты организации; шрифты компьютера), здесь они становятся «установленными».
S = U + 'fonts.rs'
for old in ('const MAX_FAMILY_NAMES: usize = 16;', 'fn style_weight(style: &str) -> f32 {', 'fn style_italic(style: &str) -> bool {', 'fn file_faces(data: &[u8]) -> Vec<(u32, String, Vec<String>, String)> {'):
    _s = (ROOT / S).read_text(encoding='utf-8')
    if '#[cfg(not(target_arch = "wasm32"))]\n' + old in _s:
        (ROOT / S).write_text(_s.replace('#[cfg(not(target_arch = "wasm32"))]\n' + old, old), encoding='utf-8')
    elif old not in _s:
        stop(S, 'шрифты', 'не нашёл ' + old)
edit(S, """#[cfg(target_arch = "wasm32")]
pub(crate) fn read_font(_path: &std::path::Path) -> Option<Vec<u8>> {
    None
}
""", (ROOT / 'studio/bridge/page_fonts.rs').read_text(encoding='utf-8').split('// ---\n', 1)[1], 'шрифты: файлы со страницы')
edit(U + 'theme.rs', '#[cfg(test)]\npub(crate) use font_setup::{drop_unparseable_fonts, font_parses};\n', '#[cfg(test)]\npub(crate) use font_setup::drop_unparseable_fonts;\npub(crate) use font_setup::font_parses;\n', 'шрифты: проверка файла доступна')
edit(S, """    CATALOG.get_or_init(|| scan_dirs(&system_font_dirs()))
""", """    if cfg!(target_arch = "wasm32") {
        return page_faces();
    }
    CATALOG.get_or_init(|| scan_dirs(&system_font_dirs()))
""", 'шрифты: каталог')
edit(S, "    CATALOG.get().map(Vec::as_slice)\n", """    if cfg!(target_arch = "wasm32") {
        return Some(page_faces());
    }
    CATALOG.get().map(Vec::as_slice)
""", 'шрифты: каталог для рисования')
edit(S, "    CATALOG.get().is_some()\n}", "    cfg!(target_arch = \"wasm32\") || CATALOG.get().is_some()\n}", 'шрифты: каталог готов')
edit(U + 'app/fonts.rs', """        } else if !defer_font_change && !self.prepared_fonts && fonts::scan_done() {
""", """        } else if !defer_font_change && !self.prepared_fonts && fonts::scan_done() {
            if fonts::take_added() {
                self.fonts_seen = (0, 0);
                self.fonts_bound.clear();
            }
""", 'шрифты: новые шрифты применяются сразу')
shutil.copyfile(ROOT / 'studio/bridge/studio_bridge.rs', ROOT / W / 'studio_bridge.rs')
edit(W + 'main.rs', '#[cfg(target_arch = "wasm32")]\nmod web;', '#[cfg(target_arch = "wasm32")]\nmod studio_bridge;\n#[cfg(target_arch = "wasm32")]\nmod web;', 'мост страницы')
edit(W + 'web.rs', '                    crate::api::install(&mut app, cc.egui_ctx.clone());\n', '                    crate::api::install(&mut app, cc.egui_ctx.clone());\n                    crate::studio_bridge::install(cc.egui_ctx.clone());\n', 'мост страницы включён')

# 6. Переводы: название программы в ru.rs, наши строки (studio/i18n/ru.tsv) и надписи, которые исходный проект рисует без
# перевода (`ui.label("…")`, `ui.button("…")`).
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
text = '\n'.join(lines)
STR = r'"((?:[^"\\]|\\.)*)"'
known = set(re.findall(STR + r'\s*(?=\||=>)', text))
ours = []
for line in (ROOT / 'studio/i18n/ru.tsv').read_text(encoding='utf-8').split('\n'):
    if line.startswith('#') or '\t' not in line:
        continue
    src, tr = line.split('\t', 1)
    if src in known or not tr:
        continue
    known.add(src)
    ours.append(f'        "{src}" => "{tr.replace(UPSTREAM_NAME, NAME)}",')
END = '        _ => return None,\n'
if text.count(END) != 1:
    stop(U + 'i18n/ru.rs', 'наши переводы', 'не нашёл конца таблицы')
if ours:
    text = text.replace(END, '\n'.join(ours) + '\n' + END)
ru.write_text(text, encoding='utf-8')
done.append(f'+ переводы: название в {changed} строках, добавлено наших строк: {len(ours)}')
edit(U + 'i18n.rs', """pub fn set_current(ctx: &egui::Context, language: Language) {
""", """pub fn set_current(ctx: &egui::Context, language: Language) {
    *HERE.write().unwrap_or_else(std::sync::PoisonError::into_inner) = language;
""", 'надписи без перевода: язык кадра')
edit(U + 'i18n.rs', '/// The language the current frame is drawing in. `En` when unset.\n', """/// [`set_current`]'s language, for labels drawn without a `Context` at hand.
static HERE: std::sync::RwLock<Language> = std::sync::RwLock::new(Language::En);

/// A fixed label in the language of the frame.
pub fn here(text: &'static str) -> &'static str {
    let language = *HERE.read().unwrap_or_else(std::sync::PoisonError::into_inner);
    language.tr(text)
}

/// The language the current frame is drawing in. `En` when unset.
""", 'надписи без перевода: функция')


def here(m):
    return f'{m.group(1)}crate::i18n::here("{m.group(2)}")' if m.group(2) in known else m.group(0)


rust(U, r'(\bui\.(?:label|button|small_button|strong|weak|heading|collapsing|menu_button)\(|\begui::(?:RichText|Button)::new\(|\.(?:hint_text|on_hover_text|on_disabled_hover_text|prefix)\()' + STR, here, 'надписи без перевода', 100)

print('prepare.py:', NAME)
for d in done:
    print('  ', d)
