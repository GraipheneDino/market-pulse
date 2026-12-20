"""Start the live project monitor (Streamlit) on 127.0.0.1 (operator tool, D-054).

    .venv/Scripts/python scripts/monitor/run_monitor.py [--port 8502]

Equivalent manual command:
    .venv/Scripts/python -m streamlit run app/monitor/Monitor.py --server.address 127.0.0.1 --server.port 8502
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HOST = "127.0.0.1"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=8502)
    a = ap.parse_args(argv)
    print(f"Monitor  http://{HOST}:{a.port}")
    cmd = [sys.executable, "-m", "streamlit", "run", str(ROOT / "app" / "monitor" / "Monitor.py"),
           "--server.address", HOST, "--server.port", str(a.port), "--server.headless", "true",
           "--browser.gatherUsageStats", "false"]
    try:
        return subprocess.call(cmd, cwd=ROOT)
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main())
