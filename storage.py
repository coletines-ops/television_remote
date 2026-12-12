"""Data storage: channel lineup from a CSV file; activity log and favorites in SQLite."""

import csv
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path
from typing import Any

DATA_DIRECTORY: Path = Path(__file__).parent / "data"
CHANNELS_FILE: Path = DATA_DIRECTORY / "channels.csv"
DATABASE_FILE: Path = DATA_DIRECTORY / "television.db"


class StorageError(Exception):
    """Raised when reading or writing stored data fails."""


def load_channel_lineup(csv_path: Path) -> dict[int, str]:
    """Read the channel lineup from a CSV file with 'number,name' columns.

    Args:
        csv_path: Path to the CSV file.

    Returns:
        Mapping of channel number to channel name.

    Raises:
        StorageError: If the file is missing, malformed, or numbers are not 0..N with no gaps.
    """
    try:
        with open(csv_path, newline="", encoding="utf-8") as file:
            lineup = {int(row["number"]): row["name"].strip() for row in csv.DictReader(file)}
    except (OSError, csv.Error, KeyError, ValueError, AttributeError) as error:
        raise StorageError(f"Could not read channel list: {error}")
    if len(lineup) < 2 or sorted(lineup) != list(range(len(lineup))):
        raise StorageError("Channel list needs at least 2 channels numbered from 0 with no gaps.")
    if not all(lineup.values()):
        raise StorageError("Channel names cannot be empty.")
    return lineup


class TelevisionDatabase:
    """SQLite database holding the activity log and the favorite channels."""

    def __init__(self, database_path: Path) -> None:
        """Open (and create if needed) the database.

        Args:
            database_path: Location of the SQLite file.

        Raises:
            StorageError: If the folder or tables cannot be created.
        """
        self.__path: Path = database_path
        try:
            database_path.parent.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            raise StorageError(f"Could not create data folder: {error}")
        self.__run([
            ("CREATE TABLE IF NOT EXISTS activity_log (id INTEGER PRIMARY KEY AUTOINCREMENT, "
             "logged_at TEXT NOT NULL, action TEXT NOT NULL, details TEXT NOT NULL)", ()),
            ("CREATE TABLE IF NOT EXISTS favorites (channel INTEGER PRIMARY KEY)", ()),
        ])

    def log_action(self, action: str, details: str) -> None:
        """Record something the user did.

        Args:
            action: Short name of the action.
            details: The tv state after the action.

        Raises:
            StorageError: If the database write fails.
        """
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.__run([("INSERT INTO activity_log (logged_at, action, details) VALUES (?, ?, ?)",
                     (timestamp, action, details))])

    def recent_log(self, limit: int = 50) -> list[tuple[str, str, str]]:
        """Fetch the newest log entries.

        Args:
            limit: Maximum number of rows to return.

        Returns:
            (time, action, details) tuples, newest first.

        Raises:
            StorageError: If the database read fails.
        """
        rows = self.__run([("SELECT logged_at, action, details FROM activity_log "
                            "ORDER BY id DESC LIMIT ?", (limit,))])
        return [(str(a), str(b), str(c)) for a, b, c in rows]

    def clear_log(self) -> None:
        """Delete every log entry.

        Raises:
            StorageError: If the database write fails.
        """
        self.__run([("DELETE FROM activity_log", ())])

    def load_favorites(self) -> list[int]:
        """Fetch the saved favorite channels.

        Returns:
            Favorite channel numbers in ascending order.

        Raises:
            StorageError: If the database read fails.
        """
        rows = self.__run([("SELECT channel FROM favorites ORDER BY channel", ())])
        return [int(row[0]) for row in rows]

    def save_favorites(self, channels: list[int]) -> None:
        """Replace the saved favorites.

        Args:
            channels: Channel numbers to save.

        Raises:
            StorageError: If the database write fails.
        """
        statements: list[tuple[str, tuple[Any, ...]]] = [("DELETE FROM favorites", ())]
        statements += [("INSERT INTO favorites (channel) VALUES (?)", (c,)) for c in channels]
        self.__run(statements)

    def __run(self, statements: list[tuple[str, tuple[Any, ...]]]) -> list[tuple[Any, ...]]:
        """Run SQL statements in a single transaction.

        Args:
            statements: (SQL text, parameters) pairs to run in order.

        Returns:
            The rows produced by the last statement.

        Raises:
            StorageError: If SQLite reports an error.
        """
        try:
            with closing(sqlite3.connect(self.__path)) as connection:
                rows: list[tuple[Any, ...]] = []
                with connection:  # commits on success, rolls back on error
                    for sql, parameters in statements:
                        rows = connection.execute(sql, parameters).fetchall()
                return rows
        except sqlite3.Error as error:
            raise StorageError(f"Database error: {error}")
