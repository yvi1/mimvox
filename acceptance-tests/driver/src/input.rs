//! What the user does: keys, clicks, hovering, buttons and the clipboard, as input to the runtime.
//!
//! A letter is named by its byte range in the stored text; the point to click comes from where the runtime's own
//! hit test puts the boundary after it, so a drawn accent moves the click with it.

use rune::{Key, KeyEvent, Mods, PhysicalInput, PhysicalKeyCode};
use serde_json::{Value, json};

use crate::session::{Driver, index};

/// The Speak text box's key.
pub const FIELD: &str = "speak-text";
const POINT_STEP: f32 = 0.5;
/// How far along a letter a click lands: well inside its left half.
const LETTER_PART: f32 = 0.3;
/// Frames between the two clicks of a double-click stay inside the multi-click time.
const CLICK_GAP: f64 = 0.05;
const TOOLTIP_WAIT_FRAMES: usize = 15;

impl Driver {
    pub fn input(&mut self, name: &str, command: &Value) -> Result<Option<Value>, String> {
        match name {
            "key" => self.key(command)?,
            "physical" => self.physical(command)?,
            "type" => {
                let text = command["text"].as_str().ok_or("type needs \"text\"")?;
                for c in text.chars() {
                    let event = KeyEvent { key: Key::Text(c.to_string()), mods: Mods::default() };
                    self.rt.key(event);
                    self.rt.frame(0.0);
                }
            }
            "click" => self.click_letter(command)?,
            "press" => {
                let key = command["key"].as_str().ok_or("press needs \"key\"")?;
                self.rt.try_click(key).map_err(|e| format!("cannot press {key:?}: {e}"))?;
            }
            "hover" => {
                // Rune draws a tooltip in the window, not in the element tree: what it says is the element's `help`.
                let key = command["key"].as_str().ok_or("hover needs \"key\"")?;
                let (x, y) = self.rt.find(key).ok_or_else(|| format!("no element {key:?} to point at"))?;
                self.rt.pointer_move(x, y);
                for _ in 0..TOOLTIP_WAIT_FRAMES {
                    self.rt.frame(0.1);
                }
            }
            "insert_mark" => {
                let mark = command["mark"].as_str().ok_or("insert_mark needs \"mark\"")?;
                let item = format!("speak-mark-{mark}");
                if self.element(&item).is_none() {
                    self.rt.try_click("speak-marks").map_err(|e| format!("cannot open Marks: {e}"))?;
                }
                let element = self.element(&item).ok_or_else(|| format!("Marks has no item {mark:?}"))?;
                if !element.focusable {
                    return Err(format!("the item {mark:?} of Marks is greyed out"));
                }
                self.rt.try_click(&item).map_err(|e| format!("cannot press {item:?}: {e}"))?;
            }
            "open_guide" => {
                if self.element("speak-marks-guide").is_none() {
                    self.rt.try_click("speak-marks").map_err(|e| format!("cannot open Marks: {e}"))?;
                }
                self.rt.try_click("speak-marks-guide").map_err(|e| format!("cannot open the guide: {e}"))?;
            }
            "generate" => {
                self.rt.try_click("generate").map_err(|e| format!("cannot press Generate: {e}"))?;
                self.engine.wait_for_speech(&mut self.rt)?;
            }
            _ => return Ok(None),
        }
        self.settle()?;
        Ok(Some(json!({ "ok": true })))
    }

    pub fn set_focus(&mut self, on: bool) -> Result<(), String> {
        if on {
            self.rt.update(|s, _| s.speak.text.focused = true);
        } else {
            // A click on plain content leaves the text box and puts the keyboard focus nowhere in it.
            self.rt.try_click("text-panel-title").map_err(|e| format!("cannot click outside the text box: {e}"))?;
        }
        self.settle()
    }

