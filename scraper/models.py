from dataclasses import dataclass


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

    @property
    def key(self) -> str:
        # ids are only unique per board, so include the source and company too
        return f"{self.source}:{self.company}:{self.job_id}"
