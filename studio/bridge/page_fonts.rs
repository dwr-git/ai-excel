//! AI Таблицы: fonts the page hands over. Everything below the line replaces the browser's `read_font` in
//! `crates/ui-egui/src/fonts.rs` (studio/build/prepare.py).
// ---
#[cfg(target_arch = "wasm32")]
pub(crate) fn read_font(path: &std::path::Path) -> Option<Vec<u8>> {
    let held = PAGE_FONTS.lock().unwrap_or_else(std::sync::PoisonError::into_inner);
    held.files.get(path).map(|bytes| bytes.to_vec())
}

/// The font files the page handed over ([`add_font`]) and the catalog of their faces.
struct PageFonts {
    files: std::collections::BTreeMap<PathBuf, Box<[u8]>>,
    faces: &'static [Face],
    added: bool,
}

static PAGE_FONTS: std::sync::Mutex<PageFonts> =
    std::sync::Mutex::new(PageFonts { files: std::collections::BTreeMap::new(), faces: &[], added: false });

/// The most fonts the page may add.
const MAX_PAGE_FONTS: usize = 1000;

/// Microsoft's families drawn with an open font of the same widths (or close to them) while the real one isn't there.
const TWINS: &[(&str, &[&str])] = &[
    ("Carlito", &["Calibri", "Calibri Light", "Aptos", "Aptos Narrow", "Candara"]),
    ("Caladea", &["Cambria"]),
    ("Liberation Sans", &["Arial", "Helvetica", "Helvetica Neue", "Segoe UI", "Tahoma", "Verdana", "Trebuchet MS", "Arial Cyr"]),
    ("Liberation Serif", &["Times New Roman", "Times New Roman Cyr", "Georgia", "Garamond"]),
    ("Liberation Mono", &["Courier New", "Consolas", "Courier New Cyr"]),
];

/// The catalog of the page's fonts.
fn page_faces() -> &'static [Face] {
    PAGE_FONTS.lock().unwrap_or_else(std::sync::PoisonError::into_inner).faces
}

/// Adds a font file the page has; cells use it from the next frame. Returns the families it brought (none when the same
/// file name was added before).
pub fn add_font(name: &str, bytes: Vec<u8>) -> Result<Vec<String>, String> {
    if !crate::theme::font_parses(&bytes, 0) {
        return Err("not a font file this app can read".into());
    }
    let path = PathBuf::from(format!("page/{name}"));
    let mut fonts = PAGE_FONTS.lock().unwrap_or_else(std::sync::PoisonError::into_inner);
    if fonts.files.contains_key(&path) {
        return Ok(Vec::new());
    }
    if fonts.files.len() >= MAX_PAGE_FONTS {
        return Err("too many fonts".into());
    }
    let mut families: Vec<String> = Vec::new();
    let mut faces: Vec<Face> = fonts.faces.to_vec();
    for (index, family, mut names, style) in file_faces(&bytes) {
        if let Some((_, twins)) = TWINS.iter().find(|(twin, _)| family.eq_ignore_ascii_case(twin)) {
            names.extend(twins.iter().map(|t| t.to_string()));
        }
        if !families.contains(&family) {
            families.push(family.clone());
        }
        faces.push(Face { family, names, path: path.clone(), index, weight: style_weight(&style), italic: style_italic(&style) });
    }
    if families.is_empty() {
        return Err("the font has no family name".into());
    }
    // Readers keep `&'static` catalogs; a page adds a few dozen fonts per visit, so the old lists stay in memory.
    fonts.faces = Box::leak(faces.into_boxed_slice());
    fonts.files.insert(path, bytes.into_boxed_slice());
    fonts.added = true;
    Ok(families)
}

/// Whether [`add_font`] added a font since the last call.
pub fn take_added() -> bool {
    std::mem::take(&mut PAGE_FONTS.lock().unwrap_or_else(std::sync::PoisonError::into_inner).added)
}

/// The page's Inter (Regular or SemiBold/Bold) for the interface: the browser build has no system fonts, and egui's own
/// face draws Cyrillic thin and uneven.
pub(crate) fn interface_face(bold: bool) -> Option<Vec<u8>> {
    let held = PAGE_FONTS.lock().unwrap_or_else(std::sync::PoisonError::into_inner);
    let wanted = if bold { 600.0..=700.0 } else { 400.0..=400.0 };
    let face = held.faces.iter().find(|f| f.family == "Inter" && !f.italic && f.index == 0 && wanted.contains(&f.weight))?;
    held.files.get(&face.path).map(|bytes| bytes.to_vec())
}
