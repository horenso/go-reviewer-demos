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
