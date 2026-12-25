//! One driver process: a Speak view in the headless runtime and the loop over its JSON commands.
//!
//! Every command answers with one JSON object, `{"ok": true, ...}` or `{"ok": false, "error": ...}`, after the app has
//! settled (`Driver::settle`). `support/app_driver.py` is the client; it lists the commands and what they answer.

use std::cell::RefCell;
use std::io::{BufRead, Write};

use rune::clipboard::MemoryClipboard;
use rune::runtime::{Env, Runtime};
use rune::text::TextSystem;
use rune::{KeyEvent, Mods, TextEdit, Tx};
use serde_json::{Value, json};

use crate::fake_engine::{self as engine_host, Engine};
use crate::isolation::{Isolated, isolate};
use crate::state::{AppState, Platform};

pub const VIEWPORT: (f32, f32) = (1320.0, 820.0);

pub struct Driver {
    pub rt: Runtime<AppState>,
    pub engine: Engine,
    pub clipboard: MemoryClipboard,
    pub isolated: Isolated,
}

thread_local! {
    static LAST_WINDOW_KEY: RefCell<Option<WindowKey>> = const { RefCell::new(None) };
}

/// The last key that reached the window's handler: what the app's own code sees of a gesture.
#[derive(Clone)]
pub struct WindowKey {
    pub key: String,
    /// The code of the physical key behind it, as `Tx::physical_key` gives it to a handler.
    pub physical: Option<String>,
    /// The modifiers of the logical event.
    pub event: Mods,
    /// The modifiers held when the handler ran, as `Tx::mods` gives them to a handler.
    pub held: Mods,
}

/// The desktop app's `on_key`, noting the key on its way.
fn window_key(s: &mut AppState, ev: &KeyEvent, tx: &mut Tx) -> bool {
    let physical = tx.physical_key().map(|code| format!("{code:?}"));
    let key = WindowKey { key: format!("{:?}", ev.key), physical, event: ev.mods, held: tx.mods() };
    LAST_WINDOW_KEY.with(|last| *last.borrow_mut() = Some(key));
    crate::ui::on_key(s, ev, tx)
}

pub fn last_window_key() -> Option<WindowKey> {
    LAST_WINDOW_KEY.with(|last| last.borrow().clone())
}

/// Errors return through here rather than end the process, so that dropping `Isolated` removes the run's folder.
pub fn run() -> Result<(), String> {
    let isolated = isolate()?;
    crate::i18n::use_saved();
    let mut state = AppState::default();
    crate::ui::speak::scene_idle(&mut state);
    let text = TextSystem::new(&[crate::NOTO_REGULAR, crate::NOTO_BOLD], ("Noto Sans", "Noto Sans"));
    let mut rt = Runtime::with_text(state, crate::ui::view, VIEWPORT, Env::new(true, 1.0), text);
    // The window's own keys, which the desktop app hands the runtime as `AppSpec::on_key`. They act on the state only:
    // no audio player is open here and Record's keys act on its own screen.
    rt.on_key = Some(window_key);
    // Its own clipboard: a paste or copy never reaches the system's.
    let clipboard = rune::clipboard::memory();
    rt.use_clipboard(&clipboard);
    let engine = engine_host::start(&mut rt, &isolated)?;
    let mut driver = Driver { rt, engine, clipboard, isolated };
    // The model that the fake engine lists is the chosen one, so its marks are the ones that are read.
    driver.rt.update(|s, _| s.speak.model = engine_host::MODEL.into());
    // The app's first settle reads the saved text; later ones write it.
    driver.settle()?;
    driver.reply(json!({ "ready": true, "data_dir": driver.isolated.data_dir() }));
    for line in std::io::stdin().lock().lines() {
        let Ok(line) = line else { break };
        if line.trim().is_empty() {
            continue;
        }
        let answer = match serde_json::from_str::<Value>(&line) {
            Ok(command) if command["cmd"] == "quit" => break,
            Ok(command) => driver.command(&command),
            Err(e) => Err(format!("not JSON: {e}")),
        };
        driver.reply(answer.unwrap_or_else(|error| json!({ "ok": false, "error": error })));
    }
    Ok(())
}

impl Driver {
    fn reply(&self, value: Value) {
        let mut out = std::io::stdout().lock();
        let _ = writeln!(out, "{value}");
        let _ = out.flush();
    }

