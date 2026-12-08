"""Track remaining character credits across multiple ElevenLabs accounts."""

from __future__ import annotations

import csv
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
ENV_FILE = BASE_DIR / ".env"
HISTORY_FILE = BASE_DIR / "credits_history.csv"
SUBSCRIPTION_URL = "https://api.elevenlabs.io/v1/user/subscription"
KEY_PREFIX = "ELEVENLABS_KEY_"


def load_account_keys() -> dict[str, str]:
    """Load ELEVENLABS_KEY_<NAME> entries from .env and process environment."""
    keys: dict[str, str] = {}

    if ENV_FILE.exists():
        for raw_line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            name, value = line.split("=", 1)
            name = name.strip()
            value = value.strip().strip('"').strip("'")
            if name.startswith(KEY_PREFIX) and value and not value.startswith("your_"):
                label = name[len(KEY_PREFIX) :]
                if label:
                    keys[label] = value

    for name, value in os.environ.items():
        if name.startswith(KEY_PREFIX) and value:
            label = name[len(KEY_PREFIX) :]
            if label:
                keys[label] = value

    return dict(sorted(keys.items()))


def fetch_subscription(api_key: str) -> dict:
    """Fetch subscription details for a single ElevenLabs API key."""
    req = urllib.request.Request(
        SUBSCRIPTION_URL,
        headers={
            "xi-api-key": api_key,
            "Accept": "application/json",
        },
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def format_reset(unix_ts: int | None) -> str:
    """Format a Unix timestamp as an ISO date in local time."""
    if not unix_ts:
        return "N/A"
    dt = datetime.fromtimestamp(unix_ts, tz=timezone.utc).astimezone()
    return dt.strftime("%Y-%m-%d %H:%M")


def append_history(rows: list[dict]) -> None:
    """Append account credit snapshots to credits_history.csv."""
    file_exists = HISTORY_FILE.exists()
    fieldnames = [
        "timestamp",
        "account",
        "tier",
        "status",
        "used",
        "limit",
        "remaining",
        "next_reset",
        "error",
    ]
    with HISTORY_FILE.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    keys = load_account_keys()
    if not keys:
        print(
            f"No ElevenLabs account keys found.\n"
            f"Add entries like `ELEVENLABS_KEY_MAIN=<api_key>` to:\n  {ENV_FILE}",
            file=sys.stderr,
        )
        return 1

    now_iso = datetime.now().astimezone().isoformat(timespec="seconds")
    results: list[dict] = []

    for account, api_key in keys.items():
        try:
            sub = fetch_subscription(api_key)
            used = int(sub.get("character_count", 0))
            limit = int(sub.get("character_limit", 0))
            remaining = max(0, limit - used)
            results.append(
                {
                    "timestamp": now_iso,
                    "account": account,
                    "tier": sub.get("tier", "unknown"),
                    "status": sub.get("status", "unknown"),
                    "used": used,
                    "limit": limit,
                    "remaining": remaining,
                    "next_reset": format_reset(sub.get("next_character_count_reset_unix")),
                    "error": "",
                }
            )
        except urllib.error.HTTPError as exc:
            results.append(
                {
                    "timestamp": now_iso,
                    "account": account,
                    "tier": "-",
                    "status": "error",
                    "used": 0,
                    "limit": 0,
                    "remaining": 0,
                    "next_reset": "-",
                    "error": f"HTTP {exc.code}",
                }
            )
        except Exception as exc:  # noqa: BLE001
            results.append(
                {
                    "timestamp": now_iso,
                    "account": account,
                    "tier": "-",
                    "status": "error",
                    "used": 0,
                    "limit": 0,
                    "remaining": 0,
                    "next_reset": "-",
                    "error": str(exc),
                }
            )

    results.sort(key=lambda r: (r["next_reset"] in ("-", "N/A"), r["next_reset"], r["account"]))

    append_history(results)

    print(f"ElevenLabs Credits ({now_iso})")
    print("-" * 82)
    print(f"{'Account':<16} {'Tier':<12} {'Used':>10} {'Limit':>10} {'Remaining':>11} {'Next Reset':<17}")
    print("-" * 82)
    total_remaining = 0
    for row in results:
        if row["error"]:
            print(f"{row['account']:<16} {'ERROR':<12} {'-':>10} {'-':>10} {'-':>11} {row['error']}")
        else:
            total_remaining += row["remaining"]
            print(
                f"{row['account']:<16} {row['tier']:<12} "
                f"{row['used']:>10,} {row['limit']:>10,} {row['remaining']:>11,} {row['next_reset']:<17}"
            )
    print("-" * 82)
    print(f"Total remaining across {len(results)} account(s): {total_remaining:,}")
    print(f"History logged to: {HISTORY_FILE}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
