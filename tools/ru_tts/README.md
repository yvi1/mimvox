# Russian speech listening experiment

Compare Silero `v5_6_ru` (Aidar by default) with Piper `ru_RU-ruslan-medium` on the same Russian sentences.
The standalone player is in Russian. This experiment uses stock voices on the CPU. It has no dependency on the
Mimvox app, user recordings, runtime, or API. It does not install a backend or change Speak.

## Run on a Mac or Linux

If you already have `listen.html`, open it in a browser. The audio is embedded, so you can disconnect the network.

To regenerate the samples from the repository root, install [uv](https://docs.astral.sh/uv/getting-started/installation/)
if needed, then run

```sh
uv run --script tools/ru_tts/compare.py
open dist/ru-tts/listen.html
```

The second command is for macOS. On Linux open the file in a browser or copy it to your listening device.
The script requests Python 3.12 and its own packages through inline metadata. The first run needs network access
for Python dependencies, the Silero package and two Piper files (about 202 MiB of models). It verifies pinned
SHA-256 digests before loading weights. If a digest changes, check the model source before accepting a new file.
Keep the model cache in a trusted directory. A PyTorch package includes executable code.

After the first run you can regenerate offline. Select a different output directory to keep an earlier run.

```sh
uv run --offline --script tools/ru_tts/compare.py --offline --speaker eugene --out dist/ru-eugene
```

The default model cache is `dist/ru-tts-models`. The default output folder `dist/ru-tts` contains
`listen.html`, individual 16-bit mono WAV files and `results.json`. Repeated runs overwrite matching names.
Keep generated files out of Git. Inference can vary between runs, especially timing in Piper.

## Listen

1. Play A then B with **Слушать A → B**. Keys 1 and 2 play individual voices. Arrow keys move between phrases.
2. Switch between **Авто** and **С правками** where both are available. Try the first sentence and the two
   identical carrier sentences in items 2 and 3. The requested stress shifts from the first to the second syllable.
3. **Скрыть модели** hides the names and randomly assigns A/B for each phrase, keeping that assignment across
   its two modes for the current page load. Select a preferred voice or a tie, and click again to remove a vote.
   **Скачать оценки** exports JSON with actual engine names. Votes use local browser storage when available.
4. Check the last three items for rhythm, pauses and questions. Compare intelligibility separately from voice preference.

There are 14 prompts and 22 comparisons (44 WAVs). The player uses the native sample rates of 48 kHz and
22.05 kHz, with a target of -24 LUFS and a sample peak ceiling of 0.95. No pitch or speed correction is applied.
The automatic mode tests the default language processing of each model. For manual corrections the same
vowels are marked with `+` before them for Silero and U+0301 after them for Piper's Russian eSpeak voice.
For the number example both receive the same manually expanded words. No separate accent model is used.

The Silero trace is a separate preview from its built-in accentor with single-vowel marks hidden.
The Piper trace shows the phonemes returned by the synthesis chunks. Listen to check the actual acoustic result.
The `seconds` measurement includes the diagnostic preview and excludes model loading and WAV export.
It is intended for diagnostics only. Results from Linux do not predict Apple Silicon latency.

To compare your own phrases pass `--phrases path/to/phrases.json`. Follow the example in [phrases.json](phrases.json).
Use `topic` and one or both of `text` (automatic) and `marked` (acute accent or plus). Spell numbers out.
Only change stress and е/ё within a pair.

## Checks before integration

Run from the checkout. The fast Python tests need neither model nor the installed app.

```sh
uv run --frozen --group test pytest -q engine/tests/test_ru_tts_preview.py engine/tests/test_speech_models.py engine/tests/test_omnivoice_text.py
uv run --frozen --group test pytest -q
uv run --no-project --python 3.12 --with pytest pytest --noconftest -p no:cacheprovider engine/tests/test_setup_tool.py
```

The main test group uses Python 3.14. The setup check uses Python 3.12. FFmpeg and ffprobe on PATH enable
media tests. For future desktop changes run `cargo test --workspace` and use
`MIMVOX_DATA="$PWD/dist/test-data" cargo run -p mimvox --profile fast` for a separate app data folder.
Do not point a development build at your regular voice library. The existing pull request workflow runs the
affected test groups on Linux, Windows and macOS. Keep the real synthesis check separate so CI can run without weights.

## Sources

For personal, non-commercial evaluation. See the [Mimvox license](../../LICENSE.md),
[Silero Models](https://github.com/snakers4/silero-models) and its [license](https://github.com/snakers4/silero-models/blob/master/LICENSE),
[Piper](https://github.com/OHF-Voice/piper1-gpl) and the
[Ruslan voice card](https://huggingface.co/rhasspy/piper-voices/blob/main/ru/ru_RU/ruslan/medium/MODEL_CARD).
The card identifies the [RUSLAN corpus](https://ruslan-corpus.github.io/) and its CC BY-NC-SA 4.0 terms.
