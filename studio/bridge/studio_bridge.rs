//! AI Таблицы: what the page hands the editor besides workbooks. Our file (studio/bridge/studio_bridge.rs), copied into
//! `apps/gridcraft-web/src/` by `studio/build/prepare.py`; the upstream sources stay untouched.
//!
//! Installs `window.__aiexcelNative` for the assistant panel (`studio/web/studio.js`):
//! - `addFont(name, bytes)` adds a font file for this visit (the organisation's fonts, the metric twins of Microsoft's,
//!   the computer's own); returns the families it brought, one per line, or an empty string.

use wasm_bindgen::{JsCast as _, JsValue, closure::Closure};

/// The largest font file taken from the page.
const MAX_FONT_BYTES: u32 = 64 << 20;

/// Installs `window.__aiexcelNative`.
pub fn install(ctx: egui::Context) {
    let Some(window) = web_sys::window() else { return };
    let add_font = Closure::<dyn FnMut(String, js_sys::Uint8Array) -> String>::new(move |name: String, bytes: js_sys::Uint8Array| {
        if bytes.length() == 0 || bytes.length() > MAX_FONT_BYTES {
            return String::new();
        }
        match gridcraft_ui_egui::fonts::add_font(&name, bytes.to_vec()) {
            Ok(families) => {
                ctx.request_repaint();
                families.join("\n")
            }
            Err(e) => {
                log::info!("font {name}: {e}");
                String::new()
            }
        }
    });
    let api = js_sys::Object::new();
    let _ = js_sys::Reflect::set(&api, &JsValue::from_str("addFont"), add_font.as_ref().unchecked_ref());
    let _ = js_sys::Reflect::set(&window, &JsValue::from_str("__aiexcelNative"), &api);
    // The page lives as long as the app: the closure is never dropped.
    add_font.forget();
}
