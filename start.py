"""Start the local viewer in a project-specific virtual environment."""
import os
from pathlib import Path
import subprocess
import sys
import venv


def main():
    os.chdir(Path(__file__).resolve().parent)
    env = Path.cwd() / ".venv"
    python = env / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not python.is_file():
        print("Creating .venv…", flush=True)
        venv.create(env, with_pip=True)
    command = [str(python), "serve.py", "--open", *sys.argv[1:]]
    if os.name == "nt":
        try:
            return subprocess.call(command)
        except KeyboardInterrupt:
            return 130
    os.execv(command[0], command)


if __name__ == "__main__":
    sys.exit(main())
