"""Reads the listings.json file that the big community internship repos keep
up to date, like SimplifyJobs/Summer2027-Internships. Their readme tables
are generated from this file, so it's the same data in a format that's
easy to read."""

from datetime import datetime, timezone

from ..models import Job
from ..net import get_json


def fetch(source) -> list[Job]:
    data = get_json(source.url)
    jobs = []
    for item in data:
        # closed listings stay in the file with active = false
        if not item.get("active") or item.get("is_visible") is False:
            continue

        posted = None
        if item.get("date_posted"):
            posted = datetime.fromtimestamp(item["date_posted"], tz=timezone.utc).isoformat()

        jobs.append(Job(
            source=source.name.lower(),
            company=item.get("company_name", "").strip(),
            job_id=item["id"],
            title=item.get("title", "").strip(),
            location="; ".join(item.get("locations") or []),
            url=item.get("url", ""),
            posted=posted,
            # everything in these repos is an internship already
            employment_type="Intern",
            category=item.get("category"),
        ))
    return jobs
