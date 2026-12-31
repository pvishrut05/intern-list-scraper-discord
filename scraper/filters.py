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


# software-ish roles. this is checked against the title, so it's
# deliberately specific. plain "engineering intern" is left out because it
# pulls in a lot of mechanical and test engineering
SOFTWARE_ROLES = re.compile(
    r"\b("
    r"software|swe|sde|developer|programmer|computer science"
    r"|full[- ]?stack|front[- ]?end|back[- ]?end|web|mobile|ios|android"
    r"|devops|site reliability|sre"
    r"|(platform|infrastructure|cloud|security|data|ml|ai|systems software) engineer(ing)?"
    r"|machine learning|embedded software|firmware|game (dev|developer|programmer)"
    r")\b",
    re.IGNORECASE,
)

# the github lists already sort jobs, these categories are all software
SOFTWARE_CATEGORIES = {"software", "software engineering"}


def is_software_role(job: Job) -> bool:
    if job.category and job.category.lower() in SOFTWARE_CATEGORIES:
        return True
    return bool(SOFTWARE_ROLES.search(job.title))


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
        if is_internship(j)
        and is_software_role(j)
        and matches_location(j, locations)
        and is_recent(j, max_age_hours, now)
    ]


def _simplify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def is_high_profile(company: str, names: list[str]) -> bool:
    """True if the company matches one of the names in the high profile list.

    Matches whole words, so "Apple" catches "Apple Inc." but not "Applied
    Materials", and "Amazon" also catches "Amazon Web Services".
    """
    company = f" {_simplify(company)} "
    return any(f" {_simplify(name)} " in company for name in names if name.strip())
