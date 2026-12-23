//! What the user sees: the text box, the caret, the buttons and captions, the clipboard and the files and requests
//! behind them.

use std::collections::HashMap;
use std::time::{Duration, Instant};

use rune::ElementInfo;
use serde_json::{Value, json};

use crate::input::FIELD;
use crate::session::{Driver, VIEWPORT};

/// How long the background write of `speak-text.txt` may take.
const FILE_WAIT: Duration = Duration::from_secs(5);

impl Driver {
    pub fn observe(&mut self, name: &str, command: &Value) -> Result<Option<Value>, String> {
        Ok(Some(match name {
            "observe" => self.text_box(),
            "elements" => {
                let within = command["within"].as_str();
                json!({ "ok": true, "elements": self.elements(within) })
            }
            "tooltip" => json!({ "ok": true, "text": self.rt.help_tooltip().map(|(text, _)| text) }),
            "drawn_texts" => json!({ "ok": true, "texts": self.drawn_texts() }),
            "accessibility" => json!({ "ok": true, "tree": self.rt.accessibility_json() }),
            "clipboard" => json!({ "ok": true, "text": self.clipboard.text().map(|t| t.to_string()) }),
            "window_key" => json!({ "ok": true, "window_key": crate::session::last_window_key().map(|k| json!({
                "key": k.key, "physical_key": k.physical, "event_mods": mod_names(k.event), "held_mods": mod_names(k.held),
            })) }),
            "speak_text_file" => self.speak_text_file()?,
            "engine_requests" => {
                self.engine.sync(&mut self.rt)?;
                json!({ "ok": true, "requests": self.engine.requests() })
            }
            _ => return Ok(None),
        }))
    }

    /// The text box as the user has it. The drawn text is the runtime's text fit, never `TextEdit::display()`.
    fn text_box(&self) -> Value {
        let text = &self.rt.state.speak.text;
        let field = self.element(FIELD);
        let (start, end) = match field.as_ref().and_then(|f| f.edit_range) {
            Some([anchor, focus]) => (anchor, focus),
            None => {
                let (start, end) = text.range();
                (start, end)
            }
        };
        json!({
            "ok": true,
            "stored_text": text.text,
            "drawn_text": self.drawn_text(),
            "selection": { "start": start, "end": end },
            "focused": field.is_some_and(|f| f.focused),
        })
    }

    /// Every text the window draws, from the runtime's text fits, with its whole size, the box it draws in and what
    /// the clips and the window leave in view. Rects are `[x0, y0, x1, y1]` in window points.
    fn drawn_texts(&self) -> Vec<Value> {
        let (width, height) = VIEWPORT;
        // A fit's own boxes are where the layout put the text, before any scrolling; the element's rect is where it is.
        let elements = self.rt.elements();
        let placed: HashMap<&str, &ElementInfo> = elements.iter().map(|e| (e.path.as_str(), e)).collect();
        self.rt
            .text_fits()
            .into_iter()
            .filter_map(|fit| {
                let element = placed.get(fit.path.as_str())?;
                let ([x, y, w, h], [left, top, right, bottom]) = (element.rect, element.inset);
                let [x0, y0, x1, y1] = fit.clip;
                Some(json!({
                    "path": fit.path, "text": fit.text, "elided": fit.elided, "ink": fit.ink,
                    "box": [x + left, y + top, x + w - right, y + h - bottom],
                    "clip": [x0.max(0.0), y0.max(0.0), x1.min(width), y1.min(height)],
                }))
            })
            .collect()
    }

    /// The live element with this key.
    pub fn element(&self, key: &str) -> Option<ElementInfo> {
        self.rt.elements().into_iter().find(|e| !e.exiting && e.key.as_deref() == Some(key))
    }

    /// The live elements at or under the one with key `within`, or all of them, as the user could see or reach them.
    fn elements(&self, within: Option<&str>) -> Vec<Value> {
        // `ElementInfo` has no disabled state; the accessibility tree has what a screen reader is told.
        let mut disabled = HashMap::new();
        disabled_by_key(&self.rt.accessibility_json(), &mut disabled);
        self.rt
            .elements()
            .into_iter()
            .filter(|e| !e.exiting && within.is_none_or(|key| e.path.split('/').any(|part| part == key)))
            .map(|e| {
                json!({
                    "key": e.key, "path": e.path, "role": e.role, "label": e.label, "help": e.help, "text": e.text,
                    "focusable": e.focusable, "focused": e.focused, "inert": e.inert, "opacity": e.opacity * e.layer_opacity,
                    "rect": e.rect, "visible": e.visible,
                    "disabled": e.key.as_deref().and_then(|key| disabled.get(key)),
                })
            })
            .collect()
    }

    /// `speak-text.txt` once the app has written what the text box holds, or what it holds after a bounded wait.
    fn speak_text_file(&mut self) -> Result<Value, String> {
        let path = self.isolated.data_dir().join("speak-text.txt");
        let wanted = self.rt.state.speak.text.text.clone();
        let deadline = Instant::now() + FILE_WAIT;
        loop {
            let found = std::fs::read_to_string(&path).ok();
            let done = found.as_deref().unwrap_or("") == wanted;
            if done || Instant::now() > deadline {
                return Ok(json!({ "ok": true, "text": found, "settled": done }));
            }
            std::thread::sleep(Duration::from_millis(20));
        }
    }
}

fn disabled_by_key(node: &Value, found: &mut HashMap<String, bool>) {
    if let Some(key) = node["key"].as_str() {
        let states = node["states"].as_array();
        found.insert(key.to_owned(), states.is_some_and(|all| all.iter().any(|state| state == "disabled")));
    }
    for child in node["children"].as_array().into_iter().flatten() {
        disabled_by_key(child, found);
    }
}

fn mod_names(mods: rune::Mods) -> Vec<&'static str> {
    let named = [(mods.cmd, "cmd"), (mods.ctrl, "ctrl"), (mods.logo, "logo"), (mods.shift, "shift"), (mods.alt, "alt")];
    named.into_iter().filter(|(on, _)| *on).map(|(_, name)| name).collect()
}
