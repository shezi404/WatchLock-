"""PyInstaller entry script (absolute imports so the frozen app resolves the package)."""
import sys

from pcguardian.__main__ import main

if __name__ == "__main__":
    sys.exit(main())
