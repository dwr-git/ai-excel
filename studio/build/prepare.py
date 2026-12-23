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

# Ввод и показ чисел, дат, ошибок и логических значений — как в русском Excel: «12,5», «1 234,56», «22.12.2026», «#Н/Д».
# Исходный движок читает набранное только по-английски: русскими у него были показ дат и ДАТАЗНАЧ().
R = 'crates/core/src/parse.rs'
_r = ROOT / R
_s = _r.read_text(encoding='utf-8')
if 'pub fn parse_typed(' not in _s:
    _cut = _s.index('#[cfg(test)]\nmod ')
    _new = (ROOT / 'studio/bridge/ru_input.rs').read_text(encoding='utf-8').split('// ---\n', 1)[1].strip('\n')
    _r.write_text(_s[:_cut] + _new + '\n\n' + _s[_cut:], encoding='utf-8')
    done.append('+ ввод по-русски: разбор')
edit(R, '    parse_input_in(s, sys, &EN_US)\n}\n\n/// [`parse_input`] for what', '''    // Studio: files and dialogs hold Russian numbers and dates too.
    let parsed = parse_input_in(s, sys, &EN_US);
    if matches!(parsed.value, Value::Text(_)) && !s.starts_with('\\'') { parse_input_in(s, sys, crate::region::default_region()) } else { parsed }
}

/// [`parse_input`] for what''', 'ввод по-русски: файлы и окна')
edit(R, '    parse_numeric(s.trim(), sys, &EN_US).map(|(n, _)| n)\n', '''    // Studio: "12.5" is a number everywhere, then the region's own way ("12,5"), then the en-US one.
    let t = s.trim();
    if t.starts_with(|c: char| c.is_ascii_digit() || matches!(c, '-' | '+' | '.'))
        && let Some(n) = t.parse::<f64>().ok().filter(|n| n.is_finite())
    {
        return Some(n);
    }
    parse_numeric(t, sys, crate::region::default_region()).or_else(|| parse_numeric(t, sys, &EN_US)).map(|(n, _)| n)
''', 'ввод по-русски: числа в тексте')
edit('crates/engine/src/cmd/edit/cell.rs', 'gridcraft_core::parse::parse_input(input, wb.date_system)', 'gridcraft_core::parse::parse_typed(input, wb.date_system, wb.region)', 'ввод по-русски: ячейка')
edit('crates/engine/src/cmd/edit/cell.rs', '        Json::Number(n) => n.to_string(),\n', '        // Studio: read back in the region, where "12.5" is the 12th of May.\n        Json::Number(n) => n.to_string().replace(\'.\', &gridcraft_core::region::default_region().decimal.to_string()),\n', 'ввод по-русски: числа команд')
# Дата или сумма с форматом шире столбца — столбец расширяется сам, как в Excel, а не показывает «########».
edit('crates/engine/src/cmd/format.rs', 'fn widen_for_numbers(s: &mut Session, p: &Json) -> Result<Json> {', 'pub(crate) fn widen_for_numbers(s: &mut Session, p: &Json) -> Result<Json> {', 'ширина столбца: доступ')
edit('crates/engine/src/cmd/edit/cell.rs', '    let v = s.doc()?.wb.sheet(sheet).map(|sh| sh.value(at)).unwrap_or_default();\n    Ok(json!({"cell"', '    crate::cmd::format::widen_for_numbers(s, &json!({"sheet": sheet, "range": at.a1()}))?;\n    let v = s.doc()?.wb.sheet(sheet).map(|sh| sh.value(at)).unwrap_or_default();\n    Ok(json!({"cell"', 'ширина столбца: ввод в ячейку')
edit('crates/engine/src/cmd/edit/cell.rs', '    let d = s.doc()?;\n    let reported: Vec<Json> =\n', '    let across = rows.iter().map(|r| r.as_array().map_or(1, Vec::len)).max().unwrap_or(0);\n    if across > 0\n        && let Some(end) = start.offset(rows.len() as i64 - 1, across as i64 - 1)\n    {\n        crate::cmd::format::widen_for_numbers(s, &json!({"sheet": sheet, "range": format!("{}:{}", start.a1(), end.a1())}))?;\n    }\n    let d = s.doc()?;\n    let reported: Vec<Json> =\n', 'ширина столбца: запись таблицы')
edit('crates/engine/src/cmd/data/validation.rs', 'gridcraft_core::parse::parse_input(input, wb.date_system)', 'gridcraft_core::parse::parse_typed(input, wb.date_system, wb.region)', 'ввод по-русски: проверка данных')
Y = 'crates/engine/src/display.rs'
edit(Y, 'fn text_needs_quote_prefix(t: &str, sys: gridcraft_core::date::DateSystem) -> bool {', 'fn text_needs_quote_prefix(t: &str, sys: gridcraft_core::date::DateSystem, region: &Region) -> bool {', 'правка ячейки: апостроф')
edit(Y, 'text_needs_quote_prefix(t, wb.date_system)', 'text_needs_quote_prefix(t, wb.date_system, wb.region)', 'правка ячейки: апостроф у текста')
edit(Y, 'gridcraft_core::parse::parse_input(t, sys).value', 'gridcraft_core::parse::parse_typed(t, sys, region).value', 'правка ячейки: читается обратно')
edit(Y, 'gridcraft_core::parse::parse_input(s, wb.date_system).value', 'gridcraft_core::parse::parse_typed(s, wb.date_system, wb.region).value', 'правка ячейки: дата')
edit(Y, '    let Value::Number(n) = &cell.value else { return raw };\n    let code = ', '''    // Studio: errors, TRUE and FALSE and the decimal sign as the region writes them.
    if cell.formula.is_none() {
        match &cell.value {
            Value::Error(e) => return gridcraft_core::parse::error_name(*e, wb.region).to_string(),
            Value::Bool(b) => return gridcraft_core::parse::bool_name(*b, wb.region).to_string(),
            _ => {}
        }
    }
    let Value::Number(n) = &cell.value else { return raw };
    let raw = if cell.formula.is_none() && wb.region.decimal != '.' { raw.replace('.', &wb.region.decimal.to_string()) } else { raw };
    let code = ''', 'правка ячейки: запятая, #Н/Д, ИСТИНА')
