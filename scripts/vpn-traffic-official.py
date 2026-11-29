#!/usr/bin/env python3
"""vpn-traffic-official.py — official monthly egress per GCP VPN node.

Runs on any of the VPN VMs (Debian 12, python3 only, no extra packages).
Uses the VM's own service-account token from the metadata server to query
Cloud Monitoring for compute.googleapis.com/instance/network/sent_bytes_count
(the same metric GCP bills on), summed per node from the 1st of the month
(UTC) to now. No process stays running; run it whenever you want a reading.

Output lines are Space paste-import compatible, e.g.:
  taiwan 12.40
  hongkong 3.10
  singapore 0.80

Usage: copy to vpn-tw (any node works, it queries the whole project),
  chmod +x vpn-traffic-official.py, then:
  ./vpn-traffic-official.py
Paste the three lines into the "VPN 流量监督" Space (or type them in).

If it fails with HTTP 403, the VM's access scopes lack monitoring.read.
Fix: stop the instance in the console, set Access scopes to
"Allow full access to all Cloud APIs", start it again, re-run.
"""
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

META = "http://metadata.google.internal/computeMetadata/v1"
ZONE_TO_NAME = {
    "asia-east1-b": "taiwan",
    "asia-east2-b": "hongkong",
    "asia-southeast1-b": "singapore",
}
GIB = 1024 ** 3


def meta_get(path):
    req = urllib.request.Request(META + path, headers={"Metadata-Flavor": "Google"})
    with urllib.request.urlopen(req, timeout=10) as r:
        return r.read().decode()


def api_get(url, token):
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + token})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        print(f"error: HTTP {e.code}\n{body}", file=sys.stderr)
        if e.code == 403:
            print(
                "提示：403 通常是这台机器的访问范围（access scopes）里没有 "
                "monitoring.read。修法：先停止这台实例，在控制台把它改成"
                "“允许全面访问所有 Cloud API”，再启动重跑。",
                file=sys.stderr,
            )
        sys.exit(1)


def main():
    token = json.loads(meta_get("/instance/service-accounts/default/token"))["access_token"]
    project = meta_get("/project/project-id")

    now = datetime.now(timezone.utc)
    start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    fmt = lambda d: d.strftime("%Y-%m-%dT%H:%M:%SZ")

    filt = 'metric.type="compute.googleapis.com/instance/network/sent_bytes_count"'
    params = {
        "filter": filt,
        "interval.startTime": fmt(start),
        "interval.endTime": fmt(now),
        "aggregation.alignmentPeriod": "86400s",
        "aggregation.perSeriesAligner": "ALIGN_DELTA",
        "pageSize": 500,
    }
    totals = {}  # zone -> bytes
    url = (
        "https://monitoring.googleapis.com/v3/projects/"
        + urllib.parse.quote(project, safe="")
        + "/timeSeries?"
        + urllib.parse.urlencode(params)
    )
    while url:
        data = api_get(url, token)
        for series in data.get("timeSeries", []):
            zone = series.get("resource", {}).get("labels", {}).get("zone", "")
            if zone not in ZONE_TO_NAME:
                continue
            for point in series.get("points", []):
                value = point.get("value", {}).get("int64Value")
                if value is not None:
                    totals[zone] = totals.get(zone, 0) + int(value)
        page_token = data.get("nextPageToken")
        if not page_token:
            break
        url = (
            "https://monitoring.googleapis.com/v3/projects/"
            + urllib.parse.quote(project, safe="")
            + "/timeSeries?"
            + urllib.parse.urlencode({**params, "pageToken": page_token})
        )

    for zone, name in ZONE_TO_NAME.items():
        print(f"{name} {totals.get(zone, 0) / GIB:.2f}")


if __name__ == "__main__":
    main()
