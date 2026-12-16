# Russian speech with Silero and Chatterbox's converter

## Intent

The listener preferred the Russian Silero Aidar sample to Piper and wants the
pronunciation of the former in the timbre of a voice selected in Mimvox.
The target machine is a MacBook Pro M4 Pro with 24 GB of unified memory.
The development and initial listening tests run on a Linux CPU.

## Approaches

1. **A separate Russian model in Speak** gives an explicit comparison with
   existing models. It costs a manual selection and a second inference pass.
   The user picked this approach and asked to preserve Auto.
2. Making it the default for Russian would save a selection but change existing
   projects, resource use and the behaviour of mixed-language jobs.
3. An external listening experiment alone would be quicker to assemble but
   would lack the selected voice, controls, progress and export inside Speak.

## User-visible behaviour

On the Speak screen with Russian chosen, the existing Model menu offers
**Silero + Chatterbox** when both parts are available. Chatterbox here is only
the voice converter that Native accent installs, not the Chatterbox speech
model. A voice with a recording is required. The flow is the same for trained
and untrained voices. A person can choose Auto again to restore the existing
route. A stored Silero selection must never silently produce stock Aidar or
another model for an explicitly requested Russian job if the converter
disappears. Show what needs installing or enabling.

Example for listening with an authorised voice

    Speak   Русский   Silero + Chatterbox   [выбранный голос]
    На горе́ стоял за́мок, а на двери висел замо́к.

The user's decisions are the choice of Silero with a voice converter, Russian
in Speak, the selected voice and leaving Auto alone. The converter was Seed-VC
until Mimvox 0.12.2 replaced it with Chatterbox's (#400), and the user chose to
follow. The remaining choices below are implementation proposals.

## The converter

Chatterbox's converter (MIT) also keeps the Russian "р" that Seed-VC (GPL-3.0)
smoothed away. Both ran through the engine's own converter code on the VPS's
processor and converted the Silero Aidar sentence "Настоящая му́ка — печь
пирог, когда закончилась мука́." with three reference clips. The measure is the
dip in loudness at "р" in "пирог": the quietest 15 ms against the quieter
neighbouring vowel. Silero Aidar itself has 13.5 dB.

| Reference clip | Seed-VC, 12 steps | Chatterbox, 10 steps |
| --- | --- | --- |
| Piper Ruslan | 3.9 dB | 10.6 dB (6 steps: 9.0 dB) |
| Silero Aidar, another sentence | 1.1 dB | 10.7 dB |
| Silero Xenia | 0.3 dB | 9.7 dB |

One sentence with synthetic voices shows that the sound survives, not that
stress or naturalness do. On four EPYC cores Chatterbox took 15-43 s for the
3.9 s sentence and Seed-VC 50-98 s.

## Proposed integration

- Add an opt-in Silero download in the existing module installer. Leave it
  unselected in fresh CLI defaults and desktop onboarding. Use the converter
  that Native accent installs (`native_accent`: `s3gen.pt` in
  `<runtime>/models/chatterbox`, shared with Native accent, Convert voice and
  the Chatterbox speech model). Make both prerequisites discoverable from Speak
  or Modules. They can be installed, disabled and removed separately. Removing
  Silero must leave the converter alone. Preserve existing component choices on
  upgrade and the requirement for a general speech model. Follow the
  repository's runtime version policy.
- Pin the same Silero v5_6_ru PyTorch package as the listening test, verify its
  SHA-256 before executing it and keep it in the local runtime. No weights,
  recordings or generated speech go into the repository. Use the existing
  Python environment. No online inference or downloads at synthesis time.
- Advertise the explicit `silero` model only for Russian Speak
  (`tts.generate`). Keep it out of Auto including fallback, Book, Redub,
  Design and non-Russian menus. Leave HolosTTS and English native accent alone.
  Keep a separate preference for Russian Speak. Selecting Silero leaves the
  shared general model untouched, including on a switch to Book, Redub or
  another language. Selecting Auto or another model in Russian Speak clears
  that preference and applies the usual model selection behaviour.
- Start with Aidar at 48 kHz on CPU. Keep Silero's built-in stress and ё
  processing, honour both `зам+ок` and `замо́к` and retain Mimvox number
  normalisation where applicable. Protect explicit marks throughout. No new
  accent model, user dictionary, training or speaker selector in this iteration.
- Run the existing converter (`zsvc`, hosted by the OmniVoice worker) once per
  segment with the selected voice's recording. Keep its normal device selection
  and Fast/Best settings (6/10 steps). Skip RVC even for trained voices. Fail
  clearly if a dependency or the reference is missing or conversion fails.
  Never publish intermediate speech as the result.
- Keep speed, pauses, progress, cancellation, output watermark and export.
  Hide controls without an effect such as RVC voice match and expressiveness.
  Reuse existing UI patterns, localisation and engine error handling.

## Verification

- Offline tests cover setup and integrity, enabled and disabled components,
  explicit selection, unsupported languages and contexts, unchanged Auto,
  stress input, one conversion with the correct reference, trained voices,
  quality, failure and cancellation. Run the repository checks for affected
  Python and Rust code and document reproducible commands.
- Exercise real weights on the VPS using a synthetic reference. Compare a
  stress pair and connected speech before and after conversion. Verify audio
  validity and timing and provide a listening sample. Similar timing does not
  establish correct stress or naturalness.
- Document a separate development data directory and a repeatable Mac check
  with the user's own or authorised voice, including a control run in Auto.
  Linux measurements do not establish MPS performance or voice similarity
  on that Mac.

## Builder discretion

Worker placement, internal helper and test structure, exact menu copy, speed
implementation, cache layout inside the runtime and test fixtures can follow
existing conventions. Keep heavy inference off the engine event loop and
avoid a second copy of `s3gen.pt`.
