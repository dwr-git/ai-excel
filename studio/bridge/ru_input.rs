//! AI Таблицы: ввод и показ значений, как в русском Excel. Всё ниже черты дописывается в `crates/core/src/parse.rs`
//! (studio/build/prepare.py).
// ---

/// Studio: the names Russian Excel shows for errors.
pub const RUSSIAN_ERRORS: [(CellError, &str); 10] = [
    (CellError::Null, "#ПУСТО!"),
    (CellError::Div0, "#ДЕЛ/0!"),
    (CellError::Value, "#ЗНАЧ!"),
    (CellError::Ref, "#ССЫЛКА!"),
    (CellError::Name, "#ИМЯ?"),
    (CellError::Num, "#ЧИСЛО!"),
    (CellError::NA, "#Н/Д"),
    (CellError::GettingData, "#ОЖИДАНИЕ_ДАННЫХ"),
    (CellError::Spill, "#ПЕРЕНОС!"),
    (CellError::Calc, "#ВЫЧИСЛ!"),
];

/// Studio: how an error reads in `region`.
pub fn error_name(e: CellError, region: &Region) -> &'static str {
    let russian = || RUSSIAN_ERRORS.iter().find(|(known, _)| known.as_str() == e.as_str()).map(|(_, name)| *name);
    if region.tag == "ru-RU" { russian().unwrap_or(e.as_str()) } else { e.as_str() }
}

/// Studio: how TRUE and FALSE read in `region`.
pub fn bool_name(b: bool, region: &Region) -> &'static str {
    match (region.tag == "ru-RU", b) {
        (true, true) => "ИСТИНА",
        (true, false) => "ЛОЖЬ",
        (false, true) => "TRUE",
        (false, false) => "FALSE",
    }
}

/// Studio: what a person types into a cell of a workbook in `region`: that region's way first (`12,5`, `22.12.2026`,
/// `ИСТИНА`, `#Н/Д`), and what it doesn't know the en-US way (`1,234.56`).
pub fn parse_typed(s: &str, sys: DateSystem, region: &Region) -> Parsed {
    let t = s.trim();
    if region.tag == "ru-RU" {
        if let Some(b) = [true, false].into_iter().find(|b| t.to_uppercase() == bool_name(*b, region)) {
            return Parsed { value: Value::Bool(b), format: None };
        }
        if let Some((e, _)) = RUSSIAN_ERRORS.iter().find(|(_, name)| t.to_uppercase() == *name) {
            return Parsed { value: Value::Error(*e), format: None };
        }
    }
    let parsed = parse_input_in(s, sys, region);
    if matches!(parsed.value, Value::Text(_)) && !s.starts_with('\'') { parse_input_in(s, sys, &EN_US) } else { parsed }
}
