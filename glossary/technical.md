| Term | Definition | Use When | Avoid |
| --- | --- | --- | --- |
| shared stress cases | One set of texts with the words and stressed vowels expected in each, read by both the app's Rust tests and the engine's Python tests so the two readings of stress marks cannot drift apart. | Testing the app's mirror of the engine's mark rule. | Copying the cases into each test suite by hand. |
| headless app driver | A fork-only Rust program for the acceptance tests that runs Speak's real view in Rune's headless runtime, takes JSON commands on stdin and answers with what the user would see. | Acceptance steps that act on the app. | "mock UI"; driving a real window. |
