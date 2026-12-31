import json
from datetime import date, timedelta
from pathlib import Path

# forget a job after it's been gone from the boards this long. keeps the
# file from growing forever but still long enough that a job which gets
# taken down and reposted a week later won't get announced twice
FORGET_AFTER_DAYS = 60


class SeenStore:
    """Remembers which jobs were already posted, keyed by Job.key.

    The file is a plain dict of key -> last date we saw that job listed.
    """

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.seen: dict[str, str] = {}
        self.existed = self.path.exists()
        if self.existed:
            with open(self.path) as f:
                self.seen = json.load(f)

    def __contains__(self, key: str) -> bool:
        return key in self.seen

    def __len__(self) -> int:
        return len(self.seen)

    def mark(self, key: str, today: date | None = None):
        self.seen[key] = (today or date.today()).isoformat()

    def prune(self, today: date | None = None):
        cutoff = (today or date.today()) - timedelta(days=FORGET_AFTER_DAYS)
        self.seen = {k: v for k, v in self.seen.items() if date.fromisoformat(v) >= cutoff}

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        with open(tmp, "w") as f:
            json.dump(self.seen, f, indent=1, sort_keys=True)
        # write then rename so a crash halfway through doesn't wipe the file
        tmp.replace(self.path)
