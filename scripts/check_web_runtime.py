"""Run inside a venv holding only requirements-web.txt."""

from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def main() -> None:
    # PyYAML is not listed: uvicorn[standard] installs it. It must still not be imported.
    for module in ("duckdb", "polars", "pytest"):
        if importlib.util.find_spec(module) is not None:
            raise SystemExit(f"{module} must not be installed in the web environment")

    blueprint = (ROOT / "render.yaml").read_text(encoding="utf-8")
    for required in (
        r"type: web",
        r"runtime: python",
        r"plan: free",
        r"healthCheckPath: /health",
        r"--host 0\.0\.0\.0 --port \$PORT",
    ):
        if not re.search(required, blueprint):
            raise SystemExit(f"render.yaml is missing: {required}")

    from packet_sla_audit.api import app

    leaked = {"duckdb", "polars", "yaml", "pytest"} & set(sys.modules)
    if leaked:
        raise SystemExit(f"web app imported: {sorted(leaked)}")

    paths = set(app.openapi()["paths"])
    expected = {"/health", "/", "/scenarios", "/reports/{scenario_id}",
                "/reports/{scenario_id}/handover", "/diff"}
    if not expected <= paths:
        raise SystemExit(f"missing routes: {expected - paths}")
    print("web runtime OK")


if __name__ == "__main__":
    main()