edit(X, 'text: CellError::Num.as_str().into(), ..Formatted::default() },\n        Value::Number(n) => fmt.format_number(*n, sys, region, full).0,', 'text: gridcraft_core::parse::error_name(CellError::Num, region).into(), ..Formatted::default() },\n        Value::Number(n) => fmt.format_number(*n, sys, region, full).0,', 'показ: #ЧИСЛО!')
edit(X, 'Formatted { text: if *b { "TRUE" } else { "FALSE" }.into(), ..Formatted::default() }', 'Formatted { text: gridcraft_core::parse::bool_name(*b, region).into(), ..Formatted::default() }', 'показ: ИСТИНА и ЛОЖЬ')
edit(X, '        Value::Error(e) => Formatted { text: e.as_str().into(), ..Formatted::default() },\n        Value::Array(a) => match a.data.first() {', '        Value::Error(e) => Formatted { text: gridcraft_core::parse::error_name(*e, region).into(), ..Formatted::default() },\n        Value::Array(a) => match a.data.first() {', 'показ: ошибки')
V = 'crates/core/src/value.rs'
edit(V, '            Value::Number(n) => Ok(number_to_text(*n)),\n            Value::Bool(b) => Ok(if *b { "TRUE".into() } else { "FALSE".into() }),', '''            // Studio: `&` and the text functions see "12,5", as in Russian Excel.
            Value::Number(n) => Ok(number_to_text(*n).replace('.', &crate::region::default_region().decimal.to_string())),
            Value::Bool(b) => Ok(crate::parse::bool_name(*b, crate::region::default_region()).into()),''', 'сцепка: запятая в числах')
