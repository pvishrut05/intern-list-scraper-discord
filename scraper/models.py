import re
from dataclasses import dataclass


def _simplify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


@dataclass
class Job:
    source: str
    company: str
    job_id: str
    title: str
    location: str
    url: str
    posted: str | None = None
    # only some boards actually fill this in (lever and ashby do, greenhouse doesn't)
    employment_type: str | None = None
    # the github lists sort jobs into categories like "Software" or "Hardware"
    category: str | None = None
    high_profile: bool = False

    @property
    def key(self) -> str:
        # ids are only unique per board, so include the source and company too
        return f"{self.source}:{self.company}:{self.job_id}"

    @property
    def fingerprint(self) -> str:
        # the same job usually shows up on the company board and on one or
        # both github lists, each with its own id and url. company + title is
        # what they have in common, so that's what we dedupe on
        return f"job:{_simplify(self.company)}|{_simplify(self.title)}"
