"""Optional local analysis for the SGF viewer. Python 3.9+."""
import getpass
import kgs
import json
import subprocess
import sys
from urllib.parse import urlencode
from urllib.request import urlopen
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ADDRESS = "127.0.0.1:8765"


kgs_account = None


def kgs_lookup(data):
    if not isinstance(data, dict) or not kgs_account:
        raise ValueError("Start the viewer with python3 serve.py --kgs.")
    try:
        if "path" in data:
            return {"sgf": kgs.record(data["path"])}
        return {"games": kgs.archive(data["name"], kgs_account)}
    except (OSError, json.JSONDecodeError):
        return {"error": "KGS could not return this archive or record. Try again later."}


def fox_user(data):
    name = data.get("name") if isinstance(data, dict) else None
    if not isinstance(name, str) or not 1 <= len(name.strip()) <= 80:
        raise ValueError("Enter a Fox username.")
    query = urlencode({"srcuid": 0, "username": name.strip()})
    try:
        with urlopen("https://newframe.foxwq.com/cgi/QueryUserInfoPanel?" + query,
                     timeout=15) as response:
            user = json.loads(response.read(100000))
    except (OSError, ValueError):
        return {"error": "Fox username lookup is unavailable. Try again later."}
    uid = str(user.get("uid", "")) if isinstance(user, dict) else ""
    if not uid.isdecimal() or uid == "0":
        return {"error": "No matching Fox username."}
    return {"uid": uid}


def analyze(data):
    # Only accept board data. Engine flags and executable are local choices.
    query = {key: data[key] for key in (
        "initialPlayer", "initialStones", "moves", "boardXSize", "boardYSize",
        "rules", "komi")}
    size = len(query["moves"])
    query.update(id="viewer", maxVisits=64, includeOwnership=True,
                 includeOwnershipStdev=True, includePolicy=True,
                 analyzeTurns=list(range(max(0, size - 1), size + 1)))
    command = [sys.argv[1], "analysis", "-model", sys.argv[2], "-config", sys.argv[3],
               "-override-config", "reportAnalysisWinratesAs=BLACK,numAnalysisThreads=1"]
    result = subprocess.run(command, input=json.dumps(query) + "\n",
                            text=True, stdout=subprocess.PIPE, timeout=180, check=True)
    rows = {}
    for line in result.stdout.splitlines():
        row = json.loads(line)
        if "error" in row:
            raise ValueError(row["error"])
        if "rootInfo" in row:
            rows[row["turnNumber"]] = row
    if sorted(rows) != query["analyzeTurns"]:
        raise ValueError("Incomplete KataGo response")
    return rows


class Viewer(BaseHTTPRequestHandler):
    def reply(self, body, mime):
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get("Host") != ADDRESS or self.path != "/":
            return self.send_error(404)
        page = Path(__file__).with_name("index.html").read_bytes()
        flags = b" data-directory" + (b" data-local" if len(sys.argv) == 4 else b"")
        if kgs_account:
            flags += b" data-kgs"
        self.reply(page.replace(b'<html lang="en"', b'<html lang="en"' + flags), "text/html")

    def do_POST(self):
        routes = {"/fox-user": fox_user, "/kgs": kgs_lookup}
        if len(sys.argv) == 4:
            routes["/analyze"] = analyze
        if (self.path not in routes or self.headers.get("Host") != ADDRESS
                or self.headers.get("Origin") != "http://" + ADDRESS
                or self.headers.get("Content-Type") != "application/json"):
            return self.send_error(403)
        try:
            length = int(self.headers["Content-Length"])
            if not 0 < length < 100000:
                raise ValueError("Invalid request size")
            rows = routes[self.path](json.loads(self.rfile.read(length)))
            self.reply(json.dumps(rows).encode(), "application/json")
        except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as err:
            self.reply(json.dumps({"error": str(err)}).encode(), "application/json")


if __name__ == "__main__":
    if "--kgs" in sys.argv:
        sys.argv.remove("--kgs")
        kgs_account = (input("Your KGS login name: ").strip(), getpass.getpass("KGS password: "))
    if len(sys.argv) not in (1, 4):
        sys.exit("Usage: python3 serve.py [--kgs] [KATAGO MODEL CONFIG]")
    print("Open http://" + ADDRESS)
    HTTPServer(("127.0.0.1", 8765), Viewer).serve_forever()
