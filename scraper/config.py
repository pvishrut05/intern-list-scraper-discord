import tomllib
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Source:
    """One place we read jobs from. Company boards use a token, shared
    lists (like the github repos) use a url."""
    name: str
    source: str
    token: str | None = None
    url: str | None = None


@dataclass
class Config:
    sources: list[Source]
    locations: list[str] = field(default_factory=list)
    max_age_hours: float | None = None
    high_profile: list[str] = field(default_factory=list)


def _read_entries(entries, kind, needs):
    out = []
    for entry in entries:
        # fail early with a readable message instead of a KeyError later on
        missing = [k for k in ("name", "source", needs) if k not in entry]
        if missing:
            raise ValueError(f"{kind} entry {entry} is missing {', '.join(missing)}")
        out.append(Source(
            name=entry["name"],
            source=entry["source"].lower(),
            token=entry.get("token"),
            url=entry.get("url"),
        ))
    return out


def load_config(path: str | Path = "companies.toml") -> Config:
    with open(path, "rb") as f:
        raw = tomllib.load(f)

    settings = raw.get("settings", {})
    # company boards go first. when the same job is on a board and on a list,
    # the first one wins, and the board has the direct link
    sources = _read_entries(raw.get("company", []), "company", "token")
    sources += _read_entries(raw.get("list", []), "list", "url")

    return Config(
        sources=sources,
        locations=settings.get("locations", []),
        max_age_hours=settings.get("max_age_hours"),
        high_profile=settings.get("high_profile", []),
    )
