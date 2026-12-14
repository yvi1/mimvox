# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = [
#   "numpy==2.5.5", "pyloudnorm==0.2.0", "piper-tts==1.9.1",
#   "onnxruntime==1.32.0", "torch==2.8.0",
# ]
# [tool.uv.sources]
# torch = [{ index = "torch-cpu", marker = "sys_platform == 'linux'" }]
# [[tool.uv.index]]
# name = "torch-cpu"
# url = "https://download.pytorch.org/whl/cpu"
# explicit = true
# ///
"""Offline listening experiment. Run with uv run --script tools/ru_tts/compare.py."""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import math
import os
import platform
import re
import shutil
import tempfile
import time
import unicodedata
import urllib.request
import wave
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
PIPER = "https://huggingface.co/rhasspy/piper-voices/resolve/main/ru/ru_RU/ruslan/medium/ru_RU-ruslan-medium.onnx"
ASSETS = {
    "silero.pt": (
        "https://models.silero.ai/models/tts/ru/v5_6_ru.pt",
        "04cc9b1d08ce38bcaa9d02c488d80d3e6806d17f7eaa7c95982f36a3cbf50b2e",
    ),
    "ruslan.onnx": (PIPER, "0e1ca670683224328d07a6b28d45295dd00de18f50d4b94b62882b8e39681ffa"),
    "ruslan.onnx.json": (PIPER + ".json", "430d08ebafe33b6d187a7d7918517b9ab410534230d426db94452b32ebb13de1"),
}
VOWEL = "([аеёиоуыэюяАЕЁИОУЫЭЮЯ])"
ACUTE = "\u0301"


def verify(path: Path, digest: str) -> None:
    with path.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != digest:
        raise ValueError(f"SHA-256 mismatch for {path.name}: {actual}. Refusing to load it.")


def models(folder: Path, offline: bool) -> None:
    folder.mkdir(exist_ok=True, parents=True)
    for name, (url, digest) in ASSETS.items():
        path = folder / name
        if path.exists() or offline:
            verify(path, digest)
            continue
        print(f"Downloading {name}", flush=True)
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            part = Path(tmp) / name
            with urllib.request.urlopen(url, timeout=90) as response, part.open("wb") as out:
                shutil.copyfileobj(response, out)
            verify(part, digest)
            part.replace(path)


def inputs(text: str) -> dict[str, str]:
    """The ru eSpeak voice reads a literal plus aloud. Normalize to acute first."""
    marked = re.sub(r"\+" + VOWEL, r"\1" + ACUTE, unicodedata.normalize("NFC", text.strip()))
    silero = re.sub(VOWEL + ACUTE, r"+\1", marked)
    if not re.search("[а-яё]", marked, re.IGNORECASE) or "+" in marked or ACUTE in silero or re.search(r"\d", marked):
        raise ValueError(f"Use Russian words with numbers spelled out and one + before or acute after a vowel: {text}")
    return {"silero": silero, "piper": marked}


def cases(phrases: list[dict[str, str]]) -> list[dict[str, Any]]:
    if not phrases:
        raise ValueError("Empty phrase list")
    result = []
    for index, phrase in enumerate(phrases, 1):
        variants = {key: inputs(phrase[key]) for key in ("text", "marked") if key in phrase}
        if not variants or ("text" in variants and ACUTE in variants["text"]["piper"]):
            raise ValueError(f"Check the automatic text or manual spelling in phrase {index}")
        plain = {v["piper"].replace(ACUTE, "").lower().replace("ё", "е") for v in variants.values()}
        if len(plain) != 1:
            raise ValueError(f"Phrase {index} changes more than stress or ё")
        for key, texts in variants.items():
            result.append(
                {
                    "index": index,
                    "topic": phrase["topic"],
                    "source": phrase.get("source", ""),
                    "mode": "auto" if key == "text" else "manual",
                    "text": texts["piper"],
                    "inputs": texts,
                    "clips": {},
                }
            )
    return result


