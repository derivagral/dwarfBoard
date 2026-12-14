"""Build an offline index and independently playable UTC days for Pages."""
import json
from collections import defaultdict
from pathlib import Path

from dwarfboard_etl.archive import Activity, current_folder, delta, replay
from dwarfboard_etl.leaderboard import (
    _extract_dungeons, _split_name,
)

PUBLIC = Path("client/public")


def player(entry, first, stamp, activity):
    uid = entry["id"]
    account, character = _split_name(entry["name"])
    build = entry.get("build") or {}
    sigils = build.get("sigils") or {}
    dungeons = _extract_dungeons(entry)
    for name in dungeons:
        first.setdefault(name, stamp)
    row = dict(id=uid, account=account, character=character, stance=build.get("stance"),
               subclass=build.get("subclass"), primary=sigils.get("primary"),
               secondary=sigils.get("secondary"), buildScore=int(entry["level"]),
               ruptureLevel=int(entry["raptureLevel"]), zone=entry.get("zone"),
               isOnline=entry.get("isOnline"), dungeons=dungeons,
               dungeonFirstSeen={k: first[k] for k in dungeons})
    row["seenMinutesEstimate"] = round(activity.minutes.get(uid, -1), 2)
    return row


def observations():
    folder = current_folder()
    for stamp, boards in replay(folder):
        for league, rows in boards.items():
            yield folder.name, league, stamp, rows


def main():
    (PUBLIC / "boards").mkdir(parents=True, exist_ok=True)
    index = defaultdict(lambda: defaultdict(list))
    first_seen = defaultdict(dict)
    activity = defaultdict(Activity)
    previous = {}
    days = defaultdict(list)
    for season, league, stamp, entries in observations():
        key = season, league
        activity[key].sample(stamp, entries)
        rows = [player(e, first_seen[season, league, e["id"]], stamp, activity[key]) for e in entries]
        day = stamp[:8]
        filename = f"boards/{season}-{league}-{day}.json"
        if filename not in days:
            previous[key] = []
        days[filename].append(dict(stamp=stamp, **delta(previous[key], rows)))
        previous[key] = rows
        index[season][league].append(stamp)

    if not index:
        raise ValueError("No snapshot data")
    for old in (PUBLIC / "boards").glob("*.json"):
        if f"boards/{old.name}" not in days:
            old.unlink()
    for name, frames in days.items():
        (PUBLIC / name).write_text(json.dumps(frames, separators=(",", ":")), encoding="utf8")
    (PUBLIC / "leaderboard.json").write_text(json.dumps(index, indent=2), encoding="utf8")
    print(f"Built {len(days)} league days across {len(index)} seasons")


if __name__ == "__main__":
    main()
