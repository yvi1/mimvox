//! The fake engine behind the app's real engine client, and the record of what the app asked it.
//!
//! The app's engine messages reach the UI through `events::post`, which needs a window's handle. The driver has none,
//! so its sink queues them and `pump` delivers them in order.

use std::path::{Path, PathBuf};
use std::sync::Mutex;
use std::sync::mpsc::{Receiver, RecvTimeoutError, channel};
use std::time::{Duration, Instant};

use rune::runtime::Runtime;
use serde_json::{Value, json};

use crate::engine::path::FullPath;
use crate::engine::{EngineClient, EngineConfig, EngineMsg, SpawnOptions};
use crate::isolation::Isolated;
use crate::state::AppState;
use crate::ui::shell::{self, EngineStatus};

/// The id of the speech model of the fake engine; the driver selects it.
pub const MODEL: &str = "omnivoice";
/// A request no model answers: the fake engine answers it after every request before it.
const BARRIER: &str = "driver.barrier";
const START_TIMEOUT: Duration = Duration::from_secs(60);
const SPEECH_TIMEOUT: Duration = Duration::from_secs(60);
const ANSWER_TIMEOUT: Duration = Duration::from_secs(20);

pub struct Engine {
    inbox: Receiver<(u64, EngineMsg)>,
    record: PathBuf,
    /// The app got a message since `take_delivered` last said so.
    delivered: bool,
}

/// Starts the fake engine as the app starts the real one (`EngineClient::spawn_with`, then `api::attach`) and waits for
/// its first answers. Not `shell::restart_engine`: that one finds the engine's sources and interpreter by itself.
pub fn start(rt: &mut Runtime<AppState>, isolated: &Isolated) -> Result<Engine, String> {
    let python = interpreter()?;
    let runtime_toml = isolated.root().join("runtime.toml");
    let python = python.display().to_string().replace('\\', "/");
    std::fs::write(&runtime_toml, format!("[python]\nengine = \"{python}\"\n"))
        .map_err(|e| format!("runtime.toml: {e}"))?;
    let full = |path: &Path| FullPath::full(path).map_err(|e| format!("{}: {e}", path.display()));
    let config = EngineConfig {
        runtime_toml: full(&runtime_toml)?,
        engine_src: full(&Path::new(env!("CARGO_MANIFEST_DIR")).join("fake_engine"))?,
        data_dir: full(isolated.data_dir())?,
    };
    let (sender, inbox) = channel();
    let sender = Mutex::new(sender);
    let sink = rt.state.api.hub.tee_sink(move |client, msg| {
        let _ = sender.lock().map(|sender| sender.send((client, msg)));
    });
    let client =
        EngineClient::spawn_with(&config, sink, SpawnOptions::default()).map_err(|e| format!("engine: {e:#}"))?;
    rt.update(|s, _| {
        s.shell.set_engine(EngineStatus::Starting { since: 0.0 });
        crate::ui::api::attach(s, client);
    });
    let mut engine = Engine { inbox, record: isolated.engine_record(), delivered: false };
    let deadline = Instant::now() + START_TIMEOUT;
    while !shell::engine_ready(&rt.state) {
        if Instant::now() > deadline {
            return Err("the fake engine was not ready in time".into());
        }
        engine.wait_for_one(rt, Duration::from_millis(100))?;
    }
    engine.sync(rt)?;
    Ok(engine)
}

/// The interpreter that runs the fake engine: `MIMVOX_DRIVER_PYTHON`, else the first Python on `PATH` that starts.
fn interpreter() -> Result<PathBuf, String> {
    if let Some(given) = std::env::var_os("MIMVOX_DRIVER_PYTHON").filter(|v| !v.is_empty()) {
        return Ok(given.into());
    }
    let path = std::env::var_os("PATH").unwrap_or_default();
    std::env::split_paths(&path)
        .flat_map(|dir| ["python3", "python", "python.exe"].map(|name| dir.join(name)))
        .filter(|candidate| candidate.is_file())
        .find(|candidate| {
            std::process::Command::new(candidate).arg("--version").output().is_ok_and(|o| o.status.success())
        })
        .ok_or_else(|| "no Python for the fake engine: set MIMVOX_DRIVER_PYTHON".to_owned())
}

impl Engine {
    /// Hands the app every message that has come, in order, without waiting.
    pub fn pump(&mut self, rt: &mut Runtime<AppState>) -> Result<(), String> {
        while let Ok(message) = self.inbox.try_recv() {
            self.deliver(rt, message)?;
        }
        Ok(())
    }

    /// Whether the app got a message since the last call: what it did with it may have asked for more.
    pub fn take_delivered(&mut self) -> bool {
        std::mem::take(&mut self.delivered)
    }

    /// Hands the app the engine's messages until its speech job ends: the fake engine takes 0.4 s for each sentence.
    pub fn wait_for_speech(&mut self, rt: &mut Runtime<AppState>) -> Result<(), String> {
        let deadline = Instant::now() + SPEECH_TIMEOUT;
        while rt.state.speak.is_generating() {
            if Instant::now() > deadline {
                return Err("the speech did not end in time".into());
            }
            self.wait_for_one(rt, Duration::from_millis(50))?;
        }
        Ok(())
    }

    /// Waits until the fake engine has answered everything the app asked before this call, and hands the app those
    /// answers. The engine handles requests one by one and replies in the same order, so the barrier's answer is last.
    pub fn sync(&mut self, rt: &mut Runtime<AppState>) -> Result<(), String> {
        let Some(client) = rt.state.engine.clone() else { return Err("the app has no engine".into()) };
        let id = client.request(BARRIER, json!({}));
        let deadline = Instant::now() + ANSWER_TIMEOUT;
        loop {
            let left = deadline.saturating_duration_since(Instant::now());
            let (client_id, message) = match self.inbox.recv_timeout(left) {
                Ok(message) => message,
                Err(RecvTimeoutError::Timeout) => return Err("the fake engine did not answer in time".into()),
                Err(RecvTimeoutError::Disconnected) => return Err("the engine's channel closed".into()),
            };
            if matches!(&message, EngineMsg::Response { id: answered, .. } if *answered == id) {
                return Ok(());
            }
            self.deliver(rt, (client_id, message))?;
        }
    }

    pub fn wait_for_one(&mut self, rt: &mut Runtime<AppState>, wait: Duration) -> Result<(), String> {
        match self.inbox.recv_timeout(wait) {
            Ok(message) => self.deliver(rt, message),
            Err(RecvTimeoutError::Timeout) => Ok(()),
            Err(RecvTimeoutError::Disconnected) => Err("the engine's channel closed".into()),
        }
    }

    fn deliver(&mut self, rt: &mut Runtime<AppState>, (client, message): (u64, EngineMsg)) -> Result<(), String> {
        if let EngineMsg::Exited { code, stderr_tail } = &message {
            return Err(format!("the fake engine ended ({code:?}):\n{stderr_tail}"));
        }
        self.delivered = true;
        rt.update(move |s, _| shell::on_engine_msg(s, client, message));
        Ok(())
    }

    /// Every request the fake engine got, oldest first, as `{ method, params }`. Call `sync` first.
    pub fn requests(&self) -> Vec<Value> {
        let text = std::fs::read_to_string(&self.record).unwrap_or_default();
        text.lines()
            .filter_map(|line| serde_json::from_str::<Value>(line).ok())
            .filter(|r| r["method"] != BARRIER)
            .collect()
    }
}