edit(V, '            Value::Error(e) => e.as_str().to_string(),\n            Value::Array(a) => a.data.first().map(Value::display).unwrap_or_default(),\n', '''            Value::Error(e) => e.as_str().to_string(),
            Value::Array(a) => a.data.first().map(Value::display).unwrap_or_default(),
            Value::Number(n) => number_to_text(*n),
            Value::Bool(b) => if *b { "TRUE".into() } else { "FALSE".into() },
''', 'сцепка: служебная запись прежняя')
# Регион «en-US», записанный прежними сборками сам собой, больше не мешает русскому.
G = 'crates/engine/src/lib.rs'
edit(G, 'gridcraft_core::region::find(&self.prefs.region).unwrap_or_else(gridcraft_core::region::default_region)', 'gridcraft_core::region::find(&self.prefs.region).filter(|r| r.tag != "en-US").unwrap_or_else(gridcraft_core::region::default_region)', 'регион прежних сборок')
# Денежный формат кнопкой — в рублях.
edit(G, '    #[serde(deserialize_with = "lenient_accounting_currency")]\n    pub default_accounting_currency: String,', '    #[serde(rename = "accountingCurrency", deserialize_with = "lenient_accounting_currency")]\n    pub default_accounting_currency: String,', 'рубли: настройка')
edit(G, '&["USD", "EUR", "GBP", "CHF"], "USD")', '&["RUB", "USD", "EUR", "GBP", "CHF"], "RUB")', 'рубли: список')
edit(G, 'default_accounting_currency: "USD".into(),', 'default_accounting_currency: "RUB".into(),', 'рубли: по умолчанию')
edit('crates/engine/src/cmd/format.rs', '        "EUR" => ("€", true),\n        "GBP"', '        "RUB" => ("₽", true),\n        "EUR" => ("€", true),\n        "GBP"', 'рубли: формат')
edit('crates/engine/src/cmd/view.rs', 'Some("USD" | "EUR" | "GBP" | "CHF")', 'Some("RUB" | "USD" | "EUR" | "GBP" | "CHF")', 'рубли: команда')
edit(U + 'backstage/options.rs', '                "EUR" => "EUR (€)",\n', '                "RUB" => "RUB (₽)",\n                "EUR" => "EUR (€)",\n', 'рубли: параметры')
edit(U + 'backstage/options.rs', 'in [("USD", "USD ($)"),', 'in [("RUB", "RUB (₽)"), ("USD", "USD ($)"),', 'рубли: выбор в параметрах')
_h = ROOT / U / 'ribbon/home.rs'
_s = _h.read_text(encoding='utf-8')
_line = [l for l in _s.split('\n') if l.strip().startswith('("₽ Russian",')]
_head = 'const ACCOUNTING_SYMBOLS: &[(&str, &str)] = &[\n'
if len(_line) != 1 or _s.count(_head) != 1:
    stop(U + 'ribbon/home.rs', 'рубли: первый в списке', 'список валют изменился')
if not _s.split(_head, 1)[1].startswith(_line[0]):
    _s = _s.replace(_line[0] + '\n', '').replace(_head, _head + _line[0] + '\n')
    _h.write_text(_s, encoding='utf-8')
    done.append('+ рубли: первый в списке')
# Имя, под которым страница сохранила книгу на сервере, становится именем открытой книги: следующее Ctrl+S — в тот же файл.
edit('crates/engine/src/cmd/file.rs', '        cmd!(query "file.saveBytes"',
     '        cmd!(noundo "file.rename", "Rename Workbook", [], None, "{name}", has_doc, rename),\n        cmd!(query "file.saveBytes"', 'имя после сохранения: команда')
edit('crates/engine/src/cmd/file.rs', 'fn open(s: &mut Session, p: &Json) -> Result<Json> {\n',
     '/// AI Таблицы: страница сохранила книгу под этим именем.\n'
     'fn rename(s: &mut Session, p: &Json) -> Result<Json> {\n'
     '    let name = str_param(p, "name").ok_or_else(|| bad("file.rename", "missing `name`"))?.to_string();\n'
     '    let d = s.doc_mut()?;\n'
     '    if let Some(path) = d.path.as_deref() {\n'
     '        d.path = Some(std::path::Path::new(path).with_file_name(&name).to_string_lossy().into_owned());\n'
     '    }\n'
     '    d.title = name;\n'
     '    ok()\n'
     '}\n\n'
     'fn open(s: &mut Session, p: &Json) -> Result<Json> {\n', 'имя после сохранения: действие')
