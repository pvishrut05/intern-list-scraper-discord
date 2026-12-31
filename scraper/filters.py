import re
from datetime import datetime, timedelta, timezone

from .models import Job

# matches intern, interns, internship, co-op, coop. the word boundaries keep
# it from catching things like "internal" or "international"
INTERN_WORDS = re.compile(r"\b(interns?|internships?|co-?ops?)\b", re.IGNORECASE)

# titles that mention interns but aren't actually internships
NOT_AN_INTERNSHIP = re.compile(
    r"\b(recruit(er|ing)?|program manager|coordinator|manager,? (university|intern))\b",
    re.IGNORECASE,
)


def is_internship(job: Job) -> bool:
    if NOT_AN_INTERNSHIP.search(job.title):
        return False
    if INTERN_WORDS.search(job.title):
        return True
    # lever and ashby sometimes mark it in the employment type even when
    # the title doesn't say intern
    if job.employment_type and "intern" in job.employment_type.lower():
        return True
    return False


def matches_location(job: Job, locations: list[str]) -> bool:
    if not locations:
        return True
    where = job.location.lower()
    return any(loc.lower() in where for loc in locations)


def is_recent(job: Job, max_age_hours: float | None, now: datetime | None = None) -> bool:
    if not max_age_hours:
        return True
    if not job.posted:
        # no date to go on. let it through, the seen list still makes sure
        # it only ever gets posted once
        return True
    try:
        posted = datetime.fromisoformat(job.posted)
    except ValueError:
        return True
    if posted.tzinfo is None:
        posted = posted.replace(tzinfo=timezone.utc)
    now = now or datetime.now(timezone.utc)
    return now - posted <= timedelta(hours=max_age_hours)


def filter_jobs(
    jobs: list[Job],
    locations: list[str] | None = None,
    max_age_hours: float | None = None,
    now: datetime | None = None,
) -> list[Job]:
    locations = locations or []
    return [
        j for j in jobs
        if is_internship(j) and matches_location(j, locations) and is_recent(j, max_age_hours, now)
    ]
