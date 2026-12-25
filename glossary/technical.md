| Term | Definition | Use When | Avoid |
| --- | --- | --- | --- |
| shared stress cases | One set of texts with the words and stressed vowels expected in each, read by both the app's Rust tests and the engine's Python tests so the two readings of stress marks cannot drift apart. | Testing the app's mirror of the engine's mark rule. | Copying the cases into each test suite by hand. |
| headless app driver | A fork-only Rust program for the acceptance tests that runs Speak's real view in Rune's headless runtime, takes JSON commands on stdin and answers with what the user would see. | Acceptance steps that act on the app. | "mock UI"; driving a real window. |
| result record | The `<stem>.result.json` file beside a saved result, which says how it was made and where its parts are. | The data that opening parts, subtitles and Results rely on. | "sidecar" outside the code; "metadata". |
| voice fingerprint | A short hash of every clip and trained file that a part was spoken or converted with. | Telling whether a voice changed since a part was made. | "voice id", which stays the same. |
