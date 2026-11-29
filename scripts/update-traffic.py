#!/usr/bin/env python3
"""Update data/traffic.json from the official GCP numbers and push to GitHub.

Runs on vpn-tw via cron (daily is enough). Requires:
  - this repo cloned on the VM (e.g. ~/vpn-traffic-site)
  - a deploy key with write access added to the repo, configured for
    github.com on this machine (see README.md)
  - scripts/vpn-traffic-official.py next to this file

It re-runs the official Cloud Monitoring query, upserts today's snapshot
in data/traffic.json, and pushes only when the numbers changed.
"""
import json
import subprocess
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "traffic.json"
OFFICIAL = ROOT / "scripts" / "vpn-traffic-official.py"
CST = timezone(timedelta(hours=8))


def run(cmd, **kw):
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, **kw)


def main():
    out = run([sys.executable, str(OFFICIAL)])
    if out.returncode != 0:
        print(out.stdout, file=sys.stderr)
        print(out.stderr, file=sys.stderr)
        sys.exit(1)
    values = {}
    for line in out.stdout.strip().splitlines():
        parts = line.split()
        if len(parts) == 2:
            values[parts[0]] = round(float(parts[1]), 2)

    now = datetime.now(CST)
    data = json.loads(DATA.read_text())
    data["month"] = now.strftime("%Y-%m")
    today = now.strftime("%Y-%m-%d")
    hhmm = now.strftime("%H:%M")
    snap = {"date": today, "time": hhmm,
            "taiwan": values.get("taiwan", 0.0),
            "hongkong": values.get("hongkong", 0.0),
            "singapore": values.get("singapore", 0.0)}
    snaps = [s for s in data.get("snapshots", [])
             if not (s.get("date") == today and s.get("time") == hhmm)]
    snaps.append(snap)
    snaps.sort(key=lambda s: (s["date"], s.get("time", "")))
    data["snapshots"] = snaps
    data["updatedAt"] = now.strftime("%Y-%m-%dT%H:%M:%S+08:00")
    DATA.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")

    run(["git", "add", "data/traffic.json"])
    if run(["git", "diff", "--cached", "--quiet"]).returncode == 0:
        print("no change")
        return
    commit = run(["git", "commit", "-m", f"traffic: {today} {hhmm}"])
    if commit.returncode != 0:
        print(commit.stdout, file=sys.stderr)
        print(commit.stderr, file=sys.stderr)
        sys.exit(1)
    push = run(["git", "push"])
    if push.returncode != 0:
        print(push.stdout, file=sys.stderr)
        print(push.stderr, file=sys.stderr)
        sys.exit(1)
    print(f"pushed {today}: {values}")


if __name__ == "__main__":
    main()
