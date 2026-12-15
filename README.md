# Go Review Demo

Open **index.html** directly and choose **Corner approach**. Advance to move 10 and switch between Territory and Change. Compare the network's Policy with Candidates after search. The numbers on those two boards are ranks. Score, win rate and score changes always use Black's perspective.

For **Aji**, choose **9×9 · Aji trigger**. Step through White C5, Black G6 and White D4. Switch to **9×9 · Aji control** and watch what happens when White starts at H2 instead. Compare Captures on the last move of each line. These lessons are scripted from the [research experiment](https://github.com/horenso/go-reviewer-research/blob/main/research/katago-aji-experiment/README.md). Their forecasts are separate lightweight runs.

## Find games by username

For both **Fox** and **OGS**, run the viewer with Python 3.9+ from this directory. No KataGo installation or login is needed for game lookup.

```sh
python3 serve.py
```

Open [the viewer](http://127.0.0.1:8765/). Under **Find a player’s games**, choose the server, enter an exact username and click **Find last 10 games**. Pick a game by date, players and board size to open it immediately. The download link beside the game details saves the SGF for offline use. The KataGo launch command below also enables lookup.

Opening index.html directly supports OGS usernames and numeric Fox UIDs. Fox blocks browser requests to its username directory, so the local viewer forwards that lookup to Fox and returns only the UID. The browser requests game lists and records from the selected service. Only public records are accessible. The picker shows up to ten distinct games, newest first, from the latest results. Fox may change its unofficial interface. Fox's KM[375] is converted to KM[7.5] for replay and download.

### KGS history

Run `python3 serve.py --kgs` and enter your own KGS name and password at the terminal. Open [the viewer](http://127.0.0.1:8765/), select **KGS**, enter the player to look up and click **Find last 10 games**. The account used to sign in and the player you look up can be different. You can also add `--kgs` to the KataGo command below.

The local process holds your sign-in details in memory until you stop it with Ctrl+C. Each search opens a [KGS JSON session](https://www.gokgs.com/json/protocol.html), requests the player's recent archive and logs out. This can affect an existing KGS session. Passwords stay out of the browser and are sent only to KGS over HTTPS. The picker skips private games, games in progress, demonstrations and reviews. KGS orders these records by start time. Selecting a game retrieves its SGF from files.gokgs.com through the local viewer.

## Uploaded games

The standalone page supports main-line replay, liberties, captures, liberty-based strength and shared-liberty hints for possible cuts and connections. The latter two are prompts to read further. Choose **Random 2026 pro game** or select a specific Gosei or Meijin match to replay it immediately. All eight records from [Keima](https://keima.net/go/games/) are bundled for offline use. The two **Random KGS game** samples are also bundled for offline replay with chat comments removed. Original records are linked beside the picker.

For engine layers on your own SGFs, install Python 3.9+ and [KataGo](https://github.com/lightvector/KataGo/releases) with a compatible model and analysis config. Run from this directory, replacing the three paths as needed.

```sh
python3 serve.py /path/to/katago /path/to/model.bin.gz /path/to/analysis_example.cfg
```

Open **http://127.0.0.1:8765/**, upload an SGF and click **Analyze position** below the board. Only setup, moves through the selected position, player, board size, rules and komi go to the local process. No game is sent to a remote service. Each click starts a fresh engine and requests the selected and previous positions for Change. Results live in memory until you switch games or reload. The server processes one request at a time with a three-minute timeout. Stop with Ctrl+C.

Use a single root setup and ordinary alternating play. Later board edits or player overrides are unsupported for analysis. Missing RU and KM default to Chinese and 7.5. Unsupported SGF rules may cause an engine error. Check these settings before interpreting scores.

## Recorded analysis

The four practice games carry 59 precomputed positions in the HTML. KataGo 1.16.5 Eigen AVX2 used [g170e-b10c128-s1141046784-d204142634](https://github.com/lightvector/KataGo/releases/tag/v1.3), Chinese rules, 7.5 komi, a 64-visit budget, one search thread per position and BLACK reporting. Ownership and its dispersion are rounded to three decimals, policy to five. Only the first five candidates are stored. These quick runs illustrate the interface. Recheck tactical conclusions at higher budgets.

See the [visualization guide](https://github.com/horenso/go-reviewer-research/blob/main/research/katago-visualizations.md) for formulas and interpretation.
