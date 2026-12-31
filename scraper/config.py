import tomllib
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Company:
    name: str
    source: str
    token: str


@dataclass
class Config:
    companies: list[Company]
    locations: list[str] = field(default_factory=list)
    max_age_hours: float | None = None


def load_config(path: str | Path = "companies.toml") -> Config:
    with open(path, "rb") as f:
        raw = tomllib.load(f)

    settings = raw.get("settings", {})
    companies = []
    for entry in raw.get("company", []):
        # fail early with a readable message instead of a KeyError later on
        missing = [k for k in ("name", "source", "token") if k not in entry]
        if missing:
            raise ValueError(f"company entry {entry} is missing {', '.join(missing)}")
        companies.append(Company(entry["name"], entry["source"].lower(), entry["token"]))

    return Config(
        companies=companies,
        locations=settings.get("locations", []),
        max_age_hours=settings.get("max_age_hours"),
    )
