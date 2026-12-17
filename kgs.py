"""KGS JSON archive client. See https://www.gokgs.com/json/protocol.html."""
import json
import re
from contextlib import suppress
from datetime import date
from http.cookiejar import CookieJar
from urllib.request import build_opener, HTTPCookieProcessor, Request, urlopen

API = "https://www.gokgs.com/json/access"
FILES = "https://files.gokgs.com/games/"
PATH = re.compile(r"[0-9]{4}/[0-9]{1,2}/[0-9]{1,2}/[a-zA-Z0-9_]+-[a-zA-Z0-9_]+(?:-[0-9]+)?\.sgf")


def summaries(games):
    rows = {}
    for game in sorted(games, key=lambda g: g["timestamp"], reverse=True):
        if (game.get("private") or game.get("inPlay") or "score" not in game
                or game.get("gameType") in ("review", "rengo_review", "demonstration")):
            continue
        players = game["players"]
        if not all(players.get(color) for color in ("black", "white")):
            continue
        black, white = (players[c]["name"] for c in ("black", "white"))
        day = date.fromisoformat(game["timestamp"][:10])
        revision = int(game.get("revision") or 0)
        suffix = f"-{revision + 1}" if revision else ""
        path = f"{day.year}/{day.month}/{day.day}/{white}-{black}{suffix}.sgf"
        if PATH.fullmatch(path):
            rows[path] = dict(path=path, black=black, white=white, date=game["timestamp"],
                              size=game.get("size"), id=game["timestamp"],
                              profiles={c: {"rank": players[c].get("rank")} for c in ("black", "white")})
    return list(rows.values())


def archive(name, account):
    if not re.fullmatch(r"[a-zA-Z0-9_]{1,20}", name):
        raise ValueError("Enter a KGS username.")
    client = build_opener(HTTPCookieProcessor(CookieJar()))

    def send(kind, **fields):
        body = json.dumps(dict(type=kind, **fields)).encode()
        with client.open(Request(API, body, {"Content-Type": "application/json;charset=UTF-8"}),
                         timeout=10) as response:
            response.read()

    def wait_for(kind):
        for _ in range(8):
            with client.open(API, timeout=12) as response:
                messages = json.load(response).get("messages", [])
            for msg in messages:
                event = msg["type"]
                if event == kind:
                    return msg
                if event == "ARCHIVE_NONEXISTANT":
                    raise ValueError("No matching KGS archive.")
                if event.startswith("LOGIN_FAILED") or event == "LOGOUT":
                    raise ValueError("KGS sign-in failed. Check your KGS account details.")
        raise ValueError("KGS did not return the archive.")

    send("LOGIN", name=account[0], password=account[1], locale="en_US")
    wait_for("LOGIN_SUCCESS")
    try:
        send("JOIN_ARCHIVE_REQUEST", name=name)
        return summaries(wait_for("ARCHIVE_JOIN").get("games", []))
    finally:
        with suppress(OSError):
            send("LOGOUT")


def record(path):
    if not PATH.fullmatch(path):
        raise ValueError("Invalid KGS game path.")
    with urlopen(FILES + path, timeout=15) as response:
        data = response.read(2_000_001)
    if len(data) > 2_000_000:
        raise ValueError("KGS game exceeds 2 MB.")
    return data.decode("utf-8-sig")
