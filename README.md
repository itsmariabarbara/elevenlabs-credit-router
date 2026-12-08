# ElevenLabs Multi-Account Credit Tracker & Auto-TTS

Track remaining character credits and reset dates across multiple ElevenLabs accounts, and automatically pick the **soonest-to-reset** account with enough credits when generating speech.

## Features

- **`track_credits.py`**: Queries all configured ElevenLabs accounts (`GET /v1/user/subscription`), sorts by **Next Reset** (soonest first), prints a summary table, and logs snapshots to `credits_history.csv`.
- **`tts_auto.py`**: Automatically selects the soonest-to-reset account with enough remaining credits (`remaining >= len(text)`), generates MP3 audio, and falls back to the next account if a request fails.
- **Agent Skill (`skills/elevenlabs-auto-tts/SKILL.md`)**: Ready-to-use `SKILL.md` for Antigravity, Claude Code, and Codex CLI.

## Setup

1. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
2. Add one `ELEVENLABS_KEY_<NAME>=<api_key>` line per ElevenLabs account in `.env`.
3. Check your credits:
   ```bash
   python track_credits.py
   ```
4. Generate speech (or test with `--dry-run`):
   ```bash
   python tts_auto.py --text "Hello world!" --dry-run
   python tts_auto.py --text "Hello world!" --output output.mp3
   ```

## Install as an Agent Skill

```bash
npx skills add itsmariabarbara/elevenlabs-credit-tracker
```
