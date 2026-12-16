"""Credential-free reachability probe for candidate data providers, run from THIS machine.

Records DNS resolution, TLS certificate subject/SAN, HTTP status, and response size/hash.
It never sends API keys (except Alpha Vantage's publicly documented `demo` key, which is
only valid for its documented example queries). Output: reports/phase1/provider_reachability.json
"""

from __future__ import annotations

import hashlib
import json
import socket
import ssl
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "phase1" / "provider_reachability.json"

PROBES: list[tuple[str, str]] = [
    ("massive_aggs_no_key", "https://api.massive.com/v2/aggs/ticker/AAPL/range/1/day/2024-01-02/2024-01-05"),
    ("massive_news_no_key", "https://api.massive.com/v2/reference/news?ticker=AAPL&limit=1"),
    ("polygon_legacy_host_no_key", "https://api.polygon.io/v2/aggs/ticker/AAPL/range/1/day/2024-01-02/2024-01-05"),
    ("tiingo_news_no_key", "https://api.tiingo.com/tiingo/news?tickers=aapl"),
    ("alpaca_data_news_no_key", "https://data.alpaca.markets/v1beta1/news?symbols=AAPL&limit=1"),
    ("alpaca_docs", "https://docs.alpaca.markets/us/docs/historical-news-data"),
    ("alphavantage_news_demo_key", "https://www.alphavantage.co/query?function=NEWS_SENTIMENT&tickers=AAPL&apikey=demo"),
    ("sec_edgar_submissions", "https://data.sec.gov/submissions/CIK0000018230.json"),
]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _tls(host: str) -> dict[str, object]:
    info: dict[str, object] = {}
    try:
        info["resolved_ips"] = sorted({a[4][0] for a in socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)})
    except OSError as exc:
        info["dns_error"] = repr(exc)
        return info
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE  # inspect whatever cert is presented, even if wrong
    try:
        with socket.create_connection((host, 443), timeout=15) as s, ctx.wrap_socket(s, server_hostname=host) as t:
            der = t.getpeercert(binary_form=True)
            info["tls_cert_sha256"] = hashlib.sha256(der or b"").hexdigest()
        strict = ssl.create_default_context()
        with socket.create_connection((host, 443), timeout=15) as s, strict.wrap_socket(s, server_hostname=host) as t:
            cert = t.getpeercert() or {}
            info["tls_verified"] = True
            info["tls_san"] = [v for k, v in cert.get("subjectAltName", ()) if k == "DNS"][:8]
    except ssl.SSLCertVerificationError as exc:
        info["tls_verified"] = False
        info["tls_error"] = str(exc)[:300]
    except OSError as exc:
        info["tls_verified"] = False
        info["tls_error"] = repr(exc)[:300]
    return info


def probe(name: str, url: str) -> dict[str, object]:
    host = urlparse(url).hostname or ""
    rec: dict[str, object] = {"probe": name, "url": url, "host": host, "requested_utc": _now(), **_tls(host)}
    req = urllib.request.Request(url, headers={"User-Agent": "marketpulse-research-probe/0.1 (research)"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read()
            rec["http_status"] = resp.status
    except urllib.error.HTTPError as exc:
        body = exc.read()
        rec["http_status"] = exc.code
    except Exception as exc:  # network-level failure is itself a finding
        rec["http_error"] = f"{type(exc).__name__}: {str(exc)[:300]}"
        return rec
    rec["response_bytes"] = len(body)
    rec["response_sha256"] = hashlib.sha256(body).hexdigest()
    try:
        parsed = json.loads(body)
        if isinstance(parsed, dict):
            rec["json_top_level_keys"] = sorted(parsed)[:20]
            for k in ("status", "message", "error", "detail", "Information", "Note"):
                if k in parsed and isinstance(parsed[k], str):
                    rec[f"json_{k}"] = parsed[k][:300]
            if isinstance(parsed.get("feed"), list) and parsed["feed"]:
                rec["sample_item_keys"] = sorted(parsed["feed"][0])
                rec["sample_time_published"] = parsed["feed"][0].get("time_published")
        elif isinstance(parsed, list):
            rec["json_list_len"] = len(parsed)
    except ValueError:
        rec["body_prefix"] = body[:160].decode("utf-8", "replace")
    rec["completed_utc"] = _now()
    return rec


def main() -> int:
    results = [probe(n, u) for n, u in PROBES]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"generated_utc": _now(), "credentials_sent": False,
                               "note": "Run from the project owner's workstation network.",
                               "results": results}, indent=2) + "\n", encoding="utf-8")
    for r in results:
        print(r["probe"], r.get("http_status", r.get("http_error")), "tls_verified=", r.get("tls_verified"), r.get("resolved_ips"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
