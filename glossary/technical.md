| Term | Definition | Use When | Avoid |
| --- | --- | --- | --- |
| display replacement | Text that Rune's `TextEdit` draws over a byte range of the stored text without changing it (`TextEdit::set_replacements`); Rune treats each one as a single unit for the caret, word motion and double-click. | Drawing a `+` mark as an accent. | "overlay"; "fake text". |
| toolkit patch | A change to the vendored Rune copy in `crates/desktop/vendor/rune-patched`, marked `PATCH` in the code and listed in `crates/desktop/vendor/README.md`. | Any change Rune needs that its API cannot give. | "fork of Rune". |
| shared stress cases | One set of texts with the words and stressed vowels expected in each, read by both the app's Rust tests and the engine's Python tests so the two readings of stress marks cannot drift apart. | Testing the app's mirror of the engine's mark rule. | Copying the cases into each test suite by hand. |
| headless app driver | A fork-only Rust program for the acceptance tests that runs Speak's real view in Rune's headless runtime, takes JSON commands on stdin and answers with what the user would see. | Acceptance steps that act on the app. | "mock UI"; driving a real window. |
