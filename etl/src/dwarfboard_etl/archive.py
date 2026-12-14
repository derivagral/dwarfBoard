"""One atomic, replayable capture across the three current ladders."""
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen

BASE = "http://loadbalancer-prod-1ac6c83-453346156.us-east-1.elb.amazonaws.com/leaderboards/scores/"
LADDERS = {"regular": "Normal", "hardcore": "Hardcore", "ssf": "Solo Self-Found"}
ROOT = Path("etl/data/seasons")


def download(key):
    flags = f"hardcore={str(key == 'hardcore').lower()}&ssf={str(key == 'ssf').lower()}"
    with urlopen(f"{BASE}?fellowship=false&{flags}", timeout=30) as response:
        return json.load(response)


def validate(key, data):
    season = data.get("seasonId")
    if not isinstance(season, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", season) or season == "unknown":
        raise ValueError("Invalid season")
    rows = data.get("leaderboards")
    if data.get("ladder") != LADDERS[key] or not isinstance(rows, list) or not rows:
        raise ValueError(f"Unexpected or empty {key} ladder")
    ids = set()
    for row in rows:
        uid = row.get("id")
        if not isinstance(uid, str) or not uid.strip() or uid in ids or not row.get("name"):
            raise ValueError(f"Invalid or duplicate identity in {key}")
        ids.add(uid)
        if row.get("isHardcore") is not (key == "hardcore"):
            raise ValueError(f"Hardcore mismatch in {key}")
        for field in ("raptureLevel", "level"):
            if not str(row.get(field)).isdigit():
                raise ValueError(f"Missing or invalid {field}")
    return season


class Activity:
    """Integrate adjacent boolean samples for one league, skipping long gaps."""

    def __init__(self):
        self.previous = {}
        self.time = None
        self.minutes = {}

    def sample(self, stamp, entries):
        now = datetime.strptime(stamp, "%Y%m%dT%H%M%SZ")
        elapsed = (now - self.time).total_seconds() / 60 if self.time else 0
        current = {e["id"]: e["isOnline"] for e in entries if isinstance(e.get("isOnline"), bool)}
        if 0 < elapsed <= 45:
            for uid in current.keys() & self.previous.keys():
                weight = (current[uid] + self.previous[uid]) / 2
                self.minutes[uid] = self.minutes.get(uid, 0) + elapsed * weight
        self.previous, self.time = current, now


def current_folder(root=ROOT):
    latest = max(root.glob("*/*.json"), key=lambda path: path.stem, default=None)
    if latest is None:
        raise ValueError("No snapshots")
    return latest.parent


def delta(previous, rows):
    old = {r["id"]: r for r in previous}
    order = [r["id"] for r in rows]
    patch = {"changed": [r for r in rows if old.get(r["id"]) != r]}
    if order != list(old):
        patch["order"] = order
    return patch


def replay(folder):
    boards = {key: [] for key in LADDERS}
    parent = None
    for path in sorted(folder.glob("*.json")):
        batch = json.loads(path.read_text(encoding="utf8"))
        if batch["parent"] != parent or batch["seasonId"] != folder.name:
            raise ValueError(f"Broken snapshot chain at {path}")
        for key in LADDERS:
            patch = batch["boards"][key]
            by_id = {r["id"]: r for r in boards[key]}
            by_id.update((r["id"], r) for r in patch["changed"])
            boards[key] = [by_id[i] for i in patch.get("order", by_id)]
        parent = path.stem
        yield parent, boards.copy()


def capture(data, stamp, root=ROOT):
    seasons = {validate(k, data[k]) for k in LADDERS}
    if len(seasons) != 1:
        raise ValueError("Season rollover in progress, retry later")
    season = seasons.pop()
    folder = root / season
    parent, previous = None, {key: [] for key in LADDERS}
    for parent, previous in replay(folder):
        pass
    if parent and stamp <= parent:
        raise ValueError("Capture must be newer than previous snapshot")
    patches = {k: delta(previous[k], data[k]["leaderboards"]) for k in LADDERS}
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"{stamp}.json"
    batch = {"seasonId": season, "parent": parent, "boards": patches}
    temp = target.with_suffix(".tmp")
    temp.write_text(json.dumps(batch, separators=(",", ":")), encoding="utf8")
    temp.replace(target)
    return target


if __name__ == "__main__":
    data = {k: download(k) for k in LADDERS}
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    print(capture(data, stamp))
