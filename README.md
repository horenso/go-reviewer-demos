# Go Review

[Open Go Review](https://horenso.github.io/go-reviewer-demos/) and choose a game.
The KataGo selector below the board controls both Analyze position and play.

- Auto prefers a configured server, then browser WebGPU, then browser CPU.
- Browser GPU and CPU run KataGo on your device. The first request downloads
  the WebAssembly engine and your selected model (b6 or b10). Models are cached
  when browser storage is available. Start with 8 visits on slower devices.
- Server uses the native engine configured by the host. Off keeps manual play
  and recorded analysis available.

Browser engines require a modern browser with WebAssembly threads. The static
site uses a scoped service worker to enable isolation and may reload once on
first visit. Use HTTPS or localhost. Direct file access supports manual review.
The displayed visits/s is measured per completed request. Browser timing starts
after model loading, while server timing includes the round trip and startup.

## Optional native server

Requires x86-64 Linux, glibc and Python 3.9+ with `venv`.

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

## Experimental 3D board

Open a game and select **3D board**. Hover to preview the next stone and
click to play. Select the button again for the flat view. The renderer loads
on demand and needs WebGL 2. The checked-in JS and Wasm work on static
hosting and with the native server.

The viewer owns the position, rules, move tree and input. Both views use
the same SVG coordinates for hit testing and analysis. The 3D view
fits that SVG to the projected board surface using the same perspective camera as Raylib.
The renderer samples a texture of letters and numbers on the board surface
so stones can obscure the coordinates at shallow angles.
Select **Orbit** and drag horizontally to turn the camera. Drag down to
raise the camera toward the top view, or up to lower it. Select **Done orbiting** to resume play. On desktop,
Alt-drag works directly in play mode. **Top** and **Tilted** reset the camera
and return to play. The controls preserve the game position.
`board3d/board.c` uses Raylib meshes and rlgl with an Emscripten WebGL
context. It reads a row-major signed byte per intersection (1 black,
−1 white, 0 empty) and redraws when the position or camera changes.

To rebuild, activate Emscripten 3.1.74 and run `./board3d/build.sh` on
Linux. The script downloads and verifies Raylib 5.5 or accepts a prepared
Raylib source directory via `RAYLIB_SRC`. Commit both generated files
with renderer changes.

For the browser test, run `python3 -m http.server 8792 --bind 127.0.0.1`
and then `python3 check_board3d.py` with Playwright and Chromium installed.
