//! A driver run never touches the user's data folder, settings or clipboard. All of it is set before `AppState` is built.

use std::path::{Path, PathBuf};

/// The new folder every file of a run goes to; removed when the run ends.
pub struct Isolated {
    root: PathBuf,
    data: PathBuf,
}

impl Isolated {
    pub fn data_dir(&self) -> &Path {
        &self.data
    }

    pub fn root(&self) -> &Path {
        &self.root
    }

    pub fn engine_record(&self) -> PathBuf {
        self.root.join("engine-requests.jsonl")
    }
}

impl Drop for Isolated {
    fn drop(&mut self) {
        let _ = std::fs::remove_dir_all(&self.root);
    }
}

/// Must run first in `main`, before any other thread exists.
pub fn isolate() -> Result<Isolated, String> {
    let unique = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map_or(0, |d| d.as_nanos());
    let wanted = std::env::temp_dir().join(format!("mimvox-driver-{}-{unique}", std::process::id()));
    std::fs::create_dir_all(&wanted).map_err(|e| format!("cannot make {}: {e}", wanted.display()))?;
    let root = dunce::canonicalize(&wanted).map_err(|e| format!("cannot resolve {}: {e}", wanted.display()))?;
    let isolated = Isolated { data: root.join("data"), root };
    for folder in ["data", "xdg/data", "xdg/config", "xdg/cache", "xdg/state"] {
        std::fs::create_dir_all(isolated.root.join(folder)).map_err(|e| format!("cannot make {folder}: {e}"))?;
    }
    // SAFETY: `main` calls this before it starts a thread.
    unsafe {
        std::env::set_var("MIMVOX_DATA", &isolated.data);
        // Where `dirs` looks on Linux, so the pointer file (`location.toml`), caches and desktop entries stay inside too.
        std::env::set_var("XDG_DATA_HOME", isolated.root.join("xdg/data"));
        std::env::set_var("XDG_CONFIG_HOME", isolated.root.join("xdg/config"));
        std::env::set_var("XDG_CACHE_HOME", isolated.root.join("xdg/cache"));
        std::env::set_var("XDG_STATE_HOME", isolated.root.join("xdg/state"));
        // The screens are English, whatever the machine's language is.
        std::env::set_var("MIMVOX_LANG", "en");
        // Where the fake engine writes every request it gets.
        std::env::set_var("MIMVOX_FAKE_ENGINE_RECORD", isolated.engine_record());
    }
    // The app's own answer must be the new folder, or the run stops before it can write anywhere.
    match crate::engine::default_data_dir() {
        Ok(Some(dir)) if dunce::canonicalize(dir.as_path()).ok().as_deref() == Some(isolated.data.as_path()) => {
            Ok(isolated)
        }
        other => Err(format!("the app's data folder is not the temporary one: {other:?}")),
    }
}