    fn key(&mut self, command: &Value) -> Result<(), String> {
        let mods = mods(command)?;
        let key = if let Some(text) = command["text"].as_str() {
            Key::Text(text.to_owned())
        } else if let Some(c) = command["command"].as_str() {
            Key::Command(single(c)?)
        } else if let Some(name) = command["named"].as_str() {
            named(name)?
        } else {
            return Err("key needs \"text\", \"command\" or \"named\"".into());
        };
        let event = KeyEvent { key: key.clone(), mods };
        match command["physical"].as_str() {
            Some(code) => {
                // The character of the key with no modifier on the layout, as a window reports it.
                let base = match (command["base"].as_str(), &key) {
                    (Some(base), _) => Some(single(base)?),
                    (None, Key::Command(c)) => Some(*c),
                    (None, Key::Text(t)) => t.chars().next(),
                    _ => None,
                };
                self.rt.key_with(event, physical_key(code)?, base);
            }
            None => self.rt.key(event),
        }
        Ok(())
    }

    /// A physical press and its release with no logical event, as a dead key leaves it.
    fn physical(&mut self, command: &Value) -> Result<(), String> {
        let (key, mods) = (physical_key(command["key"].as_str().ok_or("physical needs \"key\"")?)?, mods(command)?);
        for pressed in [true, false] {
            self.rt.physical_input(PhysicalInput::Key {
                key,
                mods,
                pressed,
                repeat: false,
                text: None,
                consumed_mods: Mods::default(),
            });
        }
        Ok(())
    }

    fn click_letter(&mut self, command: &Value) -> Result<(), String> {
        let (start, end) = (index(command, "start")?, index(command, "end")?);
        let clicks = command["clicks"].as_u64().unwrap_or(1);
        let held = mods(command)?;
        // The text is laid out and the hit test reads the last frame.
        self.rt.frame(0.0);
        let (x, y) = self.letter_point(start, end)?;
        self.rt.pointer_move(x, y);
        self.rt.frame(0.0);
        if held != Mods::default() {
            self.rt.physical_input(PhysicalInput::Modifiers(held));
        }
        for _ in 0..clicks {
            self.rt.pointer_down(x, y);
            self.rt.frame(0.0);
            self.rt.pointer_up(x, y);
            self.rt.frame(CLICK_GAP);
        }
        if held != Mods::default() {
            self.rt.physical_input(PhysicalInput::Modifiers(Mods::default()));
        }
        Ok(())
    }

    /// A point in the left part of the letter at `start..end`, so that a click puts the caret before it. A caret
    /// boundary owns the stretch of points nearest to it, so a boundary's edge is the middle of its stretch, and the
    /// first point whose nearest boundary is at or after one is where that stretch begins.
    fn letter_point(&self, start: usize, end: usize) -> Result<(f32, f32), String> {
        let text = &self.rt.state.speak.text.text;
        if start >= end || end > text.len() || !text.is_char_boundary(start) || !text.is_char_boundary(end) {
            return Err(format!("{start}..{end} is no letter of the text of {} bytes", text.len()));
        }
        let line = self.rt.text_line(FIELD, start).ok_or("the text box draws no line there")?;
        let [x0, top, width, height] = line.rect;
        let y = top + height / 2.0;
        let (mut from_start, mut from_end, mut after_end) = (None, None, None);
        let mut x = x0;
        while x <= x0 + width + POINT_STEP {
            if let Some(hit) = self.rt.text_offset_at(FIELD, x, y) {
                if hit >= start {
                    from_start.get_or_insert(x);
                }
                if hit >= end {
                    from_end.get_or_insert(x);
                }
                if hit > end {
                    after_end.get_or_insert(x);
                    break;
                }
            }
            x += POINT_STEP;
        }
        let from_end = from_end.ok_or_else(|| format!("no point of the text box is at byte {end}"))?;
        let left = match from_start {
            Some(first) if first > x0 => (first + from_end) / 2.0,
            _ => x0,
        };
        let right = after_end.map_or(x0 + width, |next| (from_end + next) / 2.0);
        Ok((left + (right - left) * LETTER_PART, y))
    }
}

