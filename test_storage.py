"""Pytest unit tests for the storage module."""

from pathlib import Path

import pytest

from storage import StorageError, TelevisionDatabase, load_channel_lineup


def write_csv(path: Path, text: str) -> Path:
    """Write CSV text to a file and return the path.

    Args:
        path: Where to write.
        text: File contents.

    Returns:
        The same path.
    """
    path.write_text(text, encoding="utf-8")
    return path


def test_load_lineup(tmp_path: Path) -> None:
    """A valid CSV becomes a channel mapping."""
    csv_path = write_csv(tmp_path / "c.csv", "number,name\n0,News\n1,Sports\n")
    assert load_channel_lineup(csv_path) == {0: "News", 1: "Sports"}


@pytest.mark.parametrize("text", [
    "number,name\n0,News\n2,Sports\n",      # gap
    "number,name\n1,News\n2,Sports\n",      # does not start at 0
    "number,name\n0,News\n",                # too few channels
    "number,name\n0,News\n1,\n",            # empty name
    "number,name\nzero,News\n1,Sports\n",   # not a number
    "wrong,headers\n0,News\n1,Sports\n",    # bad headers
])
def test_load_lineup_rejects_bad_files(tmp_path: Path, text: str) -> None:
    """Malformed lineups raise StorageError."""
    with pytest.raises(StorageError):
        load_channel_lineup(write_csv(tmp_path / "c.csv", text))


def test_load_lineup_missing_file(tmp_path: Path) -> None:
    """A missing file raises StorageError."""
    with pytest.raises(StorageError):
        load_channel_lineup(tmp_path / "missing.csv")


def test_log_roundtrip_newest_first(tmp_path: Path) -> None:
    """Log entries come back newest first and can be cleared."""
    database = TelevisionDatabase(tmp_path / "tv.db")
    database.log_action("Power", "Power = True")
    database.log_action("Mute", "Power = True, muted")
    rows = database.recent_log()
    assert [row[1] for row in rows] == ["Mute", "Power"]
    database.clear_log()
    assert database.recent_log() == []


def test_log_limit(tmp_path: Path) -> None:
    """recent_log honors the limit."""
    database = TelevisionDatabase(tmp_path / "tv.db")
    for number in range(5):
        database.log_action(f"a{number}", "x")
    assert len(database.recent_log(limit=3)) == 3


def test_favorites_roundtrip(tmp_path: Path) -> None:
    """Saved favorites replace older ones and persist across instances."""
    path = tmp_path / "tv.db"
    TelevisionDatabase(path).save_favorites([3, 1])
    TelevisionDatabase(path).save_favorites([5, 2, 2 + 3 + 1])
    assert TelevisionDatabase(path).load_favorites() == [2, 5, 6]


def test_database_unusable_path(tmp_path: Path) -> None:
    """A path whose parent is a file raises StorageError."""
    blocker = tmp_path / "blocker"
    blocker.write_text("not a folder")
    with pytest.raises(StorageError):
        TelevisionDatabase(blocker / "tv.db")
