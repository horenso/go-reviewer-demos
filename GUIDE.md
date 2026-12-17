# Go Review guide

## Game links

Use **Copy link** to share a public game from the current viewer.
For example, [OGS 50000000](https://horenso.github.io/go-reviewer-demos/?ogs=50000000)
opens by ID. Links reload the original game from the beginning. They exclude
edits, engine results, account details and uploaded files. Localhost links
require a viewer on the recipient’s machine at the same address.

Public OGS and Fox games show profile pictures where available. Initials stand in for missing pictures. The viewer prefers ranks recorded in the game and uses connector ranks when available. Uploaded files trigger no profile lookups.

**Recent pro replays** loads published records from KifuDepot and Tygem.
The self-hosted server fetches the latest list on demand. Use **Refresh**
to update it. These archives provide replays, without a live move stream.
GitHub Pages shows the five most recent games per source at snapshot time.
Run `python3 refresh_pro.py` and publish `latest.json` to update that snapshot.
Older snapshot links may require the self-hosted viewer after replacement.

## Tygem

Select **Tygem** under **Server** to open a
19×19 GIB file, SGF, or saved Tygem replay HTML page. The viewer converts
GIB moves, passes, handicap and player names to a downloadable SGF. It
assumes Korean rules and uses 6.5 komi (0.5 for handicap games) if missing.

The local server also accepts public Tygem replay IDs and links such as
`https://service.tygem.com/service/gibo2/?seq=38036`. Tygem blocks direct
browser requests from GitHub Pages. Save the replay page as HTML and open
it under **Tygem** instead. This connector does not sign into Tygem.

## OGS

Select **OGS** under **Server** to open a public game
by ID or link, such as `https://online-go.com/game/50000000`. The static
viewer fetches the SGF from OGS directly. Username search also works on GitHub Pages.

## Fox Go

Select **Fox** under **Server** and paste a numeric game ID or a link containing
`chessid=`. The static viewer requests the record directly from FoxWQ.
For username search, use the local server. If Fox is unavailable, upload
an exported SGF.

## Linux server

Run `python3 start.py` from the checkout on x86-64 Linux with glibc, Bash, Python 3.9+ and the standard venv module. The app uses the Python standard library. The browser can run on any platform. Use `--open` to launch a browser on a Linux desktop, or `--port 8766` to change the listening port.

For a headless server, keep the app running there. On your own computer, open an SSH tunnel, substituting your login and host.

```sh
ssh -N -L 8765:127.0.0.1:8765 user@server
```

Keep the tunnel open and visit [the viewer](http://127.0.0.1:8765/). The server binds to loopback only. Directly opening index.html still allows offline replay and practice games.

## Find games by username

Choose a server, enter a username and click **Find games**. Use **Older** and **Newer** to browse up to ten games per page, newest first. OGS fetches each page on demand. Fox and KGS page through the history returned by the service in one search. Both require the local server for username search. Tygem supports replay imports only.

- **OGS** uses the public player and finished-game endpoints. Enter an exact username.
- **Fox** uses unofficial FoxWQ endpoints for username search, history and records. The viewer converts Fox’s KM[375] to KM[7.5].
- **KGS** accepts a dated SGF path like `2014/11/18/fbp-Star7d.sgf` or its files.gokgs.com link. On GitHub Pages, follow the download link and upload the file. On the local server, a link opens the game directly. Username search asks for your own KGS login and password. The player you look up can be someone else. The server opens a [KGS JSON session](https://www.gokgs.com/json/protocol.html) for the search, requests the archive and signs out. This can interrupt another KGS session. Private games, reviews, demonstrations and games still in progress are excluded. Results use start time. A live authenticated account is required to verify archive lookup.

When self-hosted, searches and downloads go through the local server to the selected provider. KGS credentials are sent in the request body to the local viewer and over HTTPS to KGS. The app clears the password field on submission and does not save credentials to disk. Use on a trusted local machine. Do not expose this development server publicly.

## Try the overlays

Check several **Board layers** at once. **Clear layers** restores plain replay. Combining Territory and Change puts the forecast on the lower left of each intersection and the change on the lower right. Purple and blue ranks compare Policy and Candidates. The legend below the board explains each active layer.

For **Direction of play**, select **Corner approach**, go to move 13 and compare White R17 with C17. Then compare Black R3 and O3 after move 16. The two selectors compare up to five searched moves at the same position. Choosing the other card’s move swaps the pair. Teal favors A and rose favors B from the perspective of the player to move. The largest local difference and the strongest third of the board can be in different places. The letters identify options regardless of stone color.

For your own games, click **Analyze position**. The map needs at least two searched moves with ownership data. Candidate visits vary and a short search can miss the actual game move. See the [direction study](https://github.com/horenso/go-reviewer-research/tree/main/research/direction) for equal-budget tests.


Choose **Corner approach**. Advance to move 10 and switch between Territory and Change. Compare the network's Policy with Candidates after search. The numbers on those two boards are ranks. Score, win rate and score changes always use Black's perspective.

For **Aji**, choose **9×9 · Aji trigger**. Step through White C5, Black G6 and White D4. Switch to **9×9 · Aji control** and watch what happens when White starts at H2 instead. Compare Captures on the last move of each line. These lessons are scripted from the [research experiment](https://github.com/horenso/go-reviewer-research/blob/main/research/katago-aji-experiment/README.md). Their forecasts are separate lightweight runs.

## Win graph and last move

**Analyze** evaluates the selected move and the position before it.
**Analyze game** covers the entire selected branch. **Cancel** or navigate
to stop. Run it again to resume. Completed results stay on each position
until you load another game. A server search already underway may finish
after cancellation, but its result is ignored.

Both actions prefer larger models, then higher visits for equal model sizes.
For example, b10 at 8 visits replaces b6 at 32 visits. A later b6 run skips
that position. The viewer reads server model size from filenames like
`b18c384` and assumes b10 for unrecognized names, matching the default server.

The graph tracks Black’s win probability from 0% at the bottom to 100% at
the top. The dashed line marks 50%. Click or drag to navigate. Gaps indicate
missing analysis, setup changes or transitions between recorded and new results.
Comparisons across model sizes or visit counts are approximate.

The read-only strength slider measures how many points the mover lost in
KataGo’s estimated score lead. An improvement counts as zero loss. Ratings
are estimates and may change at higher visit counts.

| Rating | Points lost |
| --- | --- |
| Ideal | Up to 0.5 |
| Good | Over 0.5 through 1.5 |
| OK | Over 1.5 through 3 |
| Error | Over 3 through 6 |
| Blunder | Over 6 |

## Pro games

Choose a source under **Pro games**, then browse matches or choose **Random**.
**All sources** draws from 19 bundled records. The link in the analysis
header opens the original record or replay. The collection is curated and
does not refresh automatically.

| Source | Games | Coverage |
| --- | ---: | --- |
| [Keima](https://keima.net/go/games/) | 8 | Japanese Gosei and Meijin title matches |
| [KifuDepot](https://kifudepot.net/) | 5 | Chinese A League, Women’s Mingren, Women’s Kisei playoff and Taiwan–Korea exchange |
| [Tygem](https://www.tygem.com/) | 2 | Women’s Kuksu and Japanese Tengen finals |
| [CWI · A. E. Brouwer’s Games by Shusaku](https://homepages.cwi.nl/~aeb/go/games/games/Shusaku/) | 4 | The ear-reddening game, two castle games and a draw against Ota Yuzo |

The CWI copies use zero komi and Japanese rules for modern engine analysis.
The KifuDepot copies use romanized player names and event labels. Where
rules were absent, the analysis presets use Chinese rules for Chinese events,
Japanese rules for the Kisei playoff and Korean rules for the exchange.

## GPU servers

Pick one command for the server. Drivers and GPU runtime libraries must be installed on the host or available inside its container.

| Launch | Requirements | Default device |
| --- | --- | --- |
| `python3 start.py --gpu cuda` | NVIDIA driver, CUDA 12.8 runtime including cuBLAS and cuDNN 9.8 | First visible CUDA device |
| `python3 start.py --gpu opencl` | OpenCL ICD loader and a GPU driver exposing OpenCL, e.g. AMD, Intel or NVIDIA | First OpenCL GPU in KataGo device order |

Use `--device 1` to select index 1. OpenCL indices include CPUs and accelerators in their numbering. Only GPU indices are accepted. The shorter `--gpu` selects OpenCL. For NVIDIA, check `nvidia-smi` and the installed CUDA libraries separately. A driver alone does not provide cuBLAS or cuDNN.

GPU mode downloads its own verified build and the same small model used for development. It overrides `katago.local.json`. The app runs a 19×19 warm-up analysis before serving requests and exits on setup failure. Initial OpenCL tuning can take several minutes. Wait for the Go Review URL and check the backend and index in the terminal. The viewer repeats them under imported games. Click **Analyze position** to evaluate a position. Built-in games still use recorded data.

One KataGo process keeps the GPU model loaded between requests. The server serializes analysis while other requests can proceed. Restart after a worker timeout or GPU failure. For different CUDA runtime versions or a custom model, use the manual paths below without `--gpu`.

## Local KataGo

With no engine flags, the first launch downloads the official [KataGo 1.16.5 Linux x64 Eigen build](https://github.com/lightvector/KataGo/releases/tag/v1.16.5) and [g170e b10 model](https://github.com/lightvector/KataGo/releases/tag/v1.3). The launcher checks both SHA-256 digests before extracting the AppImage, writes a two-thread CPU config and caches the result under the ignored `.katago/` directory. No GPU or FUSE is needed. The checkout needs write and execute permissions.

For offline startup without a cached engine, use `python3 start.py --no-engine`. This also disables configured engines. If the automatic download fails, the server continues with replay and practice data. Restart to retry. Online game searches still require internet access.

To use another engine or stronger model, copy `katago.example.json` to `katago.local.json` beside `serve.py` and edit the three values. Use absolute paths or a KataGo command on PATH. This overrides automatic setup. Git ignores the local settings.

To specify the paths for a single run instead, use

```sh
python3 start.py /path/to/katago /path/to/model.bin.gz /path/to/analysis_example.cfg
```

Click **Analyze position** below the board. The local process receives setup, moves through the selected position, player, board size, rules and komi. Each click evaluates the selected and previous positions for Change. The app runs one analysis at a time with a three-minute timeout. Searches and downloads can proceed during analysis. Results stay in the current page until you switch games or reload.

Use a single root setup and ordinary alternating play. Later board edits or player overrides are unsupported for analysis. Missing RU and KM default to Chinese and 7.5. Unsupported SGF rules may cause an engine error. Check these settings before interpreting scores.

## Recorded analysis

The four practice games carry 59 precomputed positions in the HTML. KataGo 1.16.5 Eigen AVX2 used [g170e-b10c128-s1141046784-d204142634](https://github.com/lightvector/KataGo/releases/tag/v1.3), Chinese rules, 7.5 komi, a 64-visit budget, one search thread per position and BLACK reporting. Ownership and its dispersion are rounded to three decimals, policy to five. Up to five candidates and their ownership maps are stored. These quick runs illustrate the interface. Recheck tactical conclusions at higher budgets.

See the [visualization guide](https://github.com/horenso/go-reviewer-research/blob/main/research/katago-visualizations.md) for formulas and interpretation.

## Development

`serve.py` serves the viewer and three same-origin JSON POST endpoints. `/api/games` lists recent games, `/api/sgf` retrieves a record and `/api/analyze` runs when an engine is configured. `connectors.py` normalizes provider results and `kgs.py` handles KGS sessions. Run `.venv/bin/python -m unittest` on Linux for offline tests with simulated upstream responses.

## Rebuilding the browser engine

The committed worker uses [saigo-online/katago-webgpu](https://github.com/saigo-online/katago-webgpu)
with a small adapter to upstream Search::getAnalysisJson. Both g170 networks
come from that commit's cpp/tests/models directory. See engine/LICENSE and
engine/NOTICES.txt. Eigen 3.4.0 headers are used unmodified.

With Emscripten SDK 7.0.5 installed and activated and Eigen 3.4.0 installed
(set EIGEN_DIR for a nonstandard include path), run from this checkout:

```sh
out=$PWD
src=$(mktemp -d)
git clone https://github.com/saigo-online/katago-webgpu "$src"
cd "$src"
git checkout d5ad1c0423dba989c60a2f06b1848e7eec2b5941
git apply "$out/tools/browser.patch"
EMSDK_DIR="$EMSDK" MT=1 bash scripts/build-eval.sh
cp web/demo/kataeval-mt.{js,wasm} "$out/engine/"
cp cpp/tests/models/g170-b6c96-s175395328-d26788732.bin.gz "$out/engine/b6.bin.gz"
cp cpp/tests/models/g170e-b10c128-s1141046784-d204142634.bin.gz "$out/engine/b10.bin.gz"
```

With Playwright and Chromium installed, run `python check_play.py URL cpu`
against a static localhost server or use `server` against the native server.
Use `gpu` with a WebGPU adapter. Changing settings stops an active match.
Existing results remain labeled with their source until analyzed again.

The browser build uses a single search thread and an independent inference
thread. With multiple search threads the b10 model produced implausible scores
on software WebGPU. Keep single-thread search until batched inference has
been validated. On GPU startup the worker compares a test position's policy,
win probability and lead against CPU. Auto retries on CPU if this check fails.
The probe catches initialization errors but cannot guarantee numerical accuracy
on every adapter. Use Browser CPU to double-check unexpected results.
