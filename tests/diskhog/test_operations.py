from unittest.mock import Mock

import pytest

from pc_maintenance.diskhog import operations


@pytest.mark.parametrize("is_directory", [True, False])
def test_finder_opens_directories_and_reveals_files(
    tmp_path, monkeypatch, is_directory
):
    path = tmp_path / "a path with spaces; echo hello"
    if is_directory:
        path.mkdir()
    else:
        path.write_text("example")
    run = Mock()
    monkeypatch.setattr(operations.subprocess, "run", run)

    monkeypatch.setattr(operations.sys, "platform", "darwin")
    operations.open_in_file_manager(str(path))

    command = ["open", str(path)] if is_directory else ["open", "-R", str(path)]
    run.assert_called_once_with(command, check=True, capture_output=True)


@pytest.fixture
def linux(monkeypatch):
    monkeypatch.setattr(operations.sys, "platform", "linux")
    monkeypatch.delenv("DISPLAY", raising=False)
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
    run = Mock()
    monkeypatch.setattr(operations.subprocess, "run", run)
    return run


def test_linux_open_and_trash(linux, tmp_path, monkeypatch):
    monkeypatch.setenv("DISPLAY", ":1")
    path = tmp_path / "not a shell; command"
    path.touch()
    for target in (tmp_path, path):
        operations.open_in_file_manager(str(target))
        assert linux.call_args.args[0] == ["xdg-open", str(tmp_path)]
    operations.move_to_trash(str(path))
    assert linux.call_args.args[0] == ["gio", "trash", "--", str(path)]


@pytest.mark.parametrize(
    "display,tool",
    [("WAYLAND_DISPLAY", "wl-copy"), ("DISPLAY", "xsel"), ("DISPLAY", "xclip")],
)
def test_linux_clipboard(linux, monkeypatch, display, tool):
    monkeypatch.setenv(display, "active")
    monkeypatch.setattr(operations.shutil, "which", lambda cmd: cmd == tool)
    operations.copy_to_clipboard("a path")
    assert linux.call_args.args[0][0] == tool
    assert linux.call_args.kwargs["input"] == b"a path"


def test_no_display(linux):
    with pytest.raises(OSError, match="display"):
        operations.copy_to_clipboard("a path")
    with pytest.raises(OSError, match="display"):
        operations.open_in_file_manager(".")
    linux.assert_not_called()