# Новая книга — «Книга1».
_n = 0
for _f in ['crates/engine/src/lib.rs', U + 'app/quit.rs', U + 'app/print.rs', U + 'app/commands.rs', U + 'backstage.rs']:
    _p = ROOT / _f
    _s = _p.read_text(encoding='utf-8')
    _t = _s.replace('format!("Book{n}")', 'format!("Книга{n}")').replace('unwrap_or_else(|| "Book1".into())', 'unwrap_or_else(|| "Книга1".into())').replace('.unwrap_or("Book1")', '.unwrap_or("Книга1")')
    _n += _t != _s
    _p.write_text(_t, encoding='utf-8')
if _n != 5:
    stop('crates', 'новая книга — «Книга1»', f'поправлено файлов {_n} из 5')
done.append('+ новая книга — «Книга1»')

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
edit(U + 'theme/font_setup.rs', '    bind_cell_fallback(&mut fonts, &fallback);\n    // Default proportional', '''    bind_cell_fallback(&mut fonts, &fallback);
    // Studio: the interface in the page's Inter (crates/ui-egui/src/fonts.rs, `interface_face`).
    for (role, bold) in [(UI, false), (UI_BOLD, true)] {
        let Some(bytes) = crate::fonts::interface_face(bold) else { continue };
        let key = format!("studio-{role}");
        if let Some(chain) = fonts.families.get_mut(&FontFamily::Name(role.into())) {
            chain.insert(0, key.clone());
            fonts.font_data.insert(key, Arc::new(FontData::from_owned(bytes)));
        }
    }
    // Default proportional''', 'шрифт интерфейса — Inter')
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

# Слова общих элементов каркаса — по-русски (studio/bridge/framework_ru.rs и .tsv, одни на все наши программы).
for _e in ('rs', 'tsv'):
    shutil.copyfile(ROOT / f'studio/bridge/framework_ru.{_e}', ROOT / U / f'framework_ru.{_e}')
_c = (ROOT / 'crates/ui-egui/Cargo.toml').read_text(encoding='utf-8')
if 'craft-i18n' not in _c:
    _rev = re.search(r'^name = "craft-host"\n(?:.*\n)*?source = "git\+https://github\.com/storytold/craft-libs\?rev=([0-9a-f]{40})', (ROOT / 'Cargo.lock').read_text(encoding='utf-8'), re.M)
    if not _rev:
        stop('Cargo.lock', 'слова каркаса', 'не найдена ревизия craft-host')
    edit('crates/ui-egui/Cargo.toml', '\n[dependencies]\n', f'\n[dependencies]\ncraft-i18n = {{ git = "https://github.com/storytold/craft-libs", rev = "{_rev[1]}" }}\n', 'слова каркаса: зависимость')
edit(U + 'lib.rs', 'pub mod framework;\n', 'pub mod framework;\nmod framework_ru;\n', 'слова каркаса: модуль')
_p = ROOT / (U + 'framework.rs')
_s = _p.read_text(encoding='utf-8')
if 'framework_ru::words' in _s:
    done.append('= слова каркаса')
else:
    _s, _n = re.subn(r'Host::builder\((AppInfo \{[^{}]*\})\)', r'crate::framework_ru::words(Host::builder(\1))', _s)
    if _n != 1:
        stop(U + 'framework.rs', 'слова каркаса', f'мест: {_n}')
    _p.write_text(_s, encoding='utf-8')
    done.append('+ слова каркаса')

# === Фирменная тема внутри редактора ===

# Фирменная тема внутри редактора (studio/bridge/dwr_theme.rs, один на все наши программы): тёмная тема получает
# тёмно-синие поверхности и фиолетовый акцент панели помощника, пока на странице выбрана «Фирменная».
U = 'crates/ui-egui/src/'
shutil.copyfile(ROOT / 'studio/bridge/dwr_theme.rs', ROOT / U / 'dwr_theme.rs')
edit(U + 'lib.rs', 'pub mod theme;\n', 'pub mod theme;\npub mod dwr_theme;\n', 'фирменная тема: модуль')
PAGE_BRAND = 'eframe::web_sys::window().and_then(|w| w.document()).and_then(|d| d.document_element()).is_some_and(|e| e.class_name().split_whitespace().any(|c| c == "studio-brand"))'


