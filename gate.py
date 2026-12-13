"""Decides whether a scheduled run has to collect news now.
News must be ready by 09:00 and 18:00 Sofia time. GitHub may skip or delay scheduled runs, so the workflow
tries every 30 minutes and this check lets a run through only if no update has happened since the latest slot
(08:00 or 17:00 Sofia time) began. A missed run is therefore made up by the next attempt."""
import json
import os
import sys
from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

SOFIA = ZoneInfo("Europe/Sofia")
SLOTS = (time(8, 0), time(17, 0))  # collection starts here, so the news is ready by 09:00 and 18:00

def latest_slot(now):
    local = now.astimezone(SOFIA)
    starts = [datetime.combine(local.date() + timedelta(days=d), t, SOFIA) for d in (-1, 0) for t in SLOTS]
    return max(s for s in starts if s <= local).astimezone(timezone.utc)

def due(now, updated):
    """True if news has not been collected since the latest slot started."""
    return updated is None or updated < latest_slot(now)

def read_updated(path="data/news.json"):
    try:
        with open(path, encoding="utf-8") as f:
            return datetime.fromisoformat(json.load(f)["updated"])
    except (OSError, KeyError, ValueError):
        return None

if __name__ == "__main__":
    event = sys.argv[1] if len(sys.argv) > 1 else "schedule"
    go = event != "schedule" or due(datetime.now(timezone.utc), read_updated())
    line = "go=" + ("yes" if go else "no")
    print(line)
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as out:
            out.write(line + "\n")