def silero_model(folder: Path, speaker: str) -> Any:
    import torch

    torch.set_num_threads(min(4, os.cpu_count() or 1))
    torch.manual_seed(42)
    model = torch.package.PackageImporter(str(folder / "silero.pt")).load_pickle("tts_models", "model")
    part = model.packages[model.speaker_to_package[speaker]]

    def synthesize(text: str) -> tuple[Any, int, str]:
        with torch.no_grad():
            audio = model.apply_tts(text=text, speaker=speaker, sample_rate=48000)
            # Diagnostic preview with the same accentor. The recording uses the regular public TTS call above.
            preview = part.accentor(text.lower(), stress_single_vowel=False)
        return audio.cpu().numpy(), 48000, preview

    return synthesize


def piper_model(folder: Path) -> Any:
    import numpy as np
    from piper_tts import PiperVoice

    voice = PiperVoice.load(folder / "ruslan.onnx")

    def synthesize(text: str) -> tuple[Any, int, str]:
        chunks = list(voice.synthesize(text))
        if not chunks:
            raise ValueError(f"Piper returned no samples for {text}")
        phonemes = " ".join("".join(c.phonemes) for c in chunks)
        return np.concatenate([c.audio_float_array for c in chunks]), chunks[0].sample_rate, phonemes

    return synthesize


def save_clip(path: Path, audio: Any, rate: int) -> dict[str, Any]:
    import numpy as np
    import pyloudnorm as pyln

    if audio.ndim != 1 or len(audio) < 0.4 * rate or not np.isfinite(audio).all():
        raise ValueError(f"Invalid audio in {path.name}")
    meter = pyln.Meter(rate)
    loudness = meter.integrated_loudness(audio)
    if not math.isfinite(loudness):
        raise ValueError(f"Silent clip {path.name}")
    gain = min(10 ** ((-24 - loudness) / 20), 0.95 / np.abs(audio).max())
    signal = audio * gain
    pcm = np.rint(signal * 32767).astype("<i2")
    with wave.open(str(path), "wb") as wav:
        wav.setparams((1, 2, rate, 0, "NONE", ""))
        wav.writeframes(pcm.tobytes())
    return {
        "file": path.name,
        "rate": rate,
        "duration": round(len(signal) / rate, 3),
        "lufs": round(meter.integrated_loudness(signal), 2),
        "wave": [int(np.max(np.abs(part)) * 100) for part in np.array_split(signal, 128)],
    }


def render(folder: Path, data: dict[str, Any]) -> None:
    template = (HERE / "player.html").read_text(encoding="utf-8")
    for row in data["cases"]:
        for clip in row["clips"].values():
            raw = (folder / clip["file"]).read_bytes()
            clip["audio"] = "data:audio/wav;base64," + base64.b64encode(raw).decode("ascii")
    payload = json.dumps(data, ensure_ascii=False, allow_nan=False).replace("<", r"\u003c")
    (folder / "listen.html").write_text(template.replace("/*DATA*/", payload), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", type=Path, default=Path("dist/ru-tts-models"))
    parser.add_argument("--out", type=Path, default=Path("dist/ru-tts"))
    parser.add_argument("--phrases", type=Path, default=HERE / "phrases.json")
    parser.add_argument("--offline", action="store_true", help="Require cached, verified weights")
    parser.add_argument("--speaker", choices=("aidar", "eugene", "xenia", "baya", "kseniya"), default="aidar")
    args = parser.parse_args()
    rows = cases(json.loads(args.phrases.read_text(encoding="utf-8")))
    models(args.models, args.offline)
    args.out.mkdir(exist_ok=True, parents=True)
    data = {
        "cpu": f"{platform.system()} {platform.machine()}",
        "voices": {"silero": f"Silero · {args.speaker}", "piper": "Piper · Ruslan"},
        "cases": rows,
    }
    for engine in data["voices"]:
        synthesize = silero_model(args.models, args.speaker) if engine == "silero" else piper_model(args.models)
        synthesize("Добрый день.")
        for row in rows:
            name = f"{row['index']:02d}-{row['mode']}-{engine}.wav"
            started = time.perf_counter()
            audio, rate, trace = synthesize(row["inputs"][engine])
            elapsed = time.perf_counter() - started
            clip = save_clip(args.out / name, audio, rate)
            row["clips"][engine] = {**clip, "trace": trace, "seconds": round(elapsed, 3)}
            print(f"{name}  {clip['duration']:.2f}s  {trace}", flush=True)
    (args.out / "results.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    render(args.out, data)
    print((args.out / "listen.html").resolve())


if __name__ == "__main__":
    main()
