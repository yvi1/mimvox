# Glossary Reference

| Term | Source Glossary | Context |
| --- | --- | --- |
| stress hint | `glossary/business.md` | Unchanged captions in `language_row`, extended to Belarusian (D7). |
| stress mark | `glossary/business.md` | What `stress.rs` reads exactly as the engine does (D2). |
| stored text | `glossary/business.md` | Kept byte for byte; only the drawing changes (D1). |
| stress language | `glossary/business.md` | `applies(lang)`: where drawing, triggers and captions apply. |
| drawn accent | `glossary/business.md` | Drawn with view-level replacements (D1). |
| Stress action | `glossary/business.md` | One word-sized edit in one undo group (D3). |
| stress button | `glossary/business.md` | Placement, tooltip and label, focus (D4). |
| stress shortcut | `glossary/business.md` | `Key::Command('\'')` with the primary modifier; no toolkit patch (D4). |
| stress-click | `glossary/business.md` | `on_input_press` with the primary modifier on a vowel (D4). |
| main stress | `glossary/business.md` | One per word after the action (D3). |
| word | `glossary/business.md` | Split as the engine's `_RUN`, graves dropped (D2). |
| target vowel | `glossary/business.md` | `stress::target` (D2, D4). |
| action line | `glossary/business.md` | `speak.stress_action` in Text mode (D7). |
| shared stress cases | `glossary/technical.md` | `engine/tests/stress_cases.json`, read by Rust and Python tests (D2). |
| display replacement | `glossary/technical.md` | Atomic for caret and Backspace; double-click patched (D1, D6). |
| toolkit patch | `glossary/technical.md` | Patch 7 in the vendored Rune (D6). |
| headless app driver | `glossary/technical.md` | Fork-only driver for the acceptance tests (D8). |
