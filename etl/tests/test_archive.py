import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from dwarfboard_etl.archive import Activity, current_folder, LADDERS, capture, download, replay


def sample(season="s1"):
    return {
        k: dict(seasonId=season, ladder=label, leaderboards=[
            dict(id=uid, name="Same (Name)", isHardcore=k == "hardcore",
                 level="70", raptureLevel="42", build={"equipmentMods": None, "sigils": None})
            for uid in ("a", "b")
        ]) for k, label in LADDERS.items()
    }


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    @patch("dwarfboard_etl.archive.urlopen")
    def test_queries(self, fetch):
        fetch.return_value.__enter__.return_value.read.return_value = b"{}"
        for key, flags in [("ssf", "false&ssf=true"), ("regular", "false&ssf=false"),
                           ("hardcore", "true&ssf=false")]:
            download(key)
            self.assertTrue(fetch.call_args.args[0].endswith("fellowship=false&hardcore=" + flags))

    def test_order_exit_return_and_noop(self):
        data = sample()
        capture(data, "20261201T000000Z", self.root)
        self.assertTrue(capture(data, "20261201T010000Z", self.root).exists())
        rows = data["ssf"]["leaderboards"]
        rows.reverse()
        path = capture(data, "20261201T020000Z", self.root)
        self.assertEqual(json.loads(path.read_text())["boards"]["ssf"]["changed"], [])
        removed = rows.pop()
        capture(data, "20261201T030000Z", self.root)
        rows.append(dict(removed, name="Renamed", raptureLevel="50"))
        capture(data, "20261201T040000Z", self.root)
        history = [boards for _, boards in replay(self.root / "s1")]
        self.assertEqual([[r["id"] for r in b["ssf"]] for b in history],
                         [["a", "b"], ["a", "b"], ["b", "a"], ["b"], ["b", "a"]])
        self.assertEqual(history[-1]["ssf"], rows)
        self.assertEqual(history[-1]["regular"], sample()["regular"]["leaderboards"])

    def test_activity(self):
        activity = Activity()
        def poll(time, flag):
            rows = [] if flag == "absent" else [{"id": "a", "isOnline": flag}]
            activity.sample(f"20261201T{time}00Z", rows)
            return activity.minutes.get("a")

        self.assertIsNone(poll("0000", False))
        self.assertEqual(poll("0030", False), 0)
        self.assertEqual(poll("0100", True), 15)
        self.assertEqual(poll("0120", True), 35)
        self.assertEqual(poll("0130", False), 40)
        for time, flag in [("0230", True), ("0240", None), ("0250", True),
                           ("0300", "absent"), ("0310", True)]:
            self.assertEqual(poll(time, flag), 40)

    def test_reset_and_missing_parent(self):
        capture(sample(), "20261201T000000Z", self.root)
        new = sample("s2")
        new["ssf"]["leaderboards"][0]["raptureLevel"] = "1"
        capture(new, "20261202T000000Z", self.root)
        self.assertEqual(next(replay(self.root / "s2"))[1]["ssf"][0]["raptureLevel"], "1")
        self.assertEqual(next(replay(self.root / "s1"))[1]["ssf"][0]["raptureLevel"], "42")
        self.assertEqual(current_folder(self.root).name, "s2")
        folder = self.root / "s3"
        folder.mkdir()
        (folder / "20261203T000000Z.json").write_text('{"parent":"missing","seasonId":"s3"}')
        with self.assertRaises(ValueError):
            list(replay(folder))

    def test_reject_invalid_batch_before_write(self):
        for changes in [dict(seasonId="s2"), dict(seasonId=""), dict(ladder="Normal"),
                        dict(leaderboards=[]), dict(leaderboards=[{}])]:
            data = sample()
            data["ssf"].update(changes)
            with self.assertRaises(ValueError):
                capture(data, "20261201T000000Z", self.root)
        self.assertFalse(list(self.root.iterdir()))
