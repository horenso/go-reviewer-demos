"""Single local frontend and API for Go Review."""
import argparse
import json
import re
import subprocess
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError

import connectors
import engine_setup
import gpu

ROOT = Path(__file__).resolve().parent
ENGINE_LOCK = threading.Lock()


def command_for(engine, device_option=None):
    overrides = "reportAnalysisWinratesAs=BLACK,numAnalysisThreads=1"
    if device_option:
        overrides += "," + device_option
    return [engine[0], "analysis", "-model", engine[1], "-config", engine[2],
            "-override-config", overrides]


def analyze(data, engine, worker=None):
    # Only accept board data. Engine flags and executable are local choices.
    query = {key: data[key] for key in (
        "initialPlayer", "initialStones", "moves", "boardXSize", "boardYSize",
        "rules", "komi")}
    size = len(query["moves"])
    visits = data.get("visits", 64)
    if visits not in (8, 16, 32, 64, 128):
        raise ValueError("Invalid visit limit")
    turns = [size]
    if size and data.get("previous", True):
        turns.insert(0, size - 1)
    query.update(id="viewer", maxVisits=int(visits), includeOwnership=True,
                 includeOwnershipStdev=True, includeMovesOwnership=True, includePolicy=True,
                 analyzeTurns=turns)
    if worker:
        rows = worker.run(query, timeout=180)
    else:
        result = subprocess.run(command_for(engine), input=json.dumps(query) + "\n",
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
    def reply(self, body, mime, status=200):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        policy = "credentialless" if "Chrome/" in self.headers.get("User-Agent", "") else "require-corp"
        self.send_header("Cross-Origin-Embedder-Policy", policy)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; connect-src 'self' https://online-go.com; "
                         "img-src 'self' https://user-uploads.online-go.com https://*.gravatar.com https://avata.foxwq.com; worker-src 'self'; script-src 'self' 'unsafe-inline' 'wasm-unsafe-eval'; "
                         "style-src 'unsafe-inline'; frame-ancestors 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(body)

    def json_reply(self, data, status=200):
        self.reply(json.dumps(data).encode(), "application/json", status)

    def local_host(self):
        port = self.server.server_port
        return self.headers.get("Host") in (f"127.0.0.1:{port}", f"localhost:{port}")

    def do_GET(self):
        path = self.path.split("?")[0]
        if not self.local_host():
            return self.send_error(404)
        assets = {"/engine/worker.js": "text/javascript",
                  "/board3d/board.js": "text/javascript",
                  "/board3d/board.wasm": "application/wasm",
                  "/engine/kataeval-mt.js": "text/javascript",
                  "/engine/kataeval-mt.wasm": "application/wasm",
                  "/engine/b6.bin.gz": "application/octet-stream",
                  "/engine/b10.bin.gz": "application/octet-stream"}
        if path in assets:
            return self.reply((ROOT / path[1:]).read_bytes(), assets[path])
        if path not in ("/", "/index.html"):
            return self.send_error(404)
        page = (ROOT / "index.html").read_bytes()
        flags = b" data-server" + (b" data-local" if self.server.engine else b"")
        if self.server.engine:
            match = re.search(r"b([1-9]\d{0,2})(?:c|[._-]|$)", Path(self.server.engine[1]).name)
            if match:
                flags += f' data-blocks="{match[1]}"'.encode()
        if self.server.worker:
            flags += f' data-gpu="{self.server.backend}"'.encode()
        self.reply(page.replace(b'<html lang="en"', b'<html lang="en"' + flags), "text/html")

    def do_POST(self):
        if (not self.local_host() or self.headers.get("Origin") != "http://" + self.headers["Host"]
                or self.headers.get_content_type() != "application/json"):
            return self.json_reply({"error": "Use the local viewer."}, 403)
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length < 100000:
                raise ValueError("Invalid request size.")
            data = json.loads(self.rfile.read(length))
            if not isinstance(data, dict):
                raise ValueError("Expected a JSON object.")
            if self.path == "/api/fox-avatar":
                name = data["name"].strip()
                if not 1 <= len(name) <= 80:
                    raise ValueError("Invalid Fox username.")
                profile = connectors.query(connectors.FOX_USER, srcuid=0, username=name)
                result = {"icon": profile.get("avatar_url")}
            elif self.path == "/api/pro":
                result = connectors.pro_list(data["service"])
            elif self.path == "/api/games":
                result = connectors.recent(data)
            elif self.path == "/api/sgf":
                result = connectors.record(data)
            elif self.path == "/api/analyze" and self.server.engine:
                with ENGINE_LOCK:
                    result = analyze(data, self.server.engine, self.server.worker)
            else:
                return self.json_reply({"error": "Service unavailable."}, 404)
        except HTTPError as error:
            message = ("Too many requests. Try again later." if error.code == 429
                       else f"Game service returned HTTP {error.code}.")
            return self.json_reply({"error": message}, 502)
        except (KeyError, TypeError, AttributeError, json.JSONDecodeError):
            return self.json_reply({"error": "Unexpected request or game data."}, 400)
        except ValueError as error:
            return self.json_reply({"error": str(error)}, 400)
        except (OSError, subprocess.SubprocessError):
            message = ("Check your KataGo installation and model." if self.path == "/api/analyze"
                       else "Cannot reach the game service. Please try again later.")
            return self.json_reply({"error": message}, 502)
        try:
            self.json_reply(result)
        except (BrokenPipeError, ConnectionResetError):
            # The viewer can cancel while a native search is finishing.
            return


def make_server(port=8765, engine=None):
    server = ThreadingHTTPServer(("127.0.0.1", port), Viewer)
    server.worker = None
    server.backend = "custom" if engine else "CPU"
    server.engine = engine
    return server


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--open", action="store_true", help="Open the viewer in a browser")
    parser.add_argument("--gpu", nargs="?", const="opencl", choices=("opencl", "cuda"),
                        help="Require a GPU and keep the model loaded (default GPU backend: OpenCL)")
    parser.add_argument("--device", type=int, help="KataGo GPU index")
    parser.add_argument("--no-engine", action="store_true", help="Skip KataGo downloads and live analysis")
    parser.add_argument("engine", nargs="*", help="Optional KataGo executable, model and config")
    args = parser.parse_args()
    engine = args.engine
    settings = ROOT / "katago.local.json"
    if args.device is not None and (not args.gpu or args.device < 0):
        parser.error("--device requires --gpu and a nonnegative device index.")
    if args.gpu and (args.no_engine or engine):
        parser.error("--gpu selects a managed build. Omit --no-engine and custom paths.")
    if args.no_engine and engine:
        parser.error("--no-engine cannot be combined with engine paths.")
    if not args.gpu and not args.no_engine and not engine and settings.exists():
        try:
            paths = json.loads(settings.read_text(encoding="utf-8"))
            engine = [paths[k] for k in ("executable", "model", "config")]
        except (KeyError, TypeError, ValueError, OSError):
            parser.error("Check katago.local.json against katago.example.json.")
    if engine and (len(engine) != 3 or not all(isinstance(s, str) and s for s in engine)):
        parser.error("Provide all three KataGo paths or omit them.")
    if not 0 <= args.port <= 65535:
        parser.error("Invalid port.")
    try:
        server = make_server(args.port, engine)
    except OSError as error:
        parser.error(f"{error}. Try --port 8766.")
    with server:
        if args.gpu:
            try:
                device = gpu.select_device(args.gpu, args.device)
                server.backend = f"{args.gpu.upper()} GPU {device}"
                print(f"Starting {server.backend}. Initial tuning can take several minutes.", flush=True)
                server.engine = engine_setup.ensure_engine(ROOT / ".katago", args.gpu)
                option = f"{args.gpu}DeviceToUse={device}"
                server.worker = gpu.Worker(command_for(server.engine, option))
                server.worker.run(dict(id="warmup", boardXSize=19, boardYSize=19, moves=[],
                                       rules="chinese", komi=7.5, maxVisits=8, analyzeTurns=[0]),
                                  timeout=900)
            except (KeyboardInterrupt, *engine_setup.SETUP_ERRORS) as error:
                if server.worker:
                    server.worker.close()
                parser.error(f"{args.gpu} GPU startup failed: {error} Check GPU access and runtime libraries.")
        elif not engine and not args.no_engine:
            try:
                server.engine = engine_setup.ensure_engine(ROOT / ".katago")
            except engine_setup.SETUP_ERRORS as error:
                print(f"KataGo unavailable ({error}). Starting in replay mode. "
                      "Restart to retry or set katago.local.json.", flush=True)
        url = f"http://127.0.0.1:{server.server_port}/"
        print(f"Go Review  {url}  |  KataGo {server.backend if server.engine else 'practice data only'}  |  Ctrl+C to stop", flush=True)
        if args.open:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            if server.worker:
                server.worker.close()


if __name__ == "__main__":
    main()
