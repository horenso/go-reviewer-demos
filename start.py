"""Start the Linux server inside its project environment."""
import os
from pathlib import Path
import sys
import venv


def main():
    os.chdir(Path(__file__).resolve().parent)
    env = Path.cwd() / ".venv"
    python = env / "bin/python"
    if not python.is_file():
        print("Creating .venv…", flush=True)
        venv.create(env, with_pip=False)
    os.execv(python, [str(python), "serve.py", *sys.argv[1:]])


if __name__ == "__main__":
    main()
