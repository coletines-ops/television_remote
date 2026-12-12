# Smart Television Remote (PyQt6)

Lab 12 (Television class) rebuilt as a PyQt6 desktop app with a Qt Designer interface, a class
hierarchy, file/database storage, input validation and unit tests.

## Run
```
pip install -r requirements.txt
python main.py
```

## What was improved over Lab 12
| Lab 12 | This project |
|--------|--------------|
| Console `main.py` printing the tv | PyQt6 GUI designed in Qt Designer (`television_remote.ui`) |
| One `Television` class, no getters | `ElectronicDevice` (abstract) -> `Television` -> `SmartTelevision`; private state with read-only properties |
| Fixed 0-3 channels, 0-2 volume | Channel lineup read from `data/channels.csv`; configurable limits |
| Only up/down/mute/power | Jump to a typed channel, previous-channel recall, favorites |
| Nothing saved | Activity log and favorites stored in SQLite (`data/television.db`) |
| No validation | Typed channel validated (`validation.py`); custom `InvalidChannelError` and `StorageError` handled in the GUI |
| No tests | 50+ pytest tests |

## Structure
| File | Purpose |
|------|---------|
| `main.py` | Starts the application and shows the window |
| `logic.py` | `Controller`: connects the Designer window to the tv and storage |
| `gui.py` | Generated from `television_remote.ui` with `pyuic6` (do not edit by hand) |
| `television_remote.ui` | Qt Designer file |
| `device.py` | `ElectronicDevice` abstract base class |
| `television.py` | `Television`, `SmartTelevision`, `InvalidChannelError` |
| `storage.py` | CSV channel loader and `TelevisionDatabase` (SQLite) |
| `validation.py` | Validates typed channel numbers |
| `data/channels.csv` | Channel lineup (`number,name`, numbered from 0 with no gaps) |
| `test_television.py`, `test_storage.py` | pytest tests |

Regenerate the GUI after editing the .ui file: `pyuic6 -o gui.py television_remote.ui`

## Behavior
- Everything except Power is disabled while the TV is off.
- Channels wrap around; volume stops at its ends. Any volume button while muted unmutes first.
- A muted TV displays volume 0.
- If the CSV or database cannot be read, the app shows a red message and falls back to defaults.

## Tests
```
python -m pytest
```
