"""Protect the comparison examples in the guide and the live analysis contract."""
import json
from pathlib import Path
import unittest
from unittest.mock import Mock

import serve


class DirectionTests(unittest.TestCase):
    def test_recorded_maps(self):
        page = Path(__file__).with_name("index.html").read_text(encoding="utf-8")
        games = json.loads(page.split('id="recordings" type="application/json">')[1].split('</script>')[0])
        for game in games:
            for row in game.values():
                for move in row["moveInfos"]:
                    self.assertEqual(len(move["ownership"]), len(row["ownership"]))
        for turn, pair in [("13", ["R17", "C17"]), ("16", ["R3", "O3"])]:
            candidates = games[0][turn]["moveInfos"]
            self.assertEqual([m["move"] for m in candidates[:2]], pair)
            self.assertNotEqual(candidates[0]["ownership"], candidates[1]["ownership"])

    def test_query_requests_candidate_maps(self):
        worker = Mock()
        worker.run.return_value = {0: {}}
        serve.analyze(dict(initialPlayer="W", initialStones=[], moves=[], boardXSize=9,
                           boardYSize=9, rules="chinese", komi=7.5), None, worker)
        self.assertTrue(worker.run.call_args.args[0]["includeMovesOwnership"])
