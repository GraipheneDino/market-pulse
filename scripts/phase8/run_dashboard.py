"""Start the read-only API (uvicorn) and the Streamlit UI, both bound to 127.0.0.1 (D-021).

    .venv/Scripts/python scripts/phase8/run_dashboard.py [--config configs/dashboard/v1.yaml] [--api-only]

Equivalent manual commands (two terminals):
    .venv/Scripts/python -m uvicorn --factory marketpulse.api.app:create_app --host 127.0.0.1 --port 8765
    .venv/Scripts/python -m streamlit run app/Home.py --server.address 127.0.0.1 --server.port 8501
(set PYTHONPATH=src for the first command).
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=str(ROOT / "configs/dashboard/v1.yaml"))
    ap.add_argument("--api-only", action="store_true")
    a = ap.parse_args()
    cfg = yaml.safe_load(Path(a.config).read_text(encoding="utf-8"))
    srv = cfg["server"]
    host = srv["api_host"]
    if host != "127.0.0.1" or srv["ui_host"] != "127.0.0.1":
        print("refusing: the dashboard is owner-only and must bind to 127.0.0.1 (D-021, D-025)", file=sys.stderr)
        return 2
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src"),
           "MARKETPULSE_SERVING_ROOT": str(ROOT / cfg["store_root"]),
           "MARKETPULSE_DASHBOARD_CONFIG": str(Path(a.config).resolve()),
           "MARKETPULSE_API_URL": f"http://{host}:{srv['api_port']}"}
    procs = [subprocess.Popen([sys.executable, "-m", "uvicorn", "--factory", "marketpulse.api.app:create_app",
                               "--host", host, "--port", str(srv["api_port"])], cwd=ROOT, env=env)]
    print(f"API  http://{host}:{srv['api_port']}/api/v1/system/health")
    if not a.api_only:
        procs.append(subprocess.Popen([sys.executable, "-m", "streamlit", "run", str(ROOT / "app/Home.py"),
                                       "--server.address", srv["ui_host"], "--server.port", str(srv["ui_port"]),
                                       "--server.headless", "true", "--browser.gatherUsageStats", "false"],
                                      cwd=ROOT, env=env))
        print(f"UI   http://{srv['ui_host']}:{srv['ui_port']}")
    try:
        while all(p.poll() is None for p in procs):
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        for p in procs:
            p.terminate()
    return max((p.wait() or 0) for p in procs)


if __name__ == "__main__":
    sys.exit(main())
