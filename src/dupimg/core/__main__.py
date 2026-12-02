"""python -m dupimg.core <folder>...: print the duplicate groups (see dedupe/cli.py)."""

from .dedupe.cli import main

if __name__ == "__main__":  # the hashing workers re-import this module, and must not rerun the scan
    main()
