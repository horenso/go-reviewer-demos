"""Public match lists and game records for the local viewer."""
import html
import json
import re
from urllib.parse import urlencode, unquote
from urllib.request import Request, urlopen

import kgs

OGS = "https://online-go.com/api/v1"
TYGEM = "https://service.tygem.com/service/gibo2/?seq="
FOX_USER = "https://newframe.foxwq.com/cgi/QueryUserInfoPanel"
FOX = "https://h5.foxwq.com/yehuDiamond/chessbook_local/YHWQFetchChess"


def read(url, limit=2_000_000):
    request = Request(url, headers={"User-Agent": "GoReviewer/1.0 (+https://github.com/horenso/go-reviewer-demos)"})
    with urlopen(request, timeout=15) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError("The game service returned too much data.")
    return data.decode("utf-8-sig")


def query(url, **params):
    return json.loads(read(url + "?" + urlencode(params), 5_000_000))


def ogs_games(name, number):
    users = query(OGS + "/players", username=name)["results"]
    user = next((u for u in users if u["username"].casefold() == name.casefold()), None)
    if not user:
        raise ValueError("No matching OGS username.")
    page = query(f"{OGS}/players/{int(user['id'])}/games",
                 ended__isnull="false", ordering="-ended", page_size=10, page=number)
    records = []
    for game in page["results"]:
        if game.get("ended") and not game.get("private"):
            players = game.get("players") or {}
            records.append(dict(id=str(game["id"]), date=game["ended"],
                       size=game["width"], height=game["height"],
                       profiles={c: {k: (players.get(c) or {}).get(k)
                                     for k in ("icon", "ranking", "professional")}
                                 for c in ("black", "white")},
                       black=(players.get("black") or {}).get("username"),
                       white=(players.get("white") or {}).get("username")))
    return records, bool(page.get("next"))


def fox_games(name):
    user = query(FOX_USER, srcuid=0, username=name)
    uid = user.get("uid")
    if not uid or str(uid) == "0":
        raise ValueError("No matching Fox username.")
    page = query(FOX + "List", dstuid=uid, type=1, lastcode=0)
    if page.get("result") != 0:
        raise ValueError("Fox could not retrieve this game list.")
    games = sorted(page.get("chesslist") or [],
                   key=lambda g: int(g.get("gameendtime") or 0), reverse=True)
    for game in games:
        if game.get("chessid"):
            yield dict(id=str(game["chessid"]), size=game.get("boardsize"),
                       date=(game.get("endtime") or game.get("starttime") or ""),
                       profiles={c: dict(foxDan=game.get(c+"dan"),
                                         icon=user.get("avatar_url") if str(game.get(c+"uid")) == str(uid) else None)
                                 for c in ("black", "white")},
                       black=game.get("blackenname") or game.get("blacknick"),
                       white=game.get("whiteenname") or game.get("whitenick"))


def recent(data):
    service, name = data["service"], data["name"].strip()
    if not 1 <= len(name) <= 80:
        raise ValueError("Enter a player name.")
    more = False
    if service == "KGS":
        login, password = data.get("login", "").strip(), data.get("password")
        if not login or not password:
            raise ValueError("Enter your KGS login and password.")
        records = kgs.archive(name, (login, password))
    elif service == "Fox":
        records = fox_games(name)
    elif service == "OGS":
        number = data.get("page", 1)
        if type(number) is not int or number < 1:
            raise ValueError("Invalid page.")
        records, more = ogs_games(name, number)
    else:
        raise ValueError("Unknown game service.")
    games = {}
    for row in records:
        games.setdefault(row.get("path", row["id"]), dict(row, service=service))
        if service == "OGS" and len(games) == 10:
            break
    return {"games": list(games.values()), "more": more}


def record(data):
    service = data["service"]
    if service == "KGS":
        text = kgs.record(data["path"])
    elif service == "KifuDepot":
        key = data["id"]
        if not re.fullmatch(r"[a-zA-Z0-9+/]{22}==", key):
            raise ValueError("Invalid archive ID.")
        page = read("https://kifudepot.net/kifucontents.php?" + urlencode({"id": key}))
        sgf = re.search(r'<textarea[^>]*id\s*=\s*"sgf"[^>]*>(.*?)</textarea>', page, re.S)
        text = html.unescape(sgf[1]).strip() if sgf else ""
    else:
        key = data["id"]
        if not re.fullmatch(r"[0-9]{1,32}", key):
            raise ValueError("Invalid game ID.")
        if service == "OGS":
            text = read(f"{OGS}/games/{key}/sgf")
        elif service == "Tygem":
            page = read(TYGEM + key)
            literal = re.search(r'\bvar\s+sgf\s*=\s*("(?:[^"\\]|\\.)*")\s*;', page)
            if not literal:
                raise ValueError("No public Tygem record found.")
            text = json.loads(literal[1])
            text = re.sub(r"\bRD\[(\d{4}-\d\d-\d\d)\]", r"DT[\1]", text, count=1)
        elif service == "Fox":
            text = query(FOX, chessid=key).get("chess", "").replace("KM[375]", "KM[7.5]", 1)
        else:
            raise ValueError("Unknown game service.")
    if not text.lstrip().startswith("(") or len(text.encode()) > 2_000_000:
        raise ValueError("No readable SGF under 2 MB was returned.")
    return {"sgf": text}


def pro_list(service):
    """Read public archive listings. Fetch individual records only on selection."""
    if service == "KifuDepot":
        page = read("https://kifudepot.net/")
        games = []
        for row in re.findall(r"<tr\b[^>]*>(.*?)</tr>", page, re.S):
            link = re.search(r'kifucontents\.php\?id=([^"]+)"', row)
            if not link:
                continue
            key = unquote(link[1])
            if not re.fullmatch(r"[a-zA-Z0-9+/]{22}==", key):
                continue
            fields = {k: html.unescape(re.sub("<[^>]+>", "", v)).strip()
                      for k,v in re.findall(r'class\s*=\s*"td_(ev|pb|pw|dt)"[^>]*>(.*?)</td>', row, re.S)}
            if all(fields.get(k) for k in ("ev","pb","pw","dt")):
                games.append(dict(id=key, title=f"{fields['dt']} · {fields['pb']} vs {fields['pw']} · {fields['ev']}"))
    elif service == "Tygem":
        page = read("https://www.tygem.com/")
        games = [dict(id=key, title=html.unescape(event+" · "+players.strip()))
                 for key,event,players in re.findall(
                     r'giboOpenWindow\((\d+)\);">\s*<span[^>]*>([^<]+)</span>([^<]+)</a>', page)]
    else:
        raise ValueError("Unsupported archive.")
    if not games:
        raise ValueError("No current records found.")
    return {"games": games}
