//! One driver process: a Speak view in the headless runtime and the loop over its JSON commands.

use std::io::{BufRead, Write};

use rune::TextEdit;
use rune::runtime::{Env, Runtime};
use rune::text::TextSystem;
use serde_json::{Value, json};

use crate::fake_engine::{self as engine_host, Engine};
use crate::isolation::{Isolated, isolate};
use crate::state::AppState;

const VIEWPORT: (f32, f32) = (1320.0, 820.0);

struct Driver {
    rt: Runtime<AppState>,
    engine: Engine,
    isolated: Isolated,
}

pub fn run() {
    let isolated = match isolate() {
        Ok(isolated) => isolated,
        Err(e) => {
            eprintln!("driver: {e}");
            std::process::exit(2);
        }
    };
    crate::i18n::use_saved();
    let mut state = AppState::default();
    crate::ui::speak::scene_idle(&mut state);
    let text = TextSystem::new(&[crate::NOTO_REGULAR, crate::NOTO_BOLD], ("Noto Sans", "Noto Sans"));
    let mut rt = Runtime::with_text(state, crate::ui::view, VIEWPORT, Env::new(true, 1.0), text);
    // Its own clipboard: a paste or copy never reaches the system's.
    rt.use_clipboard(&rune::clipboard::memory());
    let engine = match engine_host::start(&mut rt, &isolated) {
        Ok(engine) => engine,
        Err(e) => {
            eprintln!("driver: {e}");
            std::process::exit(2);
        }
    };
    let mut driver = Driver { rt, engine, isolated };
    // The model that the fake engine lists is the chosen one, so its marks are the ones that are read.
    driver.rt.update(|s, _| s.speak.model = engine_host::MODEL.into());
    // The app's first settle reads the saved text; later ones write it.
    if let Err(e) = driver.settle() {
        eprintln!("driver: {e}");
        std::process::exit(2);
    }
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
}

impl Driver {
    fn reply(&self, value: Value) {
        let mut out = std::io::stdout().lock();
        let _ = writeln!(out, "{value}");
        let _ = out.flush();
    }

    /// What `shell::settle` runs for the Speak screen, then what the fake engine answered to what that asked. The rest
    /// of `shell::settle` starts audio, the engine, the API server and the update check.
    fn settle(&mut self) -> Result<(), String> {
        for _ in 0..8 {
            self.rt.update_if(|s, _| crate::ui::speak::settle(s));
            self.engine.sync(&mut self.rt)?;
            self.frames();
            if !self.engine.take_delivered() {
                return Ok(());
            }
        }
        Err("the app keeps asking the engine".into())
    }

    fn frames(&mut self) {
        self.rt.frame(0.0);
        for _ in 0..40 {
            if !self.rt.frame(0.1) {
                break;
            }
        }
    }

    /// What the Speak text box draws, from the runtime's text fits and never from the state's `TextEdit::display()`.
    fn drawn_text(&self) -> Option<String> {
        let fits = self.rt.text_fits();
        fits.into_iter().find(|fit| fit.editable && fit.path.ends_with("/speak-text")).map(|fit| fit.text)
    }

    fn command(&mut self, command: &Value) -> Result<Value, String> {
        match command["cmd"].as_str().ok_or("no \"cmd\"")? {
            "set_text" => {
                let text = command["text"].as_str().ok_or("set_text needs \"text\"")?;
                self.rt.update(|s, _| s.speak.text = TextEdit::new(text));
                self.settle()?;
                Ok(json!({ "ok": true, "stored_text": self.rt.state.speak.text.text, "drawn_text": self.drawn_text() }))
            }
            "generate" => {
                self.rt.click("generate");
                self.engine.wait_for_speech(&mut self.rt)?;
                self.settle()?;
                Ok(json!({ "ok": true }))
            }
            "engine_requests" => {
                self.engine.sync(&mut self.rt)?;
                Ok(json!({ "ok": true, "requests": self.engine.requests() }))
            }
            other => Err(format!("unknown command {other:?}")),
        }
    }
}