def brand_tokens(path, keep=(), **kinds):
    """Метод Tokens::brand(): каждое поле-цвет перекрашивается само (auto), кроме перечисленных."""
    s = (ROOT / path).read_text(encoding='utf-8')
    body = s.split('pub struct Tokens {', 1)[1].split('\n}', 1)[0]
    fields = [l.split(':')[0].replace('pub', '').strip() for l in body.splitlines() if l.strip().startswith('pub ') and l.strip().endswith(': Color32,')]
    how = {f: k for k, fs in kinds.items() for f in fs}
    lost = [f for f in list(how) + list(keep) if f not in fields]
    if lost or len(fields) < 15:
        stop(path, 'фирменная тема: цвета', f'нет полей: {lost}, всего {len(fields)}')
    fixed = {'solid': 'crate::dwr_theme::VIOLET', 'hover': 'crate::dwr_theme::VIOLET_HOVER', 'white': 'Color32::WHITE', 'ink': 'Color32::from_rgb(0x12, 0x12, 0x34)'}
    rows = ''.join(f'            {f}: ' + (fixed.get(how.get(f)) or f'crate::dwr_theme::{how.get(f, "auto")}(self.{f})') + ',\n' for f in fields if f not in keep)
    (ROOT / path).write_text(s + f"""
impl Tokens {{
    /// Эти же цвета в фирменной теме (crate::dwr_theme).
    pub(crate) fn brand(self) -> Self {{
        Tokens {{
{rows}            ..self
        }}
    }}
}}
""", encoding='utf-8')
    done.append(f'+ фирменная тема: {len(fields)} цветов')


brand_tokens(U + 'theme.rs', keep=('grid_bg', 'gridline', 'page_break', 'cell_text', 'error_check_green', 'warning_fill', 'warning_ink', 'warning', 'on_warning', 'sheet_control_bg', 'sheet_control_border', 'sheet_control_text', 'sheet_track', 'sheet_thumb', 'sheet_control_hover', 'sheet_control_pressed', 'sheet_macro_input', 'sheet_macro_footprint', 'sheet_macro_conflict', 'sheet_macro_target', 'sheet_py_tag', 'on_sheet_py_tag', 'sheet_trace_arrow', 'sheet_trace_error', 'badge_py', 'on_badge', 'shadow'), vivid=('accent', 'accent_dark', 'header_sel_text'), soft=('accent_soft', 'header_all_bg', 'header_sel_bg'), accent=('sel_fill', 'active_row', 'sel_border', 'sheet_fill', 'sheet_focus'), ink=('on_accent',))
edit(U + 'theme.rs', '    pub fn dark() -> Tokens {\n', """    pub fn dark() -> Tokens {
        // Фирменная тема (crate::dwr_theme); посчитана один раз.
        static BRAND_TOKENS: std::sync::LazyLock<Tokens> = std::sync::LazyLock::new(|| Tokens::palette(true).brand());
        if crate::dwr_theme::on() {
            return *BRAND_TOKENS;
        }
""", 'фирменная тема: тёмная палитра')
edit(U + 'framework.rs', '        root.escape_leaves_fields = true;\n', """        root.escape_leaves_fields = true;
        if crate::dwr_theme::on()
            && let Some(def) = crate::dwr_theme::theme("craft.pro")
        {
            root = root.library_theme(def);
        }
""", 'фирменная тема: корень')
edit(W + 'web.rs', '        self.app.raw_input_hook(ctx, raw);\n        self.app.before_input(ctx);\n', '        if gridcraft_ui_egui::dwr_theme::set(' + PAGE_BRAND + ') {\n            gridcraft_ui_egui::theme::apply(ctx, ctx.theme() == egui::Theme::Dark);\n            ctx.request_repaint();\n        }\n        self.app.raw_input_hook(ctx, raw);\n        self.app.before_input(ctx);\n', 'фирменная тема: со страницы')
edit(U + 'theme.rs', '        ctx.set_visuals_of(theme, v);\n', '        crate::dwr_theme::visuals(&mut v);\n        ctx.set_visuals_of(theme, v);\n', 'фирменная тема: заголовки окон')

print('prepare.py:', NAME)
for d in done:
    print('  ', d)
