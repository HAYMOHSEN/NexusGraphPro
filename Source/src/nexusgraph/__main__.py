"""Run with ``python -m nexusgraph`` (also the PyInstaller entry point)."""
import multiprocessing
import sys

if __name__ == "__main__":
    # Must run before anything else: the parser helper process re-launches this executable.
    multiprocessing.freeze_support()
    from nexusgraph.main import main

    sys.exit(main())
