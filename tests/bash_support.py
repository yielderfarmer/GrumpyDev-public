"""Find a usable Bash for the shell integration tests."""
import os
from pathlib import Path
import shutil


def find_bash():
    candidate = shutil.which("bash")
    if os.name != "nt":
        return candidate

    git = shutil.which("git")
    candidates = [
        Path(git).parent.parent / "bin/bash.exe" if git else None,
        Path(candidate) if candidate else None,
    ]
    for path in candidates:
        if path and path.is_file() and path.parent.name.casefold() not in ("system32", "windowsapps"):
            return str(path)
    return None


BASH = find_bash()
