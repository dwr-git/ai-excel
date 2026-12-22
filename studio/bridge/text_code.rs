//! AI Таблицы: format codes as Russian Excel writes them inside TEXT(). Everything below the line goes into
//! `crates/numfmt/src/lib.rs` (studio/build/prepare.py).
// ---
/// A `TEXT()` format code as Russian Excel writes it (`ДД.ММ.ГГГГ`, `# ##0,00`, `Основной`) in the syntax of files; a
/// code in that syntax already stays as it is. Quoted and escaped text is left alone.
fn russian_code(code: &str) -> String {
    let latin = |c: char| match c {
        'Д' | 'д' => Some('d'),
        'М' | 'м' => Some('m'),
        'Г' | 'г' => Some('y'),
        'Ч' | 'ч' => Some('h'),
        'С' | 'с' => Some('s'),
        _ => None,
    };
    let digit = |c: char| matches!(c, '0' | '#' | '?');
    let cs: Vec<char> = code.chars().collect();
    let cyrillic = |c: Option<&char>| c.is_some_and(|c| ('\u{400}'..='\u{4ff}').contains(c));
    // A point between digit places means the code is in the files' syntax: its commas group thousands.
    let point = cs.windows(2).any(|w| matches!(w, [a, '.'] if digit(*a)) || matches!(w, ['.', b] if digit(*b)));
    let mut out = String::with_capacity(code.len());
    let mut quoted = false;
    let mut i = 0;
    while let Some(&c) = cs.get(i) {
        let before = i.checked_sub(1).and_then(|k| cs.get(k)).copied();
        let after = cs.get(i + 1).copied();
        if c == '"' {
            quoted = !quoted;
            out.push(c);
        } else if quoted {
            out.push(c);
        } else if c == '\\' || c == '_' || c == '*' {
            out.push(c);
            if let Some(n) = after {
                out.push(n);
                i += 1;
            }
        } else if let Some(l) = latin(c) {
            // A run of one date letter standing by itself; letters inside a word (`руб`, `шт`, `год`) stay text.
            let end = cs.iter().skip(i).take_while(|x| latin(**x) == Some(l)).count() + i;
            let alone = !cyrillic(before.as_ref()) && !cyrillic(cs.get(end));
            for x in cs.iter().take(end).skip(i) {
                out.push(if alone { l } else { *x });
            }
            i = end;
            continue;
        } else if !point && c == ',' && before.is_some_and(digit) && after.is_some_and(digit) {
            // `0,00` is a decimal comma; `#,##0` groups thousands.
            let places = cs.iter().skip(i + 1).take_while(|x| digit(**x)).collect::<Vec<_>>();
            let groups = places.len() == 3 && matches!(places.as_slice(), ['#', '#', '0'] | ['#', '#', '#']);
            out.push(if groups { ',' } else { '.' });
        } else if !point && matches!(c, ' ' | '\u{a0}') && before == Some('#') && after.is_some_and(digit) {
            out.push(',');
        } else {
            out.push(c);
        }
        i += 1;
    }
    if out.trim() == "Основной" { "General".into() } else { out }
}
