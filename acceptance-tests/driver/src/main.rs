//! The headless app driver (ADR 0002, design D8): the real Speak view in Rune's headless runtime, driven by JSON
//! commands on stdin and observed as JSON on stdout.
//!
//! Down to `fn main` this mirrors `crates/desktop/src/main.rs`: the crate-root modules, the `engine` alias and the
//! assets that the app's sources name as `crate::...`. Change it in step with main.rs.

// The whole of each module is compiled, while a driver run uses a part of it.
#![allow(dead_code)]

#[cfg(feature = "self-update")]
#[path = "../../../crates/desktop/src/apt.rs"]
mod apt;
#[path = "../../../crates/desktop/src/audio/mod.rs"]
mod audio;
#[cfg(target_os = "linux")]
#[path = "../../../crates/desktop/src/desktop.rs"]
mod desktop;
#[path = "../../../crates/desktop/src/flavour.rs"]
mod flavour;
#[path = "../../../crates/desktop/src/i18n.rs"]
mod i18n;
#[path = "../../../crates/desktop/src/state.rs"]
mod state;
#[path = "../../../crates/desktop/src/ui/mod.rs"]
mod ui;
#[cfg(feature = "self-update")]
#[path = "../../../crates/desktop/src/update.rs"]
mod update;

use mimvox_engine_client as engine;

/// Noto Sans (SIL OFL, see assets/fonts/OFL.txt).
const NOTO_REGULAR: &[u8] = include_bytes!("../../../crates/desktop/assets/fonts/NotoSans-Regular.ttf");
const NOTO_BOLD: &[u8] = include_bytes!("../../../crates/desktop/assets/fonts/NotoSans-Bold.ttf");
const ICON_PNG: &[u8] = include_bytes!("../../../crates/desktop/assets/icon.png");

mod fake_engine;
mod input;
mod isolation;
mod observe;
mod session;

fn main() -> std::process::ExitCode {
    match session::run() {
        Ok(()) => std::process::ExitCode::SUCCESS,
        Err(e) => {
            eprintln!("driver: {e}");
            std::process::ExitCode::from(2)
        }
    }
}