/// The modifiers of a command. `primary` is the platform's shortcut modifier: the runtime's `cmd`, which is Ctrl off
/// macOS and ⌘ on it; `ctrl` is the Control key itself.
fn mods(command: &Value) -> Result<Mods, String> {
    let mut mods = Mods::default();
    for name in command["mods"].as_array().into_iter().flatten() {
        match name.as_str() {
            Some("primary") => mods.cmd = true,
            Some("shift") => mods.shift = true,
            Some("alt") => mods.alt = true,
            Some("ctrl") => mods.ctrl = true,
            Some("logo") => mods.logo = true,
            other => return Err(format!("no modifier {other:?}")),
        }
    }
    Ok(mods)
}

fn single(text: &str) -> Result<char, String> {
    let mut chars = text.chars();
    match (chars.next(), chars.next()) {
        (Some(c), None) => Ok(c),
        _ => Err(format!("{text:?} is not one character")),
    }
}

fn named(name: &str) -> Result<Key, String> {
    Ok(match name {
        "Enter" => Key::Enter,
        "Backspace" => Key::Backspace,
        "Delete" => Key::Delete,
        "Left" => Key::Left,
        "Right" => Key::Right,
        "Up" => Key::Up,
        "Down" => Key::Down,
        "Home" => Key::Home,
        "End" => Key::End,
        "Escape" => Key::Escape,
        "Tab" => Key::Tab,
        other => return Err(format!("no named key {other:?}")),
    })
}

/// The keys a layout table or a shortcut names; a code of the `KeyCode` enum by its name.
fn physical_key(name: &str) -> Result<PhysicalKeyCode, String> {
    use PhysicalKeyCode as K;
    let letters = [
        K::KeyA,
        K::KeyB,
        K::KeyC,
        K::KeyD,
        K::KeyE,
        K::KeyF,
        K::KeyG,
        K::KeyH,
        K::KeyI,
        K::KeyJ,
        K::KeyK,
        K::KeyL,
        K::KeyM,
        K::KeyN,
        K::KeyO,
        K::KeyP,
        K::KeyQ,
        K::KeyR,
        K::KeyS,
        K::KeyT,
        K::KeyU,
        K::KeyV,
        K::KeyW,
        K::KeyX,
        K::KeyY,
        K::KeyZ,
    ];
    let digits =
        [K::Digit0, K::Digit1, K::Digit2, K::Digit3, K::Digit4, K::Digit5, K::Digit6, K::Digit7, K::Digit8, K::Digit9];
    if let Some(letter) = name.strip_prefix("Key").and_then(|l| l.bytes().next()).filter(|_| name.len() == 4) {
        if letter.is_ascii_uppercase() {
            return Ok(letters[(letter - b'A') as usize]);
        }
    }
    if let Some(digit) = name.strip_prefix("Digit").and_then(|d| d.bytes().next()).filter(|_| name.len() == 6) {
        if digit.is_ascii_digit() {
            return Ok(digits[(digit - b'0') as usize]);
        }
    }
    Ok(match name {
        "Quote" => K::Quote,
        "Backquote" => K::Backquote,
        "Semicolon" => K::Semicolon,
        "Comma" => K::Comma,
        "Period" => K::Period,
        "Slash" => K::Slash,
        "Backslash" => K::Backslash,
        "Minus" => K::Minus,
        "Equal" => K::Equal,
        "BracketLeft" => K::BracketLeft,
        "BracketRight" => K::BracketRight,
        "Space" => K::Space,
        "Enter" => K::Enter,
        "Tab" => K::Tab,
        "Backspace" => K::Backspace,
        "Delete" => K::Delete,
        "ArrowLeft" => K::ArrowLeft,
        "ArrowRight" => K::ArrowRight,
        "ArrowUp" => K::ArrowUp,
        "ArrowDown" => K::ArrowDown,
        "Home" => K::Home,
        "End" => K::End,
        "Escape" => K::Escape,
        other => return Err(format!("no physical key {other:?}")),
    })
}
