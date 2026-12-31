import re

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


def filter_jobs(jobs: list[Job], locations: list[str] | None = None) -> list[Job]:
    locations = locations or []
    return [j for j in jobs if is_internship(j) and matches_location(j, locations)]
