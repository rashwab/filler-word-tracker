"""Settings and counts, saved as JSON. Counts belong to a day that starts at the reset time."""
import json
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

DEFAULTS = {
    "fillers": ["bro", "like", "uhm", "uh", "dude"],
    "reset_time": "00:00",
    "sensitivity": "normal",
    "flash_strength": 75,
    "sound": "chime",
    "volume": 60,
    "microphone": "",
}


def data_dir() -> Path:
    if sys.platform == "win32":
        root = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData/Local"))
    else:
        root = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share"))
    path = root / "FillerWordTracker"
    path.mkdir(parents=True, exist_ok=True)
    return path


def last_reset(now: datetime, reset_time: str) -> datetime:
    hour, minute = map(int, reset_time.split(":"))
    today = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    return today if now >= today else today - timedelta(days=1)


def next_reset(now: datetime, reset_time: str) -> datetime:
    return last_reset(now, reset_time) + timedelta(days=1)


class Store:
    def __init__(self, folder: Path | None = None, clock=datetime.now):
        self.path = (folder or data_dir()) / "data.json"
        self.clock = clock
        self.settings = dict(DEFAULTS, fillers=list(DEFAULTS["fillers"]))
        self.counts: dict[str, int] = {}
        self.previous_total: int | None = None
        self.since = clock()
        try:
            saved = json.loads(self.path.read_text("utf-8"))
            self.settings.update({k: v for k, v in saved["settings"].items() if k in DEFAULTS})
            self.counts = {str(k): int(v) for k, v in saved["counts"].items()}
            self.previous_total = saved.get("previous_total")
            self.since = datetime.fromisoformat(saved["since"])
        except FileNotFoundError:
            pass
        except (ValueError, KeyError, TypeError, AttributeError):
            self.path.replace(self.path.with_suffix(".broken.json"))
        self.reset_if_due()

    @property
    def total(self) -> int:
        return sum(self.counts.values())

    def reset_if_due(self) -> bool:
        """True if a reset time has passed since counting began, even while the app was closed."""
        now = self.clock()
        if self.since >= last_reset(now, self.settings["reset_time"]):
            return False
        self.previous_total = self.total
        self.counts = {}
        self.since = now
        self.save()
        return True

    def reset_now(self):
        self.counts = {}
        self.since = self.clock()
        self.save()

    def set_reset_time(self, value: str):
        """Change the time without wiping what has been counted so far."""
        self.settings["reset_time"] = value
        self.since = self.clock()
        self.save()

    def add(self, word: str) -> int:
        self.reset_if_due()
        self.counts[word] = self.counts.get(word, 0) + 1
        self.save()
        return self.counts[word]

    def remove_filler(self, word: str):
        self.settings["fillers"].remove(word)
        self.counts.pop(word, None)
        self.save()

    def save(self):
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps({
            "settings": self.settings, "counts": self.counts,
            "previous_total": self.previous_total, "since": self.since.isoformat(),
        }, indent=2, ensure_ascii=False), "utf-8")
        tmp.replace(self.path)
