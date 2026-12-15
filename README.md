# Go Review

Run the frontend, game connectors and optional KataGo analysis together with Python 3.9 or newer. The app uses the Python standard library. No packages, build step or separate frontend server are needed.

## Start locally

From the repository directory on macOS or Linux, run

```sh
python3 serve.py --open
```

On Windows use `py -3 serve.py --open`. The app opens [http://127.0.0.1:8765/](http://127.0.0.1:8765/). Keep the terminal open. Stop with Ctrl+C. Omit `--open` to start without launching a browser, or add `--port 8766` if the default port is busy.

The server listens on the local computer only. Use the local URL for all three connectors. Opening the HTML file directly still supports file replay and built-in games.

## Find a player’s last ten games

Choose a server, enter the player to look up and click **Find last 10 games**. Select a game to replay it. The download link beside the game details saves its SGF. The picker shows up to ten distinct recent records, newest first.

- **OGS** uses the public player and finished-game endpoints. Enter an exact username.
- **Fox** uses unofficial FoxWQ endpoints for username search, history and records. The viewer converts Fox’s KM[375] to KM[7.5].
- **KGS** also asks for your own KGS login and password. The player you look up can be someone else. The server opens a [KGS JSON session](https://www.gokgs.com/json/protocol.html) for the search, requests the archive and signs out. This can interrupt another KGS session. Private games, reviews, demonstrations and games still in progress are excluded. Results use start time. A live authenticated account is required to verify archive lookup.

Searches and downloads go through the local server to the selected provider. KGS credentials are sent in the request body to the local viewer and over HTTPS to KGS. The app clears the password field on submission and does not save credentials to disk. Use on a trusted local machine. Do not expose this development server publicly.

## Try the overlays


Choose **Corner approach**. Advance to move 10 and switch between Territory and Change. Compare the network's Policy with Candidates after search. The numbers on those two boards are ranks. Score, win rate and score changes always use Black's perspective.

For **Aji**, choose **9×9 · Aji trigger**. Step through White C5, Black G6 and White D4. Switch to **9×9 · Aji control** and watch what happens when White starts at H2 instead. Compare Captures on the last move of each line. These lessons are scripted from the [research experiment](https://github.com/horenso/go-reviewer-research/blob/main/research/katago-aji-experiment/README.md). Their forecasts are separate lightweight runs.

## Uploaded games

The standalone page supports main-line replay, liberties, captures, liberty-based strength and shared-liberty hints for possible cuts and connections. The latter two are prompts to read further. Choose **Random 2026 pro game** or select a specific Gosei or Meijin match to replay it immediately. All eight records from [Keima](https://keima.net/go/games/) are bundled for offline use. The two **Random KGS game** samples are also bundled for offline replay with chat comments removed. Original records are linked beside the picker.

## Optional local KataGo

For live analysis of imported games, install [KataGo](https://github.com/lightvector/KataGo/releases) with a compatible model and analysis config. Copy `katago.example.json` to `katago.local.json` beside `serve.py` and edit the three values. Use absolute paths or a KataGo command on PATH. On Windows use forward slashes in JSON paths. Restart with the same command. Git ignores the local settings.

To specify the paths for a single run instead, use

```sh
python3 serve.py --open /path/to/katago /path/to/model.bin.gz /path/to/analysis_example.cfg
```

Click **Analyze position** below the board. The local process receives setup, moves through the selected position, player, board size, rules and komi. Each click starts a fresh engine and evaluates the selected and previous positions for Change. The app runs one analysis at a time with a three-minute timeout. Searches and downloads can proceed during analysis. Results stay in the current page until you switch games or reload.

Use a single root setup and ordinary alternating play. Later board edits or player overrides are unsupported for analysis. Missing RU and KM default to Chinese and 7.5. Unsupported SGF rules may cause an engine error. Check these settings before interpreting scores.

## Recorded analysis

The four practice games carry 59 precomputed positions in the HTML. KataGo 1.16.5 Eigen AVX2 used [g170e-b10c128-s1141046784-d204142634](https://github.com/lightvector/KataGo/releases/tag/v1.3), Chinese rules, 7.5 komi, a 64-visit budget, one search thread per position and BLACK reporting. Ownership and its dispersion are rounded to three decimals, policy to five. Only the first five candidates are stored. These quick runs illustrate the interface. Recheck tactical conclusions at higher budgets.

See the [visualization guide](https://github.com/horenso/go-reviewer-research/blob/main/research/katago-visualizations.md) for formulas and interpretation.

## Development

`serve.py` serves the viewer and three same-origin JSON POST endpoints. `/api/games` lists recent games, `/api/sgf` retrieves a record and `/api/analyze` runs when an engine is configured. `connectors.py` normalizes provider results and `kgs.py` handles KGS sessions. Run `python3 -m unittest` for offline tests with simulated upstream responses.
