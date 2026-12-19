![ElevenLabs Credit Router](assets/banner.png)

# ElevenLabs Credit Router

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-none%20(stdlib)-brightgreen.svg)](https://docs.python.org/3/library/)
[![License: MIT](https://img.shields.io/badge/license-MIT-purple.svg)](LICENSE)
[![Agent Skill](https://img.shields.io/badge/agent%20skill-SKILL.md-orange.svg)](skills/elevenlabs-auto-tts/SKILL.md)

Track remaining character credits and reset dates across multiple ElevenLabs accounts, and automatically route Text-to-Speech (TTS) requests to the **soonest-to-reset** account with enough credits — so expiring free/monthly quotas are used first and your API keys stay completely private.

---

## How It Works

```mermaid
flowchart LR
    A[".env (ELEVENLABS_KEY_*)"] --> B["Check /v1/user/subscription"]
    B --> C{"Filter: remaining >= len(text)"}
    C --> D["Sort by Soonest Reset Date"]
    D --> E["POST /v1/text-to-speech"]
    E -- Success --> F["Save MP3 Output"]
    E -- "HTTP Error / Limit" --> G["Auto-Fallback to Next Account"]
    G --> E
```

- **Zero external dependencies** — uses Python's standard library (`urllib`, `csv`, `json`, `argparse`, `pathlib`).
- **Key isolation** — API keys are loaded in memory from `.env` and are never printed to stdout, logs, or agent context.
- **Snapshot logging** — every check appends a timestamped row to `credits_history.csv` (gitignored).

---

## Quick Start

### 1. Clone the repository
```bash
git clone https://github.com/itsmariabarbara/elevenlabs-credit-router.git
cd elevenlabs-credit-router
```

### 2. Configure your ElevenLabs API keys
Copy `.env.example` to `.env` and add one `ELEVENLABS_KEY_<NAME>` entry per account:
```bash
cp .env.example .env
```

```env
ELEVENLABS_KEY_MAIN=sk_your_main_key_here
ELEVENLABS_KEY_BACKUP=sk_your_backup_key_here
ELEVENLABS_KEY_TEAM=sk_your_team_key_here
```

> **Security note:** `.env` and `credits_history.csv` are listed in `.gitignore` and will never be committed.

### 3. Check credits across all accounts
```bash
python track_credits.py
```

Example output (sorted by **Next Reset**, soonest first):
```text
ElevenLabs Credits (2026-12-07T10:53:46+08:00)
----------------------------------------------------------------------------------
Account          Tier               Used      Limit   Remaining Next Reset
----------------------------------------------------------------------------------
ALPHA            free              9,647     10,000         353 2026-12-06 23:09
BETA             free              9,852     10,000         148 2026-12-20 05:08
GAMMA            free              7,216     10,000       2,784 2026-12-27 07:03
MAIN             free                914     10,000       9,086 2027-01-04 10:12
----------------------------------------------------------------------------------
Total remaining across 4 account(s): 12,371
History logged to: credits_history.csv
```

### 4. Auto-route TTS generation
Preview which account will be chosen without spending any credits:
```bash
python tts_auto.py --text "Hello world, testing credit routing." --dry-run
```

Generate an MP3 file using the best available account:
```bash
python tts_auto.py --text "Hello world!" --output output.mp3
```

---

## CLI Reference (`tts_auto.py`)

| Flag | Default | Description |
| :--- | :--- | :--- |
| `--text` | — | Text string to convert to speech |
| `--text-file` | — | Path to a UTF-8 text file to convert |
| `--output` | `output.mp3` | Output MP3 file path |
| `--voice-id` | `21m00Tcm4TlvDq8ikWAM` | ElevenLabs voice ID (default: Rachel) |
| `--model-id` | `eleven_multilingual_v2` | ElevenLabs TTS model ID |
| `--strategy` | `soonest-reset` | Selection order: `soonest-reset` or `most-credits` |
| `--account` | — | Force a specific account label from `.env` |
| `--dry-run` | `false` | Print the chosen account without calling TTS |
| `--list-voices` | `false` | List available voices for the selected account |

---

## Install as an Agent Skill

This repository includes an Agent Skill at [`skills/elevenlabs-auto-tts/SKILL.md`](skills/elevenlabs-auto-tts/SKILL.md) compatible with **Antigravity**, **Claude Code**, and **Codex CLI**.

### Option A: Using `skills` CLI
```bash
npx skills add itsmariabarbara/elevenlabs-credit-router
```

### Option B: Manual install
Copy `skills/elevenlabs-auto-tts/SKILL.md` into your agent's skills directory:
- **Antigravity:** `~/.gemini/config/skills/elevenlabs-auto-tts/SKILL.md`
- **Claude Code:** `~/.claude/skills/elevenlabs-auto-tts/SKILL.md`
- **Codex CLI:** `~/.codex/skills/elevenlabs-auto-tts/SKILL.md`

---

## Project Structure

```text
elevenlabs-credit-router/
├── assets/
│   └── banner.png                  # Repository banner
├── skills/
│   └── elevenlabs-auto-tts/
│       └── SKILL.md                # Agent skill instructions
├── .env.example                    # Safe environment variable template
├── .gitignore                      # Ignores .env, credits_history.csv, *.mp3
├── LICENSE                         # MIT License
├── README.md                       # Documentation
├── track_credits.py                # Multi-account credit checker & CSV logger
└── tts_auto.py                     # Credit-aware TTS router with fallback
```

## License

[MIT](LICENSE)
