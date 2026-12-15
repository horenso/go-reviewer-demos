# Go Review

Linux server only (x86-64, glibc). Requires Python 3.9+ with `venv`.

```sh
python3 start.py
```

Open [127.0.0.1:8765](http://127.0.0.1:8765/). Press Ctrl+C to stop.

The first run creates `.venv` and downloads about 51 MB of CPU KataGo and model files. Subsequent runs reuse them. Use `--no-engine` to skip the download.

[Remote access and setup options](GUIDE.md)
