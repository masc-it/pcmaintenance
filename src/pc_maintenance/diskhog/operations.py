"""Optional desktop integrations. Never fall back to permanent deletion."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys

TRASH_TOOL = "/usr/bin/trash"  # macOS 15+

# Older macOS: ask Finder, which also records the original location.
_FINDER_TRASH = [
    "osascript",
    "-e",
    "on run argv",
    "-e",
    'tell application "Finder" to delete (POSIX file (item 1 of argv) as alias)',
    "-e",
    "end run",
]


def _require_linux() -> None:
    if not sys.platform.startswith("linux"):
        raise OSError("Desktop integration requires Linux or macOS")


def _require_display() -> None:
    if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        raise OSError("No desktop display available in this session")


def open_in_file_manager(path: str) -> None:
    if sys.platform == "darwin":
        cmd = ["open", path] if os.path.isdir(path) else ["open", "-R", path]
    else:
        _require_linux()
        _require_display()
        path = os.path.abspath(path)
        cmd = ["xdg-open", path if os.path.isdir(path) else os.path.dirname(path)]
    subprocess.run(cmd, check=True, capture_output=True)


def copy_to_clipboard(text: str) -> None:
    if sys.platform == "darwin":
        cmd = ["pbcopy"]
    else:
        _require_linux()
        _require_display()
        if os.environ.get("WAYLAND_DISPLAY") and shutil.which("wl-copy"):
            cmd = ["wl-copy"]
        elif os.environ.get("DISPLAY") and shutil.which("xsel"):
            cmd = ["xsel", "--clipboard", "--input"]
        elif os.environ.get("DISPLAY") and shutil.which("xclip"):
            cmd = ["xclip", "-selection", "clipboard", "-in"]
        else:
            raise OSError("Install wl-clipboard (Wayland) or xsel/xclip (X11)")
    # Clipboard owners can fork and retain output descriptors; don't wait on pipes.
    subprocess.run(
        cmd,
        input=text.encode(),
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def move_to_trash(path: str) -> None:
    """Move ``path`` to the user's Trash, where it can be restored."""
    if sys.platform != "darwin":
        _require_linux()
        cmd = ["gio", "trash", "--", path]
    elif os.path.exists(TRASH_TOOL):
        cmd = [TRASH_TOOL, "-s", path]
    else:
        cmd = [*_FINDER_TRASH, path]
    subprocess.run(cmd, check=True, capture_output=True)
