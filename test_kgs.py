import unittest
from unittest.mock import patch
from io import BytesIO

import kgs


class KgsTests(unittest.TestCase):
    def test_latest_finished_matches(self):
        games = [
            dict(timestamp=f"2014-11-{day:02d}T12:00:00Z", size=19, score="W+7.5",
                 players={"white": {"name": "fbp"}, "black": {"name": "Star7d"}})
            for day in range(1, 19)
        ]
        for flag in ({"private": True}, {"inPlay": True}, {"gameType": "review"}):
            games.append(dict(games[17], revision=1, **flag))
        games.insert(0, games[17].copy())
        games[1].pop("score")
        rows = kgs.summaries(games)
        self.assertEqual(len(rows), 17)
        self.assertEqual(rows[0]["path"], "2014/11/18/fbp-Star7d.sgf")
        self.assertEqual(rows[-1]["date"], "2014-11-02T12:00:00Z")

    def test_invalid_record_path(self):
        with self.assertRaises(ValueError):
            kgs.record("../access")

    @patch("kgs.build_opener")
    def test_logs_out_after_missing_archive(self, opener):
        client = opener.return_value
        client.open.side_effect = [
            BytesIO(), BytesIO(b'{"messages":[{"type":"LOGIN_SUCCESS"}]}'),
            BytesIO(), BytesIO(b'{"messages":[{"type":"ARCHIVE_NONEXISTANT"}]}'),
            BytesIO(),
        ]
        with self.assertRaisesRegex(ValueError, "No matching"):
            kgs.archive("missing", ("fixture", "fixture"))
        self.assertIn(b"LOGOUT", client.open.call_args.args[0].data)