    /// What `shell::settle` runs for the Speak screen, then what the fake engine answered to what that asked. The rest
    /// of `shell::settle` starts audio, the engine, the API server and the update check. The runtime applies queued
    /// input in a frame, so the frames run first and the app settles on what the input did.
    pub fn settle(&mut self) -> Result<(), String> {
        self.frames();
        for _ in 0..8 {
            // `|`, not `||`: the queue starts what Generate added even when Speak changed something.
            self.rt.update_if(|s, _| crate::ui::speak::settle(s) | crate::ui::queue::settle(s));
            self.engine.sync(&mut self.rt)?;
            self.frames();
            if !self.engine.take_delivered() {
                return Ok(());
            }
        }
        Err("the app keeps asking the engine".into())
    }

    pub fn frames(&mut self) {
        self.rt.frame(0.0);
        for _ in 0..40 {
            if !self.rt.frame(0.1) {
                break;
            }
        }
    }

    /// What the Speak text box draws, from the runtime's text fits and never from the state's `TextEdit::display()`.
    pub fn drawn_text(&self) -> Option<String> {
        let fits = self.rt.text_fits();
        let fit = fits.into_iter().find(|fit| fit.editable && fit.path.ends_with("/speak-text"));
        // An empty text box draws only its placeholder, which is no text fit of the field.
        fit.map(|fit| fit.text).or_else(|| self.element("speak-text").map(|_| String::new()))
    }

    fn command(&mut self, command: &Value) -> Result<Value, String> {
        let name = command["cmd"].as_str().ok_or("no \"cmd\"")?;
        let answer = match self.setup(name, command)? {
            Some(answer) => answer,
            None => match self.input(name, command)? {
                Some(answer) => answer,
                None => self.observe(name, command)?.ok_or_else(|| format!("unknown command {name:?}"))?,
            },
        };
        Ok(answer)
    }

    /// Commands that put the app in the state a scenario starts from.
    fn setup(&mut self, name: &str, command: &Value) -> Result<Option<Value>, String> {
        match name {
            "set_text" => {
                let text = command["text"].as_str().ok_or("set_text needs \"text\"")?;
                self.rt.update(|s, _| {
                    let focused = s.speak.text.focused;
                    s.speak.text = TextEdit::new(text);
                    s.speak.text.focused = focused;
                });
                self.settle()?;
            }
            "set_language" => {
                let code = command["code"].as_str().ok_or("set_language needs \"code\"")?;
                self.rt.update(|s, _| crate::ui::speak::set_language(s, code));
                self.settle()?;
            }
            "set_exact_stress" => {
                let on = command["on"].as_bool().ok_or("set_exact_stress needs \"on\"")?;
                self.rt.update(|s, _| s.speak.exact_stress = on);
                self.settle()?;
            }
            "set_mode" => {
                let book = match command["mode"].as_str() {
                    Some("text") => false,
                    Some("book") => true,
                    other => return Err(format!("set_mode needs \"text\" or \"book\", not {other:?}")),
                };
                self.rt.update(|s, _| crate::ui::book::set_mode(s, book));
                self.settle()?;
            }
            "set_app_language" => {
                let code = command["code"].as_str().ok_or("set_app_language needs \"code\"")?;
                let lang = crate::i18n::Lang::from_code(code).ok_or_else(|| format!("no app language {code:?}"))?;
                crate::i18n::set(lang);
                self.rt.update(|_, _| {});
                self.settle()?;
            }
            "set_platform" => {
                let platform = match command["platform"].as_str() {
                    Some("macos") => Platform::MacOs,
                    Some("linux" | "windows") => Platform::Other,
                    other => return Err(format!("set_platform: no platform {other:?}")),
                };
                self.rt.update(|s, _| s.platform = platform);
                self.settle()?;
            }
            "set_selection" => {
                let (start, end) = (index(command, "start")?, index(command, "end")?);
                let text = &mut self.rt.state.speak.text;
                if end > text.text.len() || !text.text.is_char_boundary(start) || !text.text.is_char_boundary(end) {
                    return Err(format!("{start}..{end} is not in the text of {} bytes", text.text.len()));
                }
                self.rt.update(|s, _| s.speak.text.set_selection(start, end));
                self.settle()?;
            }
            "set_focus" => {
                let on = command["on"].as_bool().ok_or("set_focus needs \"on\"")?;
                self.set_focus(on)?;
            }
            "set_clipboard" => {
                let text = command["text"].as_str().ok_or("set_clipboard needs \"text\"")?;
                self.clipboard.set_text(text);
            }
            _ => return Ok(None),
        }
        Ok(Some(json!({ "ok": true })))
    }
}

pub fn index(command: &Value, name: &str) -> Result<usize, String> {
    command[name].as_u64().map(|n| n as usize).ok_or_else(|| format!("\"{name}\" is a byte offset"))
}
