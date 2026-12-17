# Go Review

Linux server only (x86-64, glibc). Requires Python 3.9+ with `venv`.

```sh
python3 start.py --gpu cuda    # NVIDIA with CUDA 12.8 and cuDNN 9.8
python3 start.py --gpu opencl  # GPU with OpenCL drivers
python3 start.py               # CPU
```

Open [127.0.0.1:8765](http://127.0.0.1:8765/). Press Ctrl+C to stop.

The first run creates `.venv` and downloads about 51 MB of KataGo and model files. Subsequent runs reuse them. Use `--no-engine` to skip the download.

[GPU setup and remote access](GUIDE.md)

## Exploring variations

Open a game and click an intersection or Pass to continue from the displayed
position. Select a node in the move tree to switch lines. The top line is
the original continuation. Back, Next move and the slider follow the selected
line. New branches stay in memory until you reload or open another game.

With KataGo running, choose Play Black or Play White at any position. KataGo
moves immediately if it has the turn. Navigating stops the match and ignores
any pending reply. Two passes also stop play. Manual moves enforce occupied
points, suicide and simple ko. Analysis uses the move history since the last
SGF setup or player reset.

For a live smoke test, run `python check_play.py` with the server running,
Python Playwright installed and Chromium at `/usr/bin/chromium`.
