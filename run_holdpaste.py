"""Entry point used to build the .exe (PyInstaller needs a plain script)."""
import sys

from holdpaste.app import main

if __name__ == "__main__":
    sys.exit(main())
