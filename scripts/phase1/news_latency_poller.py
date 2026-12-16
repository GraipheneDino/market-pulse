"""After-close news first-observed poller (measures provider delivery latency vs the 20:00 ET cutoff).

Design (Phase 1 latency test, D-003 evidence):
  - Run on >= 10 XNYS sessions incl. >= 1 early close, e.g. via Task Scheduler at 15:45 ET.
  - From 16:00 to 23:00 ET (and once at 09:00 ET next morning to catch late arrivals),
    poll /v2/reference/news every `--interval` seconds for articles with
    published_utc >= session 12:00 ET, newest first, following next_url until already-seen ids.
  - Every new article id is written ONCE with provider_published_at, first_observed_at,
    ingested_at, provider_id, article_id, forecast_cutoff_at (FirstSeenStore, append-only).
  - Analysis: providers.latency.cutoff_completeness per session; reported in NEWS_TIMESTAMP_AUDIT.md.

Basic plan allows 5 calls/min -> default interval 60 s leaves headroom for pagination.
Without MARKETPULSE_MASSIVE_API_KEY the script records BLOCKED and exits.

Usage: .venv/Scripts/python -I scripts/phase1/news_latency_poller.py --session 2026-12-16 [--interval 60]
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import date, datetime, time as dtime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from marketpulse.core.calendar import NEW_YORK, cutoff_utc, is_session, next_session  # noqa: E402
from marketpulse.providers.latency import FirstSeenStore, ObservedArticle  # noqa: E402
from marketpulse.providers.massive import ENV_KEY, MassiveClient, MissingCredentials  # noqa: E402

STORE_DIR = ROOT / "data" / "raw" / "massive_latency"
STATUS = ROOT / "reports" / "phase1" / "news_latency_status.json"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--session", type=date.fromisoformat, required=True)
    ap.add_argument("--interval", type=int, default=60)
    ap.add_argument("--until-local", default="23:00")
    args = ap.parse_args()
    if not is_session(args.session):
        raise SystemExit(f"{args.session} is not an XNYS session")
    try:
        client = MassiveClient(min_interval_s=12.5)
    except MissingCredentials:
        STATUS.parent.mkdir(parents=True, exist_ok=True)
        STATUS.write_text(json.dumps({"status": "BLOCKED", "reason": f"{ENV_KEY} not set", "checked_utc": _now(),
                                      "sessions_measured": 0}, indent=2) + "\n", encoding="utf-8")
        print("BLOCKED: no credentials")
        return 0

    cut = cutoff_utc(args.session).isoformat()
    since = datetime.combine(args.session, dtime(12), tzinfo=NEW_YORK).astimezone(timezone.utc)
    hh, mm = (int(x) for x in args.until_local.split(":"))
    stop = datetime.combine(args.session, dtime(hh, mm), tzinfo=NEW_YORK).astimezone(timezone.utc)
    store = FirstSeenStore(STORE_DIR / f"{args.session}.jsonl")
    polls = 0
    while datetime.now(timezone.utc) <= stop:
        rec = client.news(None, since.strftime("%Y-%m-%dT%H:%M:%SZ"), None, limit=1000, order="desc")
        polls += 1
        while True:
            body = rec.body if isinstance(rec.body, dict) else {}
            new = 0
            for a in body.get("results") or []:
                seen_at = rec.received_at_utc or _now()
                art = ObservedArticle("massive", str(a.get("id")), str(a.get("published_utc")), seen_at, _now(),
                                      cut, rec.request_id, tuple(a.get("tickers") or ()))
                new += int(store.add(art))
            nxt = body.get("next_url")
            if not nxt or new == 0:
                break
            rec = client.follow("news:page", nxt)
        time.sleep(args.interval)
    print(json.dumps({"session": str(args.session), "cutoff_utc": cut, "polls": polls,
                      "next_session": str(next_session(args.session))}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
