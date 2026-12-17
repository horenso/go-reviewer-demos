"""Offline server and connector checks. Run with python3 -m unittest."""
import json
import threading
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import serve


class ViewerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = serve.make_server(0)
        cls.url = f"http://127.0.0.1:{cls.server.server_port}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def post(self, endpoint, data, origin=None):
        request = Request(self.url + "/api/" + endpoint, json.dumps(data).encode(),
                          {"Content-Type": "application/json", "Origin": origin or self.url})
        with urlopen(request, timeout=5) as response:
            return json.load(response)

    def test_frontend_without_engine(self):
        with urlopen(self.url, timeout=5) as response:
            self.assertIn(b'<html lang="en" data-server>', response.read())
        with self.assertRaises(HTTPError) as error:
            self.post("analyze", {})
        self.assertEqual(error.exception.code, 404)

    @patch("connectors.read")
    def test_pro_list_and_record(self, read):
        key = "pUgyV5QSIJ8cCqTY/qoC4Q=="
        read.return_value = ('<tr><td class="td_ev"><a href="kifucontents.php?id='
                             'pUgyV5QSIJ8cCqTY%2FqoC4Q%3D%3D">Cup</a></td>'
                             '<td class="td_pb">A</td><td class="td_pw">B</td>'
                             '<td class="td_dt">2026-01-01</td></tr>')
        result = self.post("pro", dict(service="KifuDepot"))
        self.assertEqual(result["games"][0]["id"], key)
        read.return_value = '<textarea id="sgf" readonly>(;PB[A&amp;B];B[pd])</textarea>'
        self.assertEqual(self.post("sgf", dict(service="KifuDepot", id=key))["sgf"],
                         "(;PB[A&B];B[pd])")
        with self.assertRaises(HTTPError):
            self.post("sgf", dict(service="KifuDepot", id="../other"))
        self.assertEqual(read.call_count, 2)

    @patch("connectors.read")
    def test_tygem(self, read):
        read.return_value = '<script>var sgf = "(;RD[2026-12-16]PB[김];B[pd])";</script>'
        result = self.post("sgf", dict(service="Tygem", id="38036"))
        read.assert_called_once_with("https://service.tygem.com/service/gibo2/?seq=38036")
        self.assertEqual(result["sgf"], "(;DT[2026-12-16]PB[김];B[pd])")
        read.return_value = "<html>No such replay</html>"
        with self.assertRaises(HTTPError) as error:
            self.post("sgf", dict(service="Tygem", id="1"))
        self.assertEqual(error.exception.code, 400)
        with self.assertRaises(HTTPError) as error:
            self.post("sgf", dict(service="Tygem", id="1&seq=2"))
        self.assertEqual(error.exception.code, 400)
        self.assertEqual(read.call_count, 2)

    @patch("connectors.query")
    def test_ogs(self, query):
        games = [dict(id=i, width=19, height=19, players={}, ended="2026-01-02")
                 for i in range(14)]
        games[1]["players"] = {"black": dict(username="Player", ranking=31, icon="https://user-uploads.online-go.com/a.png")}
        query.side_effect = [{"results": [{"username": "Player", "id": 25}]},
                             {"results": [dict(games[0], private=True), *games[1:3], *games[1:]]}]
        result = self.post("games", dict(service="OGS", name="Player"))
        self.assertEqual([g["id"] for g in result["games"]], list(map(str, range(1, 11))))
        profile = result["games"][0]["profiles"]["black"]
        self.assertEqual(profile["ranking"], 31)
        self.assertEqual(profile["icon"], games[1]["players"]["black"]["icon"])

    @patch("connectors.query")
    def test_ogs_older_page(self, query):
        query.side_effect = [{"results": [{"username": "Player", "id": 25}]},
                             {"results": [], "next": "older"}]
        result = self.post("games", dict(service="OGS", name="Player", page=2))
        self.assertTrue(result["more"])
        self.assertEqual(query.call_args.kwargs["page"], 2)
        self.assertEqual(query.call_args.kwargs["ordering"], "-ended")
        self.assertEqual(query.call_args.kwargs["page_size"], 10)

    @patch("connectors.query")
    def test_fox(self, query):
        games = [dict(chessid=1234567890123456789+i, gameendtime=str(i)) for i in range(12)]
        query.side_effect = [{"uid": "123"}, {"result": 0, "chesslist": games},
                             {"chess": "(;KM[375])"}]
        result = self.post("games", dict(service="Fox", name="Example"))["games"]
        self.assertEqual(len(result), 12)
        self.assertEqual(result[0]["id"], str(games[-1]["chessid"]))
        self.assertEqual(self.post("sgf", result[0])["sgf"], "(;KM[7.5])")

    @patch("kgs.record", return_value="(;SZ[19])")
    @patch("kgs.archive")
    def test_kgs(self, archive, record):
        path = "2024/4/2/White-Black.sgf"
        archive.return_value = [dict(id="game", path=path)]
        data = dict(service="KGS", name="White", login="Viewer", password="fixture")
        result = self.post("games", data)
        archive.assert_called_once_with("White", ("Viewer", "fixture"))
        self.assertNotIn("fixture", json.dumps(result))
        self.assertEqual(self.post("sgf", result["games"][0])["sgf"], "(;SZ[19])")
        record.assert_called_once_with(path)

    def test_origin_and_id_validation(self):
        with self.assertRaises(HTTPError) as error:
            self.post("games", {}, origin="https://example.org")
        self.assertEqual(error.exception.code, 403)
        with self.assertRaises(HTTPError) as error:
            self.post("sgf", dict(service="OGS", id="../other"))
        self.assertEqual(error.exception.code, 400)
