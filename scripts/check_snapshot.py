"""Repeat the freshness check on a trusted runner, outside the compute job."""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from market_clock import snapshot_issue

if __name__ == "__main__":
    issue = snapshot_issue(json.loads(Path(sys.argv[1]).read_bytes()), datetime.now(timezone.utc))
    if issue:
        raise SystemExit("Snapshot rejected: " + issue)
