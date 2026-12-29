"""Where the .exe starts. PyInstaller runs this file as a script, so dupimg/__main__.py,
which uses relative imports, cannot be used directly."""

from dupimg.__main__ import main

if __name__ == "__main__":
    main()
