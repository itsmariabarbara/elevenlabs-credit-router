"""Generate ElevenLabs TTS audio by automatically picking an account with enough credits."""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

from track_credits import fetch_subscription, format_reset, load_account_keys

DEFAULT_VOICE_ID = "21m00Tcm4TlvDq8ikWAM"  # Rachel
DEFAULT_MODEL_ID = "eleven_multilingual_v2"
TTS_URL_TEMPLATE = "https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
VOICES_URL = "https://api.elevenlabs.io/v1/voices"


def get_ranked_accounts(
    needed_chars: int,
    strategy: str = "soonest-reset",
    preferred_account: str | None = None,
) -> list[dict]:
    """Return accounts with sufficient remaining credits, ordered by strategy."""
    keys = load_account_keys()
    if not keys:
        raise RuntimeError("No ELEVENLABS_KEY_<NAME> entries found in .env or environment.")

    if preferred_account:
        if preferred_account not in keys:
            raise RuntimeError(f"Account '{preferred_account}' not found in configured keys.")
        keys = {preferred_account: keys[preferred_account]}

    candidates: list[dict] = []
    for account, api_key in keys.items():
        try:
            sub = fetch_subscription(api_key)
            used = int(sub.get("character_count", 0))
            limit = int(sub.get("character_limit", 0))
            remaining = max(0, limit - used)
            reset_unix = int(sub.get("next_character_count_reset_unix") or 0)
            if remaining >= needed_chars:
                candidates.append(
                    {
                        "account": account,
                        "api_key": api_key,
                        "remaining": remaining,
                        "limit": limit,
                        "reset_unix": reset_unix,
                        "next_reset": format_reset(reset_unix),
                    }
                )
        except Exception:  # noqa: BLE001
            continue

    if strategy == "most-credits":
        candidates.sort(key=lambda c: (-c["remaining"], c["reset_unix"] or sys.maxsize, c["account"]))
    else:
        candidates.sort(key=lambda c: (c["reset_unix"] or sys.maxsize, c["remaining"], c["account"]))

    return candidates


def synthesize_speech(api_key: str, voice_id: str, model_id: str, text: str) -> bytes:
    """Call ElevenLabs TTS API and return MP3 audio bytes."""
    payload = json.dumps(
        {
            "text": text,
            "model_id": model_id,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        TTS_URL_TEMPLATE.format(voice_id=voice_id),
        data=payload,
        headers={
            "xi-api-key": api_key,
            "Content-Type": "application/json",
            "Accept": "audio/mpeg",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read()


def list_voices(api_key: str) -> list[dict]:
    """Fetch available voices for an account."""
    req = urllib.request.Request(
        VOICES_URL,
        headers={"xi-api-key": api_key, "Accept": "application/json"},
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data.get("voices", [])


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Auto-select an ElevenLabs account and generate TTS.")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--text", help="Text to convert to speech.")
    group.add_argument("--text-file", type=Path, help="Path to a UTF-8 text file to convert.")
    parser.add_argument("--voice-id", default=DEFAULT_VOICE_ID, help=f"Voice ID (default: {DEFAULT_VOICE_ID}).")
    parser.add_argument("--model-id", default=DEFAULT_MODEL_ID, help=f"Model ID (default: {DEFAULT_MODEL_ID}).")
    parser.add_argument("--output", type=Path, default=Path("output.mp3"), help="Output MP3 file path.")
    parser.add_argument(
        "--strategy",
        choices=["soonest-reset", "most-credits"],
        default="soonest-reset",
        help="Account selection order (default: soonest-reset).",
    )
    parser.add_argument("--account", help="Force a specific account label from .env.")
    parser.add_argument("--dry-run", action="store_true", help="Show selected account without generating audio.")
    parser.add_argument("--list-voices", action="store_true", help="List available voices and exit.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    if args.list_voices:
        candidates = get_ranked_accounts(needed_chars=0, strategy=args.strategy, preferred_account=args.account)
        if not candidates:
            print("No available ElevenLabs accounts found.", file=sys.stderr)
            return 1
        voices = list_voices(candidates[0]["api_key"])
        for v in voices:
            print(f"{v.get('voice_id')}\t{v.get('name')}\t({v.get('category', 'unknown')})")
        return 0

    if args.text_file:
        text = args.text_file.read_text(encoding="utf-8").strip()
    elif args.text:
        text = args.text.strip()
    else:
        print("Provide --text, --text-file, or --list-voices.", file=sys.stderr)
        return 1

    if not text:
        print("Input text is empty.", file=sys.stderr)
        return 1

    needed_chars = len(text)
    candidates = get_ranked_accounts(
        needed_chars=needed_chars,
        strategy=args.strategy,
        preferred_account=args.account,
    )
    if not candidates:
        print(f"No account has at least {needed_chars:,} remaining credits.", file=sys.stderr)
        return 1

    if args.dry_run:
        top = candidates[0]
        print(
            f"[dry-run] Would use account '{top['account']}' "
            f"({top['remaining']:,} remaining, resets {top['next_reset']}) for {needed_chars:,} chars."
        )
        return 0

    last_error = None
    for candidate in candidates:
        try:
            audio = synthesize_speech(
                api_key=candidate["api_key"],
                voice_id=args.voice_id,
                model_id=args.model_id,
                text=text,
            )
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_bytes(audio)
            est_remaining = max(0, candidate["remaining"] - needed_chars)
            print(
                f"Generated {args.output} ({len(audio):,} bytes) using account '{candidate['account']}' "
                f"(~{est_remaining:,} credits left, resets {candidate['next_reset']})."
            )
            return 0
        except urllib.error.HTTPError as exc:
            last_error = f"Account '{candidate['account']}' failed with HTTP {exc.code}"
            continue
        except Exception as exc:  # noqa: BLE001
            last_error = f"Account '{candidate['account']}' failed: {exc}"
            continue

    print(f"All matching accounts failed. Last error: {last_error}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
