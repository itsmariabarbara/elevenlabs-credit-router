---
name: elevenlabs-auto-tts
description: Generate ElevenLabs speech/voiceovers by automatically picking an account from the local multi-account credit tracker with enough remaining credits (soonest-to-reset first). Use whenever the user asks to generate voice, TTS, or audio with ElevenLabs using their available accounts.
---

# ElevenLabs Auto-Select TTS

Use `tts_auto.py` and `track_credits.py` from the `elevenlabs-credit-tracker` directory to check credits and generate speech using whichever configured ElevenLabs account has enough remaining credits (defaulting to soonest-to-reset first).

## Rules

- **Never open, print, or read** `.env`. The scripts load keys internally and never print them.
- Always check credits or generate audio via `track_credits.py` / `tts_auto.py`.

## Common Commands

- **Check remaining credits across all accounts (sorted by soonest reset):**
  ```bash
  python track_credits.py
  ```
- **Dry-run (see which account will be picked without spending credits):**
  ```bash
  python tts_auto.py --text "Your text here" --dry-run
  ```
- **Generate speech to an MP3 file:**
  ```bash
  python tts_auto.py --text "Your text here" --output output.mp3
  ```
- **List available voice IDs:**
  ```bash
  python tts_auto.py --list-voices
  ```
- **Override voice, model, or account:**
  Pass `--voice-id <id>`, `--model-id <id>`, `--account <LABEL>`, or `--strategy most-credits`.
